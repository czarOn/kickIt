from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from .session import JOINTS, fingerprint, finite_number, read_json, validate_profile, write_json


def validate_detections(data, camera):
    identity = camera["id"]
    if (not isinstance(data, dict) or data.get("format") != "kickit-detections" or
            type(data.get("version")) is not int or data["version"] != 1 or
            data.get("camera_id") != identity or data.get("profile") != camera["profile"] or
            not isinstance(data.get("frames"), list) or not data["frames"]):
        raise ValueError(f"{identity}: invalid detection format/profile")
    last = -float("inf")
    for frame in data["frames"]:
        if not isinstance(frame, dict):
            raise ValueError(f"{identity}: detection frame must be an object")
        time = frame.get("timeSeconds")
        joints = frame.get("joints")
        if (not finite_number(time) or time < 0 or time <= last or
                not isinstance(joints, dict) or set(joints) - set(JOINTS) or
                not isinstance(frame.get("ambiguous", False), bool)):
            raise ValueError(f"{identity}: invalid detection frame/timestamp")
        last = time
        for name, joint in joints.items():
            if not isinstance(joint, dict):
                raise ValueError(f"{identity}: {name} observation must be an object")
            xy, confidence = joint.get("xy"), joint.get("confidence")
            if (not isinstance(xy, list) or len(xy) != 2 or
                    not all(finite_number(x) for x in xy) or not finite_number(confidence) or
                    not 0 <= confidence <= 1):
                raise ValueError(f"{identity}: invalid {name} observation")
    return data


def pose_json(camera, session_id):
    data = read_json(camera["resolved_path"])
    if data.get("format") != "kickit-pose-landmarks" or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError(f'{camera["id"]}: expected original pose-landmarks JSON')
    if data.get("fusion"):
        raise ValueError(f'{camera["id"]}: derived fusion is not a 2D camera observation')
    metadata = data.get("capture")
    if isinstance(metadata, dict):
        validate_profile({**metadata, "id": camera["profile"]["id"]}, camera["id"])
    if metadata is not None and (not isinstance(metadata, dict) or
            any(metadata.get(key) != camera["profile"][key] for key in ("image_size", "rotation_degrees", "mirrored"))):
        raise ValueError(f'{camera["id"]}: exported capture image metadata mismatch')
    timing = data.get("synchronization")
    if timing is not None and not isinstance(timing, dict):
        raise ValueError(f'{camera["id"]}: synchronization must be an object')
    if timing and any(not isinstance(timing.get(key, False), bool) for key in ("pageHidden", "timingConnectionInterrupted")):
        raise ValueError(f'{camera["id"]}: synchronization warning flags must be boolean')
    if timing and timing.get("sessionId") != session_id:
        raise ValueError(f'{camera["id"]}: recording session mismatch')
    if timing and (timing.get("pageHidden") or timing.get("timingConnectionInterrupted")) and not camera.get("accept_timing_warning", False):
        raise ValueError(f'{camera["id"]}: capture reports interruption; verify timing and explicitly accept warning')
    width, height = camera["profile"]["image_size"]
    frames = []
    last = -float("inf")
    source_frames = data.get("frames")
    if not isinstance(source_frames, list) or not source_frames:
        raise ValueError(f'{camera["id"]}: no pose frames')
    for frame in source_frames:
        if not isinstance(frame, dict):
            raise ValueError(f'{camera["id"]}: pose frame must be an object')
        time = frame.get("timeSeconds")
        if not finite_number(time) or time < 0 or time <= last:
            raise ValueError(f'{camera["id"]}: invalid/nonmonotonic timestamps')
        last = time
        points = frame.get("landmarks")
        if not isinstance(points, list) or len(points) != len(JOINTS):
            raise ValueError(f'{camera["id"]}: expected 33 image landmarks')
        joints = {}
        for name, point in zip(JOINTS, points):
            if not isinstance(point, dict):
                raise ValueError(f'{camera["id"]}: {name} landmark must be an object')
            x, y, confidence = point.get("x"), point.get("y"), point.get("visibility", 1)
            if not all(finite_number(v) for v in (x, y, confidence)) or not 0 <= confidence <= 1:
                raise ValueError(f'{camera["id"]}: invalid {name}')
            joints[name] = {"xy": [x * width, y * height], "confidence": confidence}
        mapped = camera["time_offset_seconds"] + time * camera["time_scale"]
        frames.append({"timeSeconds": mapped, "joints": joints})
    if not frames:
        raise ValueError(f'{camera["id"]}: no pose frames')
    return {"format": "kickit-detections", "version": 1, "camera_id": camera["id"],
            "profile": camera["profile"], "frames": frames}


def video(camera, model_path):
    try:
        import av
        import mediapipe as mp
        from mediapipe.tasks.python import vision
    except ImportError as error:
        raise RuntimeError("Video extraction requires the pipeline [video] dependencies") from error
    if not model_path or not Path(model_path).is_file():
        raise ValueError("A local MediaPipe pose .task model is required")
    profile = camera["profile"]
    options = vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
        running_mode=vision.RunningMode.VIDEO, num_poses=2)
    frames = []
    previous_ms = -1
    with av.open(camera["resolved_path"]) as container, vision.PoseLandmarker.create_from_options(options) as detector:
        for frame in container.decode(video=0):
            if frame.pts is None or frame.time_base is None:
                raise ValueError(f'{camera["id"]}: missing video PTS')
            seconds = float(frame.pts * frame.time_base)
            milliseconds = round(seconds * 1000)
            if milliseconds <= previous_ms:
                raise ValueError(f'{camera["id"]}: nonmonotonic or sub-millisecond video timestamps')
            previous_ms = milliseconds
            image = frame.to_ndarray(format="rgb24")
            rotation = profile["rotation_degrees"]
            if rotation:
                image = np.rot90(image, k=-(rotation // 90))
            if profile["mirrored"]:
                image = image[:, ::-1]
            if [image.shape[1], image.shape[0]] != profile["image_size"]:
                raise ValueError(f'{camera["id"]}: decoded image size/profile mismatch')
            result = detector.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,
                                                       data=np.ascontiguousarray(image)), milliseconds)
            ambiguous = len(result.pose_landmarks) > 1
            joints = {}
            if len(result.pose_landmarks) == 1:
                for name, point in zip(JOINTS, result.pose_landmarks[0]):
                    joints[name] = {"xy": [point.x * image.shape[1], point.y * image.shape[0]],
                                    "confidence": min(point.visibility, point.presence)}
            frames.append({"timeSeconds": camera["time_offset_seconds"] + seconds * camera["time_scale"],
                           "joints": joints, "ambiguous": ambiguous})
    if not frames:
        raise ValueError(f'{camera["id"]}: no decoded video frames')
    return {"format": "kickit-detections", "version": 1, "camera_id": camera["id"],
            "profile": profile, "frames": frames}


def extract_one(camera, session_id, cache_directory, model_path=None):
    metadata = {"source_sha256": fingerprint(camera["resolved_path"]), "camera": camera,
                "session": session_id, "model_sha256": fingerprint(model_path) if model_path else None,
                "adapter_version": 2}
    import hashlib
    import json
    key = hashlib.sha256(json.dumps(metadata, sort_keys=True).encode()).hexdigest()
    target = Path(cache_directory) / f"{key}.json"
    if target.exists():
        output = read_json(target)
        if output.get("cache_metadata") != metadata:
            raise ValueError(f'{camera["id"]}: invalid detection cache')
        validate_detections(output, camera)
        return str(target)
    output = pose_json(camera, session_id) if camera["type"] == "pose-json" else video(camera, model_path)
    validate_detections(output, camera)
    output["cache_metadata"] = metadata
    write_json(target, output)
    return str(target)


def extract(session, cache_directory, workers=1, model_path=None):
    if workers < 1:
        raise ValueError("Worker count must be positive")
    args = [(camera, session["session_id"], cache_directory, model_path) for camera in session["cameras"]]
    if workers == 1:
        return [extract_one(*arg) for arg in args]
    with ProcessPoolExecutor(max_workers=min(workers, len(args)), mp_context=get_context("spawn")) as pool:
        futures = [pool.submit(extract_one, *arg) for arg in args]
        return [future.result() for future in futures]
