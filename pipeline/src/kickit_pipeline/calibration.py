from itertools import combinations
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from .session import WORLD, read_json, validate_calibration, write_json


def board_from_config(config):
    spec = config["board"]
    if spec["square_meters"] <= 0 or not 0 < spec["marker_meters"] < spec["square_meters"]:
        raise ValueError("Board dimensions must be measured in meters; markers must fit squares")
    dictionary = getattr(cv2.aruco, spec["dictionary"], None)
    if dictionary is None:
        raise ValueError("Unknown ArUco dictionary")
    return cv2.aruco.CharucoBoard((spec["squares_x"], spec["squares_y"]),
                                 spec["square_meters"], spec["marker_meters"],
                                 cv2.aruco.getPredefinedDictionary(dictionary))


def generate_board(config_path, output_path, pixels=1600):
    config = read_json(config_path)
    board = board_from_config(config)
    spec = config["board"]
    height = round(pixels * spec["squares_y"] / spec["squares_x"])
    image = board.generateImage((pixels, height), marginSize=20)
    success, encoded = cv2.imencode(".png", image)
    if not success:
        raise RuntimeError("Could not render ChArUco board")
    with Path(output_path).open("xb") as handle:
        handle.write(encoded.tobytes())


def calibrate(config_path, output_path):
    path = Path(config_path).resolve()
    config = read_json(path)
    board = board_from_config(config)
    detector = cv2.aruco.CharucoDetector(board)
    corners3d = board.getChessboardCorners()
    camera_specs = config["cameras"]
    if len(camera_specs) < 2 or len({c["id"] for c in camera_specs}) != len(camera_specs):
        raise ValueError("Calibration needs unique camera IDs")
    views, cameras, diagnostics = {}, {}, {}
    for spec in camera_specs:
        identity = spec["id"]
        image_size = tuple(spec["profile"]["image_size"])
        detected = {}
        for shot in spec["images"]:
            if shot["shot_id"] in detected:
                raise ValueError(f"{identity}: duplicate calibration shot")
            image = cv2.imread(str(path.parent / shot["path"]))
            if image is None or (image.shape[1], image.shape[0]) != image_size:
                raise ValueError(f"{identity}: unreadable/wrong-sized calibration image")
            corners, ids, _, _ = detector.detectBoard(image)
            if ids is None or len(ids) < 6:
                continue
            indices = ids.flatten()
            detected[shot["shot_id"]] = (corners3d[indices].astype(np.float32), corners.reshape(-1, 2))
        if len(detected) < 6:
            raise ValueError(f"{identity}: at least six diverse usable board shots required")
        objects = [entry[0] for entry in detected.values()]
        pixels = [entry[1].astype(np.float32) for entry in detected.values()]
        rms, k, distortion, _, _ = cv2.calibrateCamera(objects, pixels, image_size, None, None)
        if not np.isfinite(rms) or rms > config.get("max_reprojection_px", 3):
            raise ValueError(f"{identity}: intrinsic calibration residual {rms} is too large")
        pose = {}
        for name, (points, image_points) in detected.items():
            success, rv, tv = cv2.solvePnP(points, image_points, k, distortion)
            if not success:
                raise ValueError(f"{identity}/{name}: board pose solve failed")
            r, _ = cv2.Rodrigues(rv)
            pose[name] = (r, tv.flatten())
        views[identity] = detected
        cameras[identity] = {"id": identity, "K": k.tolist(), "distortion": distortion.flatten().tolist(),
                             "model": "pinhole", "profile": spec["profile"], "poses": pose}
        diagnostics[identity] = {"intrinsic_rms_px": rms, "board_shots": len(detected)}
    identities = sorted(cameras)
    anchor = identities[0]
    shot = sorted(cameras[anchor]["poses"])[0]
    poses = {anchor: cameras[anchor]["poses"][shot]}
    while len(poses) < len(cameras):
        changed = False
        for a, b in combinations(identities, 2):
            if (a in poses) == (b in poses):
                continue
            known, unknown = (a, b) if a in poses else (b, a)
            common = sorted(set(cameras[known]["poses"]) & set(cameras[unknown]["poses"]))
            if not common:
                continue
            relative = []
            for name in common:
                rk, tk = cameras[known]["poses"][name]
                ru, tu = cameras[unknown]["poses"][name]
                r = ru @ rk.T
                relative.append((r, tu - r @ tk))
            r = Rotation.from_matrix(np.asarray([p[0] for p in relative])).mean().as_matrix()
            t = np.median([p[1] for p in relative], axis=0)
            known_r, known_t = poses[known]
            poses[unknown] = (r @ known_r, r @ known_t + t)
            changed = True
        if not changed:
            raise ValueError("Disconnected camera/board graph; simultaneous shared shot IDs are required")
    # Fixed anchor board establishes metric scale and the board's XY world plane.
    shots = sorted({name for camera in cameras.values() for name in camera["poses"]})
    board_poses = {shot: (np.eye(3), np.zeros(3))}
    for name in shots:
        if name == shot:
            continue
        identity = next(i for i in identities if name in cameras[i]["poses"])
        rc, tc = poses[identity]
        rb, tb = cameras[identity]["poses"][name]
        board_poses[name] = (rc.T @ rb, rc.T @ (tb - tc))
    keys = [("camera", i) for i in identities] + [("board", name) for name in shots if name != shot]
    initial = []
    for kind, name in keys:
        r, t = poses[name] if kind == "camera" else board_poses[name]
        initial.extend([*Rotation.from_matrix(r).as_rotvec(), *t])

    def unpack(values):
        camera_pose, board_pose = {}, {shot: (np.eye(3), np.zeros(3))}
        for index, (kind, name) in enumerate(keys):
            rv, t = values[index * 6:index * 6 + 3], values[index * 6 + 3:index * 6 + 6]
            target = camera_pose if kind == "camera" else board_pose
            target[name] = (Rotation.from_rotvec(rv).as_matrix(), t)
        return camera_pose, board_pose

    def residual(values):
        camera_pose, board_pose = unpack(values)
        result = []
        for identity in identities:
            rc, tc = camera_pose[identity]
            camera = cameras[identity]
            for name, (points, pixels) in views[identity].items():
                rb, tb = board_pose[name]
                world_points = points @ rb.T + tb
                projected, _ = cv2.projectPoints(world_points, Rotation.from_matrix(rc).as_rotvec(), tc,
                                                np.asarray(camera["K"]), np.asarray(camera["distortion"]))
                result.extend((projected.reshape(-1, 2) - pixels).flatten())
        return np.asarray(result)

    solved = least_squares(residual, np.asarray(initial), loss="huber", f_scale=2, max_nfev=150)
    if not solved.success:
        raise ValueError("Calibration refinement failed to converge")
    rms = float(np.sqrt(np.mean(residual(solved.x) ** 2)))
    if rms > config.get("max_reprojection_px", 3):
        raise ValueError(f"Shared calibration residual {rms} exceeds threshold")
    poses, _ = unpack(solved.x)
    output = []
    for identity in identities:
        camera = {key: value for key, value in cameras[identity].items() if key != "poses"}
        camera["R"], camera["t"] = poses[identity][0].tolist(), poses[identity][1].tolist()
        output.append(camera)
    data = {"format": "kickit-calibration", "version": 1, "calibration_id": config["calibration_id"],
            "world": WORLD, "cameras": output,
            "diagnostics": {"shared_rms_px": rms, "cameras": diagnostics, "anchor_board_shot": shot}}
    validate_calibration(data)
    write_json(output_path, data)
    return data
