"""Compare exported glTF node-local animation to the quaternion handoff."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation, Slerp


def load_glb(path):
    payload = Path(path).read_bytes()
    if payload[:4] != b"glTF":
        raise ValueError("Not GLB")
    length = struct.unpack_from("<I", payload, 12)[0]
    document = json.loads(payload[20:20 + length])
    binary_header = 20 + length
    binary_size = struct.unpack_from("<I", payload, binary_header)[0]
    binary = payload[binary_header + 8:binary_header + 8 + binary_size]

    def accessor(index):
        value = document["accessors"][index]
        view = document["bufferViews"][value["bufferView"]]
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}[value["type"]]
        if value["componentType"] != 5126:
            raise ValueError("Expected float accessors")
        offset = view.get("byteOffset", 0) + value.get("byteOffset", 0)
        return np.frombuffer(binary, dtype="<f4", count=value["count"] * width, offset=offset).reshape(value["count"], width)
    return document, accessor


def check(directory):
    directory = Path(directory)
    animation = json.loads((directory / "bone-animation.json").read_text())
    document, accessor = load_glb(directory / "avatar.glb")
    assert animation["clips"] and len(document.get("animations", [])) == len(animation["clips"])
    assert all(not frame["bones"] for frame in animation["frames"] if not frame["valid"])
    expected = json.loads((directory / "evaluated-joints.json").read_text())
    parents = {child: index for index, node in enumerate(document["nodes"]) for child in node.get("children", [])}
    world_error = 0
    max_error = 0
    for clip, exported in zip(animation["clips"], document["animations"]):
        frames = [frame for frame in animation["frames"] if frame["valid"] and
                  clip["startTimeSeconds"] - 1e-6 <= frame["timeSeconds"] <= clip["endTimeSeconds"] + 1e-6]
        for channel in exported["channels"]:
            sampler = exported["samplers"][channel["sampler"]]
            node = document["nodes"][channel["target"]["node"]]["name"]
            kind = channel["target"]["path"]
            if node not in animation["rigNodes"] or kind not in ("rotation", "translation"):
                continue
            values = accessor(sampler["output"])
            times = accessor(sampler["input"]).flatten()
            for frame in frames:
                time = frame["timeSeconds"] + animation["glbTimeOffsetSeconds"]
                time = np.clip(time, times[0], times[-1])
                if kind == "rotation":
                    actual = values[0] if len(times) == 1 else Slerp(times, Rotation.from_quat(values))(time).as_quat()
                else:
                    actual = np.array([np.interp(time, times, values[:, i]) for i in range(3)])
                predicted = (frame["bones"][node]["rotation"] if kind == "rotation" else
                             frame["bones"][node].get("position", animation["restTransforms"][node]["position"]))
                if kind == "rotation":
                    actual_matrix = Rotation.from_quat(actual).as_matrix()
                    predicted_matrix = Rotation.from_quat(predicted).as_matrix()
                    error = np.max(np.abs(actual_matrix - predicted_matrix))
                else:
                    error = np.linalg.norm(actual - predicted)
                max_error = max(max_error, error)
        for frame in frames:
            time = frame["timeSeconds"] + animation["glbTimeOffsetSeconds"]
            transforms = {}
            for index, node in enumerate(document["nodes"]):
                transforms[index] = {
                    "translation": np.asarray(node.get("translation", [0, 0, 0])),
                    "rotation": np.asarray(node.get("rotation", [0, 0, 0, 1])),
                    "scale": np.asarray(node.get("scale", [1, 1, 1])),
                }
            for channel in exported["channels"]:
                sampler = exported["samplers"][channel["sampler"]]
                values = accessor(sampler["output"])
                times = accessor(sampler["input"]).flatten()
                sample = np.clip(time, times[0], times[-1])
                kind = channel["target"]["path"]
                if kind not in ("rotation", "translation", "scale"):
                    continue
                value = (values[0] if len(times) == 1 else Slerp(times, Rotation.from_quat(values))(sample).as_quat()
                         if kind == "rotation" else np.asarray([np.interp(sample, times, values[:, i]) for i in range(3)]))
                transforms[channel["target"]["node"]][kind] = value
            def world(index):
                value = transforms[index]
                local = np.eye(4)
                local[:3, :3] = Rotation.from_quat(value["rotation"]).as_matrix() @ np.diag(value["scale"])
                local[:3, 3] = value["translation"]
                return world(parents[index]) @ local if index in parents else local
            expected_frame = expected[animation["frames"].index(frame)]
            for index, node in enumerate(document["nodes"]):
                if node.get("name") not in animation["rigNodes"]:
                    continue
                x, y, z = expected_frame[node["name"]]
                world_error = max(world_error, np.linalg.norm(world(index)[:3, 3] - [x, z, -y]))
            for name, bone in frame["bones"].items():
                assert abs(np.linalg.norm(bone["rotation"]) - 1) < 1e-6
                if animation["restTransforms"][name]["parent"]:
                    assert "position" not in bone, "Only roots may translate"
    assert max_error < .001, max_error
    assert world_error < .001, world_error
    previous = {}
    for frame in animation["frames"]:
        for name, bone in frame["bones"].items():
            quaternion = np.asarray(bone["rotation"])
            if name in previous:
                assert np.dot(previous[name], quaternion) >= -1e-8, "Quaternion sign discontinuity"
            previous[name] = quaternion
    if animation.get("provenance", {}).get("motion") == "synthetic-rig-check":
        for frame in (frame for frame in expected if frame is not None):
            for side in ("Left", "Right"):
                for a, b, length in (("UpLeg", "Leg", .45), ("Leg", "Foot", .45),
                                     ("Arm", "ForeArm", .3), ("ForeArm", "Hand", .28)):
                    measured = np.linalg.norm(np.asarray(frame[f"mixamorig:{side}{a}"]) - frame[f"mixamorig:{side}{b}"])
                    assert abs(measured - length) < .001, "IK stretched a fixed limb"
                assert frame[f"mixamorig:{side}Leg"][1] < -.02, "Knee pole bent in wrong plane/direction"
        valid = [frame for frame in expected if frame is not None]
        assert valid[-1]["mixamorig:Hips"][0] - valid[0]["mixamorig:Hips"][0] > .12, "Root travel was lost"
    print(f"GLB/quaternion local error {max_error:.8f}; evaluated world position error {world_error:.8f} m")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory")
    check(parser.parse_args().directory)
