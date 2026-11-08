import json

import numpy as np
import pytest

from kickit_pipeline.detections import extract, pose_json
from kickit_pipeline.motion import reconstruct
from kickit_pipeline.session import JOINTS, WORLD, load_session, write_json
from test_geometry import cameras, projection


def fixture(tmp_path, count=3):
    calibration = cameras(count)
    write_json(tmp_path / "calibration.json", {"format": "kickit-calibration", "version": 1,
               "calibration_id": "setup", "world": WORLD, "cameras": list(calibration.values())})
    sources = []
    for index, (identity, camera) in enumerate(calibration.items()):
        frames = []
        for i in range(8):
            if index == 2 and i < 2:
                continue
            xy = projection(camera, [.1 + .01 * i, .1, 1.2])
            landmarks = [{"x": xy[0] / 1280, "y": xy[1] / 720, "visibility": 1} for _ in JOINTS]
            frames.append({"timeSeconds": i * .05, "landmarks": landmarks})
        write_json(tmp_path / f"{identity}.json", {"format": "kickit-pose-landmarks", "version": 1,
                   "synchronization": {"sessionId": "session"}, "frames": frames})
        sources.append({"id": identity, "type": "pose-json", "path": f"{identity}.json",
                        "profile": camera["profile"], "time_offset_seconds": 0, "time_scale": 1})
    manifest = {"format": "kickit-session", "version": 1, "session_id": "session",
                "calibration": "calibration.json", "fps": 20, "cameras": sources}
    write_json(tmp_path / "session.json", manifest)
    return load_session(tmp_path / "session.json")


def test_complete_json_reconstruction(tmp_path):
    session = fixture(tmp_path)
    paths = extract(session, tmp_path / "cache")
    repeated = extract(session, tmp_path / "cache")
    assert paths == repeated
    motion, report = reconstruct(session, paths, tmp_path / "out")
    assert len(motion["frames"]) == 8
    assert report["camera_count"] == 3
    assert np.linalg.norm(np.asarray(motion["frames"][4]["joints"]["left_knee"]["xyz"]) - [.14, .1, 1.2]) < .001
    assert len(motion["frames"][0]["joints"]["left_knee"]["inliers"]) == 2


def test_parallel_extraction(tmp_path):
    session = fixture(tmp_path)
    assert len(extract(session, tmp_path / "cache", workers=2)) == 3


def test_profile_and_identity(tmp_path):
    session = fixture(tmp_path)
    manifest = json.loads((tmp_path / "session.json").read_text())
    manifest["cameras"][1]["id"] = manifest["cameras"][0]["id"]
    write_json(tmp_path / "bad.json", manifest)
    with pytest.raises(ValueError, match="duplicate"):
        load_session(tmp_path / "bad.json")
    data = json.loads((tmp_path / "session.json").read_text())
    data["cameras"][0]["profile"]["image_size"] = [640, 480]
    write_json(tmp_path / "bad-profile.json", data)
    with pytest.raises(ValueError, match="profile"):
        load_session(tmp_path / "bad-profile.json")
