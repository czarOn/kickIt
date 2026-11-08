import cv2
import numpy as np
import pytest

from kickit_pipeline.calibration import board_from_config, calibrate, generate_board
from kickit_pipeline.session import write_json


@pytest.mark.parametrize("disconnected", [False, True])
def test_charuco_calibration(tmp_path, disconnected):
    spec = {"calibration_id": "synthetic-board", "max_reprojection_px": 3,
            "board": {"dictionary": "DICT_5X5_100", "squares_x": 7, "squares_y": 5,
                      "square_meters": .04, "marker_meters": .03}, "cameras": []}
    board = board_from_config(spec)
    texture = board.generateImage((1400, 1000), marginSize=0)
    k = np.array([[1000, 0, 640], [0, 1000, 360], [0, 0, 1]], dtype=float)
    square = np.array([[0, 0, 0], [.28, 0, 0], [.28, .2, 0], [0, .2, 0]], dtype=float)
    source = np.array([[0, 0], [1399, 0], [1399, 999], [0, 999]], dtype=np.float32)
    for identity, camera_x in (("a", 0), ("b", .12)):
        images = []
        for i in range(8):
            rv = np.array([.07 * (i - 3), .12 * (i % 3 - 1), .04 * i], dtype=float)
            t = np.array([-.14 + camera_x + .025 * (i % 2), -.1 + .015 * (i % 3), .75 + i * .045])
            corners, _ = cv2.projectPoints(square, rv, t, k, np.zeros(5))
            transform = cv2.getPerspectiveTransform(source, corners.reshape(-1, 2).astype(np.float32))
            image = cv2.warpPerspective(texture, transform, (1280, 720), borderValue=255)
            name = f"{identity}-{i}.png"
            assert cv2.imwrite(str(tmp_path / name), image)
            images.append({"shot_id": f"{identity if disconnected else 'shared'}-{i}", "path": name})
        spec["cameras"].append({"id": identity, "profile": {"id": identity, "image_size": [1280, 720],
                              "rotation_degrees": 0, "mirrored": False}, "images": images})
    write_json(tmp_path / "config.json", spec)
    generate_board(tmp_path / "config.json", tmp_path / "board.png")
    if disconnected:
        with pytest.raises(ValueError, match="Disconnected"):
            calibrate(tmp_path / "config.json", tmp_path / "calibration.json")
        return
    result = calibrate(tmp_path / "config.json", tmp_path / "calibration.json")
    assert result["diagnostics"]["shared_rms_px"] < 3
    centers = [-np.asarray(c["R"]).T @ np.asarray(c["t"]) for c in result["cameras"]]
    assert abs(np.linalg.norm(centers[0] - centers[1]) - .12) < .01


def test_invalid_board(tmp_path):
    spec = {"board": {"dictionary": "DICT_5X5_100", "squares_x": 7, "squares_y": 5,
                      "square_meters": .04, "marker_meters": .06}}
    with pytest.raises(ValueError, match="dimensions"):
        board_from_config(spec)
