import copy
import json
from itertools import permutations

import numpy as np
import pytest

from kickit_pipeline.motion import fill_gaps, nearest_frame
from kickit_pipeline.session import DEFAULTS, JOINTS, WORLD, validate_calibration, write_json
from kickit_pipeline.triangulation import projection, solve_joint


def cameras(count):
    result = {}
    for index in range(count):
        angle = index * 2 * np.pi / count
        center = np.array([3 * np.cos(angle), 3 * np.sin(angle), 1.5])
        target = np.array([0, 0, 1])
        z = target - center
        z /= np.linalg.norm(z)
        x = np.cross(z, [0, 0, 1])
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        r = np.array([x, y, z])
        result[f"cam-{index:03}"] = {
            "id": f"cam-{index:03}", "R": r.tolist(), "t": (-r @ center).tolist(),
            "K": [[900, 0, 640], [0, 900, 360], [0, 0, 1]], "distortion": [.08, -.02, .001, -.001, 0],
            "model": "pinhole", "profile": {"id": "fixed", "image_size": [1280, 720], "rotation_degrees": 0, "mirrored": False}}
    return result


def observations(calibration, point):
    return {identity: {"xy": projection(camera, point).tolist(), "confidence": 1}
            for identity, camera in calibration.items()}


@pytest.mark.parametrize("count", [2, 3, 8, 12, 20])
def test_noiseless_n_views(count):
    calibration = cameras(count)
    point = [.2, .15, 1.3]
    result = solve_joint(observations(calibration, point), calibration)
    assert result["status"] == "observed"
    assert np.linalg.norm(np.asarray(result["xyz"]) - point) < .001
    assert len(result["inliers"]) == count
    validate_calibration({"format": "kickit-calibration", "version": 1, "calibration_id": "test",
                          "world": WORLD, "cameras": list(calibration.values())})


@pytest.mark.parametrize("count", [2, 3, 8, 12, 20])
def test_noisy_n_views(count):
    calibration = cameras(count)
    rng = np.random.default_rng(12)
    errors = []
    for _ in range(20):
        point = rng.uniform([-.3, -.3, .8], [.3, .3, 1.7])
        data = observations(calibration, point)
        for value in data.values():
            value["xy"] = (np.asarray(value["xy"]) + rng.normal(0, 1, 2)).tolist()
        result = solve_joint(data, calibration)
        assert result["xyz"] is not None
        errors.append(np.linalg.norm(np.asarray(result["xyz"]) - point))
    assert np.median(errors) < .03


def test_outlier_missing_and_order():
    calibration = cameras(8)
    point = [.1, .1, 1.1]
    data = observations(calibration, point)
    data["cam-000"]["xy"] = [40, 60]
    data["cam-001"]["confidence"] = 0
    solved = solve_joint(data, calibration)
    assert "cam-000" not in solved["inliers"]
    assert "cam-001" not in solved["inliers"]
    assert np.linalg.norm(np.asarray(solved["xyz"]) - point) < .001
    reversed_result = solve_joint(dict(reversed(list(data.items()))), dict(reversed(list(calibration.items()))))
    assert reversed_result["xyz"] == solved["xyz"]


def test_geometry_failure():
    calibration = cameras(2)
    data = observations(calibration, [0, 0, 1])
    data["cam-000"]["confidence"] = .399
    assert solve_joint(data, calibration)["reason"] == "fewer-than-two-views"
    calibration["cam-001"] = {**calibration["cam-000"], "id": "cam-001"}
    data = observations(calibration, [0, 0, 1])
    assert solve_joint(data, calibration)["xyz"] is None


def test_capture_profile_rotation_invalid():
    data = {"format": "kickit-calibration", "version": 1, "calibration_id": "test",
            "world": WORLD, "cameras": list(cameras(2).values())}
    data["cameras"][0]["R"][0][0] = 5
    with pytest.raises(ValueError, match="proper rotation"):
        validate_calibration(data)


def test_skew_and_no_extrapolation():
    frames = [{"timeSeconds": .1}, {"timeSeconds": .15}]
    assert nearest_frame(frames, .125, .025) is not None
    assert nearest_frame(frames, .126, .023) is None
    assert nearest_frame(frames, .099, .025) is None


def test_bounded_gaps():
    frames = [{"timeSeconds": i * .05, "joints": {
        name: {"xyz": [i * .01, 0, 1] if i in (0, 2, 6) else None, "status": "observed" if i in (0, 2, 6) else "missing"}
        for name in JOINTS}} for i in range(7)]
    fill_gaps(frames, .1)
    assert frames[1]["joints"]["left_knee"]["status"] == "estimated"
    assert frames[3]["joints"]["left_knee"]["xyz"] is None


def test_output_never_overwrites(tmp_path):
    target = tmp_path / "motion.json"
    write_json(target, {"value": 1})
    with pytest.raises(FileExistsError):
        write_json(target, {"value": 2})
    assert json.loads(target.read_text()) == {"value": 1}
    assert list(tmp_path.glob(".kickit-*")) == []


def test_confidence_boundary():
    calibration = cameras(2)
    data = observations(calibration, [.1, .1, 1.2])
    data["cam-000"]["confidence"] = .4
    assert solve_joint(data, calibration)["status"] == "observed"
    data["cam-000"]["confidence"] = .399999
    assert solve_joint(data, calibration)["reason"] == "fewer-than-two-views"


def parallel_cameras(angle):
    calibration = cameras(2)
    for index, camera in enumerate(calibration.values()):
        camera["R"] = np.eye(3).tolist()
        camera["t"] = [-index * np.tan(np.radians(angle)), 0, 0]
    return calibration


def test_ray_angle_boundary_and_negative_depth():
    calibration = parallel_cameras(2)
    data = observations(calibration, [0, 0, 1])
    assert solve_joint(data, calibration)["status"] == "observed"
    calibration = parallel_cameras(1.999)
    assert solve_joint(observations(calibration, [0, 0, 1]), calibration)["reason"] == "degenerate-ray-angle"
    calibration = parallel_cameras(20)
    assert solve_joint(observations(calibration, [0, 0, -1]), calibration)["xyz"] is None


def test_added_view_influences_estimate():
    calibration = cameras(3)
    point = [.1, .1, 1.2]
    data = observations(calibration, point)
    two = solve_joint({k: v for k, v in data.items() if k != "cam-002"}, calibration)
    data["cam-002"]["xy"][0] += 1
    three = solve_joint(data, calibration)
    assert len(three["inliers"]) == 3
    assert np.linalg.norm(np.asarray(two["xyz"]) - three["xyz"]) > 1e-5
