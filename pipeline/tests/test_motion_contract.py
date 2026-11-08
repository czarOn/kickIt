import copy

import pytest

from kickit_pipeline.session import validate_motion
from make_motion import fixture


def test_generated_motion_contract():
    motion = fixture()
    assert validate_motion(motion) is motion


@pytest.mark.parametrize("field,value", [("version", True), ("fps", True), ("fps", 0), ("session_id", ""), ("frames", [])])
def test_invalid_motion_headers(field, value):
    motion = fixture()
    motion[field] = value
    with pytest.raises(ValueError):
        validate_motion(motion)


@pytest.mark.parametrize("joint", [None, {"xyz": [0, 0, 0], "status": "missing"},
                                   {"xyz": None, "status": "observed"},
                                   {"xyz": [True, 0, 0], "status": "observed"},
                                   {"xyz": [0, 0, float("inf")], "status": "observed"}])
def test_invalid_motion_joint(joint):
    motion = fixture()
    motion["frames"][0]["joints"]["left_hip"] = joint
    with pytest.raises(ValueError, match="left_hip"):
        validate_motion(motion)


def test_invalid_motion_time_and_names():
    motion = fixture()
    motion["frames"][1]["timeSeconds"] = .1
    with pytest.raises(ValueError, match="uniform"):
        validate_motion(motion)
    motion = fixture()
    motion["frames"][0]["joints"]["Hips"] = copy.deepcopy(motion["frames"][0]["joints"]["left_hip"])
    with pytest.raises(ValueError, match="anatomical"):
        validate_motion(motion)
