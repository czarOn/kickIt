from collections import Counter
import logging

import numpy as np

from .session import JOINTS, WORLD, read_json, write_json
from .detections import validate_detections
from .triangulation import solve_joint


def nearest_frame(frames, time, max_skew, times=None):
    if times is None:
        times = [frame["timeSeconds"] for frame in frames]
    index = int(np.searchsorted(times, time))
    choices = [i for i in (index - 1, index) if 0 <= i < len(frames)]
    if not choices or time < times[0] or time > times[-1]:
        return None
    best = choices[0]
    if len(choices) == 2 and abs(times[choices[1]] - time) + 1e-12 < abs(times[best] - time):
        best = choices[1]
    return frames[best] if abs(times[best] - time) <= max_skew + 1e-12 else None


def fill_gaps(frames, maximum):
    for name in JOINTS:
        last = None
        for index, frame in enumerate(frames):
            joint = frame["joints"][name]
            if joint["xyz"] is None:
                continue
            if last is not None and index > last + 1:
                duration = frame["timeSeconds"] - frames[last]["timeSeconds"]
                a = np.asarray(frames[last]["joints"][name]["xyz"])
                b = np.asarray(joint["xyz"])
                if duration <= maximum + 1e-12 and np.linalg.norm(b - a) / duration <= 15:
                    for missing in range(last + 1, index):
                        amount = (frames[missing]["timeSeconds"] - frames[last]["timeSeconds"]) / duration
                        frames[missing]["joints"][name] = {
                            "xyz": (a + amount * (b - a)).tolist(), "status": "estimated",
                            "inliers": [], "reprojection_px": None, "reason": "bounded-interpolation"}
            last = index


def reconstruct(session, detection_paths, output_directory):
    cameras = {camera["id"]: camera for camera in session["calibration_data"]["cameras"]}
    detections = [read_json(path) for path in detection_paths]
    identities = [data.get("camera_id") for data in detections]
    if any(not isinstance(identity, str) or not identity for identity in identities):
        raise ValueError("Detection camera identity required")
    by_id = dict(zip(identities, detections))
    expected = {camera["id"] for camera in session["cameras"]}
    if len(by_id) != len(detections) or set(by_id) - expected:
        raise ValueError("Detection sources do not match the session")
    omitted = list(session.get("omitted_cameras", []))
    absent = sorted(expected - set(by_id))
    if absent and not session.get("allow_missing_cameras", False):
        raise ValueError(f"Detection sources missing from session: {', '.join(absent)}")
    for identity in absent:
        logging.warning("%s: omitting absent detection stream (--allow-missing-cameras)", identity)
        omitted.append({"camera_id": identity, "reason": "detection-stream-absent"})
    if len(by_id) < 2:
        raise ValueError("At least two active calibrated detection streams required")
    for camera in session["cameras"]:
        if camera["id"] not in by_id:
            continue
        validate_detections(by_id[camera["id"]], camera)
    timestamps = {identity: np.asarray([frame["timeSeconds"] for frame in data["frames"]])
                  for identity, data in by_id.items()}
    start = min(data["frames"][0]["timeSeconds"] for data in detections)
    end = max(data["frames"][-1]["timeSeconds"] for data in detections)
    if start < 0:
        raise ValueError("Mapped timestamps must be nonnegative")
    count = int(np.floor((end - start) * session["fps"] + 1e-9)) + 1
    settings = session["settings"]
    output = {"format": "kickit-motion", "version": 1, "world": WORLD, "fps": session["fps"],
              "session_id": session["session_id"], "calibration_id": session["calibration_data"]["calibration_id"],
              "source_summary": {"declared_camera_ids": session.get("declared_camera_ids", sorted(expected)),
                                 "active_camera_ids": sorted(by_id), "omitted_cameras": omitted},
              "frames": []}
    # Only one chunk of aligned observations is constructed at a time.
    aligned_counts = Counter()
    overlap_frames = 0
    for chunk in range(0, count, settings["chunk_frames"]):
        for index in range(chunk, min(count, chunk + settings["chunk_frames"])):
            time = start + index / session["fps"]
            aligned = {identity: nearest_frame(data["frames"], time, settings["max_skew_seconds"], timestamps[identity])
                       for identity, data in sorted(by_id.items())}
            present = [identity for identity, frame in aligned.items() if frame is not None]
            aligned_counts.update(present)
            overlap_frames += len(present) >= 2
            joints = {}
            for name in JOINTS:
                observations = {identity: data["joints"].get(name) for identity, data in aligned.items()
                                if data is not None and not data.get("ambiguous")}
                joints[name] = solve_joint(observations, cameras, settings)
            output["frames"].append({"timeSeconds": time, "joints": joints})
    from pathlib import Path
    directory = Path(output_directory)
    write_json(directory / "motion-raw.json", output)
    fill_gaps(output["frames"], settings["max_gap_seconds"])
    write_json(directory / "motion.json", output)
    status = Counter(joint["status"] for frame in output["frames"] for joint in frame["joints"].values())
    reasons = Counter(joint.get("reason") for frame in output["frames"] for joint in frame["joints"].values() if joint.get("reason"))
    observed = [joint for frame in output["frames"] for joint in frame["joints"].values() if joint["status"] == "observed"]
    warnings = []
    if overlap_frames == 0:
        warnings.append("no-temporal-overlap")
    if not observed:
        warnings.append("no-observed-3d-joints")
    for warning in warnings:
        logging.warning("Reconstruction quality: %s", warning)
    report = {"format": "kickit-quality", "version": 1, "camera_count": len(detections), "frames": count,
              "source_summary": output["source_summary"],
              "declared_camera_count": len(output["source_summary"]["declared_camera_ids"]),
              "omitted_camera_count": len(omitted), "temporally_overlapping_frames": overlap_frames,
              "warnings": warnings,
              "sources": {identity: {"input_frames": len(data["frames"]), "aligned_frames": aligned_counts[identity],
                                    "start_seconds": timestamps[identity][0].item(),
                                    "end_seconds": timestamps[identity][-1].item()}
                          for identity, data in sorted(by_id.items())},
              "status_counts": dict(status), "reason_counts": dict(reasons),
              "median_reprojection_px": float(np.median([j["reprojection_px"] for j in observed])) if observed else None,
              "inlier_counts": dict(Counter(len(j["inliers"]) for j in observed)),
              "settings": settings}
    write_json(directory / "quality.json", report)
    return output, report
