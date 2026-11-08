import json
from pathlib import Path
import subprocess

import pytest
from jsonschema import Draft202012Validator

from kickit_pipeline.detections import extract, pose_json, validate_detections
from kickit_pipeline.motion import nearest_frame, reconstruct
from kickit_pipeline.session import read_json, write_json, load_session
from test_adapters import fixture


def replace_json(path, data):
    path.write_text(json.dumps(data))


def test_missing_source_policy(tmp_path, caplog):
    fixture(tmp_path)
    (tmp_path / "cam-002.json").unlink()
    with pytest.raises(ValueError, match="missing source"):
        load_session(tmp_path / "session.json")
    session = load_session(tmp_path / "session.json", allow_missing_cameras=True)
    paths = extract(session, tmp_path / "cache")
    motion, report = reconstruct(session, paths, tmp_path / "out")
    assert report["camera_count"] == 2
    assert report["declared_camera_count"] == 3
    assert report["omitted_camera_count"] == 1
    assert report["source_summary"]["omitted_cameras"] == [{"camera_id": "cam-002", "reason": "source-file-absent"}]
    assert "omitting absent source" in caplog.text
    assert str(tmp_path) not in json.dumps(motion["source_summary"])
    (tmp_path / "cam-001.json").unlink()
    with pytest.raises(ValueError, match="At least two"):
        load_session(tmp_path / "session.json", allow_missing_cameras=True)


def test_missing_detection_policy(tmp_path, caplog):
    session = fixture(tmp_path)
    paths = extract(session, tmp_path / "cache")
    with pytest.raises(ValueError, match="missing"):
        reconstruct(session, paths[:2], tmp_path / "strict")
    session = load_session(tmp_path / "session.json", allow_missing_cameras=True)
    _, report = reconstruct(session, paths[:2], tmp_path / "partial")
    assert report["camera_count"] == 2
    assert report["source_summary"]["omitted_cameras"][0]["reason"] == "detection-stream-absent"
    assert "omitting absent detection stream" in caplog.text
    with pytest.raises(ValueError, match="At least two"):
        reconstruct(session, paths[:1], tmp_path / "single")
    with pytest.raises(ValueError, match="match"):
        reconstruct(session, [paths[0], paths[0]], tmp_path / "duplicate")


def test_partial_mode_does_not_hide_corruption(tmp_path):
    fixture(tmp_path)
    (tmp_path / "cam-002.json").unlink()
    manifest = read_json(tmp_path / "session.json")
    manifest["cameras"][2]["profile"]["image_size"] = [1, 1]
    replace_json(tmp_path / "session.json", manifest)
    with pytest.raises(ValueError, match="profile"):
        load_session(tmp_path / "session.json", allow_missing_cameras=True)
    manifest["cameras"][2]["profile"]["image_size"] = [1280, 720]
    replace_json(tmp_path / "session.json", manifest)
    (tmp_path / "cam-001.json").write_text("{ broken")
    session = load_session(tmp_path / "session.json", allow_missing_cameras=True)
    with pytest.raises(ValueError):
        extract(session, tmp_path / "cache")


@pytest.mark.parametrize("bad_frame", [
    None, [], {"timeSeconds": True, "joints": {}}, {"timeSeconds": 0, "joints": []},
    {"timeSeconds": 0, "joints": {"left_hip": None}},
    {"timeSeconds": 0, "joints": {"Hips": {"xy": [1, 2], "confidence": 1}}},
    {"timeSeconds": 0, "joints": {"left_hip": {"xy": [True, 2], "confidence": 1}}},
    {"timeSeconds": 0, "joints": {"left_hip": {"xy": [1, 2], "confidence": True}}},
    {"timeSeconds": 0, "joints": {"left_hip": {"xy": [1, 2], "confidence": 1.01}}},
    {"timeSeconds": 0, "joints": {"left_hip": {"xy": [1, float("nan")], "confidence": 1}}},
])
def test_contextual_detection_errors(tmp_path, bad_frame):
    session = fixture(tmp_path)
    data = pose_json(session["cameras"][0], session["session_id"])
    data["frames"] = [bad_frame]
    with pytest.raises(ValueError, match="cam-000"):
        validate_detections(data, session["cameras"][0])


def test_cache_content_and_threshold_independence(tmp_path):
    session = fixture(tmp_path)
    paths = extract(session, tmp_path / "cache")
    session["settings"]["confidence"] = .9
    assert paths == extract(session, tmp_path / "cache")
    data = read_json(paths[0])
    data["frames"][1]["timeSeconds"] = data["frames"][0]["timeSeconds"]
    replace_json(Path(paths[0]), data)
    with pytest.raises(ValueError, match="timestamp"):
        extract(session, tmp_path / "cache")


def test_profile_metadata_validation(tmp_path):
    session = fixture(tmp_path)
    camera = session["cameras"][0]
    data = read_json(camera["resolved_path"])
    data["capture"] = {k: v for k, v in camera["profile"].items() if k != "id"}
    replace_json(Path(camera["resolved_path"]), data)
    assert pose_json(camera, session["session_id"])["frames"]
    data["capture"]["image_size"] = [720, 1280]
    replace_json(Path(camera["resolved_path"]), data)
    with pytest.raises(ValueError, match="metadata mismatch"):
        pose_json(camera, session["session_id"])


def test_drift_dropped_frames_and_no_overlap(tmp_path):
    session = fixture(tmp_path)
    camera = session["cameras"][0]
    camera["time_offset_seconds"], camera["time_scale"] = .02, 1.01
    data = pose_json(camera, session["session_id"])
    assert data["frames"][1]["timeSeconds"] == pytest.approx(.0705)
    paths = extract(session, tmp_path / "cache")
    late = read_json(paths[2])
    for frame in late["frames"]:
        frame["timeSeconds"] += 10
    replace_json(Path(paths[2]), late)
    _, report = reconstruct(session, paths, tmp_path / "out")
    assert report["sources"]["cam-002"]["start_seconds"] == pytest.approx(10.1)
    assert report["sources"]["cam-002"]["input_frames"] == 6
    assert report["temporally_overlapping_frames"] > 0
    other = read_json(paths[1])
    for frame in other["frames"]:
        frame["timeSeconds"] += 20
    replace_json(Path(paths[1]), other)
    _, report = reconstruct(session, paths, tmp_path / "no-overlap")
    assert report["temporally_overlapping_frames"] == 0
    assert "no-temporal-overlap" in report["warnings"]


def test_exact_skew_and_earlier_tie():
    frames = [{"timeSeconds": .1}, {"timeSeconds": .15}]
    assert nearest_frame(frames, .125, .025) is frames[0]
    assert nearest_frame(frames, .125, .024999) is None
    assert nearest_frame(frames, .05, .1) is None


def test_schemas_and_native_examples(tmp_path):
    root = Path(__file__).parents[1]
    schema = read_json(root / "schemas/contracts.schema.json")
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    session = fixture(tmp_path)
    validator.validate(read_json(tmp_path / "session.json"))
    validator.validate(read_json(tmp_path / "calibration.json"))
    paths = extract(session, tmp_path / "cache")
    for path in paths:
        validator.validate(read_json(path))
    motion, _ = reconstruct(session, paths, tmp_path / "out")
    validator.validate(motion)
    for name in ("session", "detections", "motion", "bone-animation"):
        validator.validate(read_json(root / f"examples/{name}.json"))


def test_cli_missing_camera(tmp_path):
    fixture(tmp_path)
    (tmp_path / "cam-002.json").unlink()
    import sys
    command = [sys.executable, "-c", "from kickit_pipeline.cli import main; main()", "validate", str(tmp_path / "session.json")]
    strict = subprocess.run(command, capture_output=True, text=True)
    assert strict.returncode == 1 and "cam-002" in strict.stderr
    partial = subprocess.run(command + ["--allow-missing-cameras"], capture_output=True, text=True)
    assert partial.returncode == 0 and "omitting absent source" in partial.stderr
    run = subprocess.run([sys.executable, "-c", "from kickit_pipeline.cli import main; main()", "reconstruct",
                          str(tmp_path / "session.json"), str(tmp_path / "out"),
                          "--cache", str(tmp_path / "cache"), "--allow-missing-cameras"], capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    assert read_json(tmp_path / "out/quality.json")["camera_count"] == 2


def test_partial_mode_permission_errors_are_fatal(tmp_path, monkeypatch):
    fixture(tmp_path)
    original = Path.stat
    def fail_permission(path, *args, **kwargs):
        if path.name == "cam-001.json":
            raise PermissionError("test unreadable source")
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, "stat", fail_permission)
    with pytest.raises(PermissionError, match="unreadable"):
        load_session(tmp_path / "session.json", allow_missing_cameras=True)
