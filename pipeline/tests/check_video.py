"""Exercise actual PyAV PTS decoding and MediaPipe with an explicitly supplied model."""
import argparse
from fractions import Fraction
from pathlib import Path

import av
import numpy as np

from kickit_pipeline.detections import validate_detections, video


def check(model, output):
    path = Path(output)
    if path.exists():
        raise ValueError("Test movie must not overwrite a file")
    with av.open(str(path), "w") as container:
        stream = container.add_stream("mpeg4", rate=30)
        stream.width, stream.height, stream.pix_fmt = 320, 240, "yuv420p"
        stream.time_base = Fraction(1, 1000)
        for timestamp in (0, 40, 110, 180):
            frame = av.VideoFrame.from_ndarray(np.zeros((240, 320, 3), dtype=np.uint8), format="rgb24")
            frame.pts, frame.time_base = timestamp, Fraction(1, 1000)
            for packet in stream.encode(frame):
                container.mux(packet)
        for packet in stream.encode():
            container.mux(packet)
    with av.open(str(path)) as container:
        native_times = [float(frame.pts * frame.time_base) for frame in container.decode(video=0)]
    camera = {"id": "test-video", "resolved_path": str(path), "time_offset_seconds": .5, "time_scale": 1.001,
              "profile": {"id": "rotated-test", "image_size": [240, 320], "rotation_degrees": 90, "mirrored": True}}
    result = validate_detections(video(camera, model), camera)
    assert len(result["frames"]) == 4
    assert np.allclose([frame["timeSeconds"] for frame in result["frames"]], .5 + np.asarray(native_times) * 1.001)
    assert len(set(np.diff(native_times).round(5))) > 1, "Fixture must have irregular PTS"
    assert all(not frame["joints"] for frame in result["frames"]), "Blank frames must remain missing"
    print(f"Actual MediaPipe/PyAV extraction passed; native PTS: {native_times}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    check(args.model, args.output)
