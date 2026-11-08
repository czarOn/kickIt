import hashlib
import json
import logging
import os
import stat
import tempfile
from pathlib import Path

import numpy as np

JOINTS = (
    "nose", "left_eye_inner", "left_eye", "left_eye_outer", "right_eye_inner",
    "right_eye", "right_eye_outer", "left_ear", "right_ear", "mouth_left", "mouth_right",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow", "left_wrist",
    "right_wrist", "left_pinky", "right_pinky", "left_index", "right_index",
    "left_thumb", "right_thumb", "left_hip", "right_hip", "left_knee", "right_knee",
    "left_ankle", "right_ankle", "left_heel", "right_heel", "left_foot_index", "right_foot_index",
)
WORLD = {"units": "meters", "axes": "right-handed-z-up", "extrinsics": "world-to-camera"}
DEFAULTS = {"confidence": 0.4, "max_skew_seconds": 0.025, "min_ray_angle_degrees": 2.0,
            "reprojection_px": 3.0, "max_gap_seconds": 0.1, "ransac_hypotheses": 128,
            "chunk_frames": 256}


def read_json(path):
    with Path(path).open() as handle:
        try:
            data = json.load(handle, parse_constant=lambda value: (_ for _ in ()).throw(
                ValueError(f"Nonfinite JSON value: {value}")))
        except ValueError as error:
            raise ValueError(f"{Path(path).name}: invalid JSON: {error}") from error
    if not isinstance(data, dict):
        raise ValueError(f"{Path(path).name}: JSON document must be an object")
    return data


def finite_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and np.isfinite(value)


def validate_profile(profile, identity):
    if not isinstance(profile, dict):
        raise ValueError(f"{identity}: image profile must be an object")
    size = profile.get("image_size")
    if not isinstance(size, list) or len(size) != 2 or any(
            not isinstance(x, int) or isinstance(x, bool) or x <= 0 for x in size):
        raise ValueError(f"{identity}: invalid image size")
    if not isinstance(profile.get("id"), str) or not profile["id"]:
        raise ValueError(f"{identity}: capture profile ID required")
    rotation = profile.get("rotation_degrees")
    if not finite_number(rotation) or rotation not in (0, 90, 180, 270) or not isinstance(profile.get("mirrored"), bool):
        raise ValueError(f"{identity}: explicit orientation required")
    return profile


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(data, allow_nan=False, separators=(",", ":"))
    descriptor, temporary = tempfile.mkstemp(prefix=".kickit-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def fingerprint(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def matrix(value, shape, name):
    try:
        raw = np.asarray(value, dtype=object)
        if raw.shape != shape or not all(finite_number(x) for x in raw.flat):
            raise ValueError(f"{name} must be finite with shape {shape}")
        result = np.asarray(value, dtype=float)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name} must be a numeric matrix") from error
    if result.shape != shape or not np.isfinite(result).all():
        raise ValueError(f"{name} must be finite with shape {shape}")
    return result


def validate_calibration(data):
    if not isinstance(data, dict) or data.get("format") != "kickit-calibration" or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("Unsupported calibration format")
    if data.get("world") != WORLD or not isinstance(data.get("calibration_id"), str) or not data["calibration_id"]:
        raise ValueError("Calibration must declare metric Z-up world and identity")
    cameras = data.get("cameras", [])
    if not isinstance(cameras, list) or len(cameras) < 2:
        raise ValueError("Calibration requires at least two cameras")
    ids = set()
    for camera in cameras:
        if not isinstance(camera, dict):
            raise ValueError("Calibration camera must be an object")
        identity = camera.get("id")
        if not isinstance(identity, str) or not identity or identity in ids:
            raise ValueError("Camera IDs must be unique nonempty strings")
        ids.add(identity)
        k = matrix(camera.get("K"), (3, 3), f"{identity}: K")
        r = matrix(camera.get("R"), (3, 3), f"{identity}: R")
        matrix(camera.get("t"), (3,), f"{identity}: t")
        if k[0, 0] <= 0 or k[1, 1] <= 0 or not np.allclose(k[2], [0, 0, 1]):
            raise ValueError(f"{identity}: invalid intrinsic matrix")
        if not np.allclose(r @ r.T, np.eye(3), atol=1e-5) or not np.isclose(np.linalg.det(r), 1, atol=1e-5):
            raise ValueError(f"{identity}: R is not a proper rotation")
        coefficients = camera.get("distortion")
        if not isinstance(coefficients, list) or not all(finite_number(x) for x in coefficients):
            raise ValueError(f"{identity}: invalid distortion coefficients")
        distortion = np.asarray(coefficients, dtype=float)
        if camera.get("model") != "pinhole" or distortion.size not in (4, 5, 8, 12, 14) or not np.isfinite(distortion).all():
            raise ValueError(f"{identity}: unsupported distortion")
        validate_profile(camera.get("profile"), identity)
    return data


def validate_motion(data):
    if (not isinstance(data, dict) or data.get("format") != "kickit-motion" or
            type(data.get("version")) is not int or data["version"] != 1 or data.get("world") != WORLD):
        raise ValueError("Expected metric Z-up kickit-motion version 1")
    if not isinstance(data.get("session_id"), str) or not data["session_id"]:
        raise ValueError("Motion session identity required")
    if not finite_number(data.get("fps")) or not 1 <= data["fps"] <= 120:
        raise ValueError("Invalid motion FPS")
    frames = data.get("frames")
    if not isinstance(frames, list) or not frames:
        raise ValueError("Motion frames must be a nonempty array")
    last = None
    for index, frame in enumerate(frames):
        if not isinstance(frame, dict) or not finite_number(frame.get("timeSeconds")) or frame["timeSeconds"] < 0:
            raise ValueError(f"Motion frame {index}: invalid timestamp")
        time = frame["timeSeconds"]
        if last is not None and (time <= last or abs(time - last - 1 / data["fps"]) > 1e-6):
            raise ValueError(f"Motion frame {index}: uniform increasing timestamps required")
        last = time
        joints = frame.get("joints")
        if not isinstance(joints, dict) or set(joints) - set(JOINTS):
            raise ValueError(f"Motion frame {index}: invalid anatomical joint names")
        for name, joint in joints.items():
            if not isinstance(joint, dict) or joint.get("status") not in ("observed", "estimated", "missing") or "xyz" not in joint:
                raise ValueError(f"Motion frame {index}/{name}: invalid joint status/coordinate")
            point = joint["xyz"]
            if joint["status"] == "missing":
                if point is not None:
                    raise ValueError(f"Motion frame {index}/{name}: missing coordinate must be null")
            elif not isinstance(point, list) or len(point) != 3 or not all(finite_number(x) for x in point):
                raise ValueError(f"Motion frame {index}/{name}: finite xyz required")
    return data


def load_session(path, allow_missing_cameras=False):
    path = Path(path).resolve()
    data = read_json(path)
    if data.get("format") != "kickit-session" or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("Unsupported session manifest")
    if not isinstance(data.get("session_id"), str) or not data["session_id"]:
        raise ValueError("Session ID required")
    fps = data.get("fps", 30)
    if not finite_number(fps) or not 1 <= fps <= 120:
        raise ValueError("Output FPS must be between 1 and 120")
    if not isinstance(data.get("calibration"), str) or not data["calibration"]:
        raise ValueError("Calibration path required")
    calibration = validate_calibration(read_json(path.parent / data["calibration"]))
    calibrated = {camera["id"]: camera for camera in calibration["cameras"]}
    cameras = data.get("cameras", [])
    if not isinstance(cameras, list) or len(cameras) < 2:
        raise ValueError("At least two source cameras required")
    ids = set()
    for camera in cameras:
        if not isinstance(camera, dict):
            raise ValueError("Source camera must be an object")
        identity = camera.get("id")
        if not isinstance(identity, str) or identity in ids or identity not in calibrated:
            raise ValueError(f"Unknown or duplicate source camera: {identity}")
        ids.add(identity)
        if camera.get("type") not in ("pose-json", "video"):
            raise ValueError(f"{identity}: source type must be pose-json or video")
        if not isinstance(camera.get("path"), str) or not camera["path"]:
            raise ValueError(f"{identity}: source path required")
        validate_profile(camera.get("profile"), identity)
        if camera.get("profile") != calibrated[identity]["profile"]:
            raise ValueError(f"{identity}: capture profile does not match calibration")
        for key in ("time_offset_seconds", "time_scale"):
            if not finite_number(camera.get(key)):
                raise ValueError(f"{identity}: explicit finite {key} required")
        if camera["time_scale"] <= 0:
            raise ValueError(f"{identity}: time_scale must be positive")
        if not isinstance(camera.get("accept_timing_warning", False), bool):
            raise ValueError(f"{identity}: accept_timing_warning must be boolean")
    active, omitted = [], []
    for camera in cameras:
        source = (path.parent / camera["path"]).resolve()
        try:
            mode = source.stat().st_mode
        except FileNotFoundError:
            if not allow_missing_cameras:
                raise ValueError(f'{camera["id"]}: missing source {source}')
            logging.warning("%s: omitting absent source (--allow-missing-cameras)", camera["id"])
            omitted.append({"camera_id": camera["id"], "reason": "source-file-absent"})
            continue
        if not stat.S_ISREG(mode):
            raise ValueError(f'{camera["id"]}: source is not a regular file')
        camera["resolved_path"] = str(source)
        active.append(camera)
    if len(active) < 2:
        raise ValueError("At least two active calibrated source cameras required")
    if not isinstance(data.get("settings", {}), dict):
        raise ValueError("Reconstruction settings must be an object")
    settings = {**DEFAULTS, **data.get("settings", {})}
    if set(settings) != set(DEFAULTS):
        raise ValueError("Unknown reconstruction settings")
    for key, value in settings.items():
        if not finite_number(value) or value <= 0:
            raise ValueError(f"Invalid setting: {key}")
    if settings["confidence"] > 1 or settings["min_ray_angle_degrees"] >= 90:
        raise ValueError("Invalid confidence/ray angle gate")
    for key in ("ransac_hypotheses", "chunk_frames"):
        if not isinstance(settings[key], int):
            raise ValueError(f"{key} must be an integer")
    data["settings"] = settings
    data["fps"] = fps
    data["calibration_data"] = calibration
    data["declared_camera_ids"] = [camera["id"] for camera in cameras]
    data["omitted_cameras"] = omitted
    data["allow_missing_cameras"] = allow_missing_cameras
    data["cameras"] = active
    return data
