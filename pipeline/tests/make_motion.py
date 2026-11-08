"""Generate a deterministic metric rig fixture, not an athlete recording."""
import argparse
import math

from kickit_pipeline.session import JOINTS, WORLD, write_json


def fixture():
    frames = []
    for i in range(12):
        travel = i * .015
        points = {name: [travel, 0, 1.6] for name in JOINTS}
        points.update({"left_hip": [travel + .12, 0, 1], "right_hip": [travel - .12, 0, 1],
                       "left_shoulder": [travel + .2, 0, 1.55], "right_shoulder": [travel - .2, 0, 1.55]})
        for side, sign in (("left", 1), ("right", -1)):
            points.update({
                f"{side}_elbow": [travel + sign * .45, -.12, 1.4],
                f"{side}_wrist": [travel + sign * .65, -.3, 1.4],
                f"{side}_knee": [travel + sign * .12, -.1, .56],
                f"{side}_ankle": [travel + sign * .12, 0, .12],
                f"{side}_heel": [travel + sign * .12, .04, .04],
                f"{side}_foot_index": [travel + sign * .12, -.15, .04]})
        joints = {name: {"xyz": None if i in (4, 5) else value,
                         "status": "missing" if i in (4, 5) else "observed"} for name, value in points.items()}
        frames.append({"timeSeconds": i / 20, "joints": joints})
    return {"format": "kickit-motion", "version": 1, "world": WORLD, "fps": 20,
            "session_id": "synthetic-rig-check", "frames": frames}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output")
    write_json(parser.parse_args().output, fixture())
