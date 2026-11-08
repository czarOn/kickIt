import argparse
import logging
from pathlib import Path

from .calibration import calibrate, generate_board
from .detections import extract
from .motion import reconstruct
from .session import load_session, read_json, validate_calibration


def main():
    parser = argparse.ArgumentParser(description="Calibrated camera-agnostic offline pose pipeline")
    commands = parser.add_subparsers(dest="command", required=True)
    board = commands.add_parser("board")
    board.add_argument("config")
    board.add_argument("output")
    calibration = commands.add_parser("calibrate")
    calibration.add_argument("config")
    calibration.add_argument("output")
    check = commands.add_parser("validate")
    check.add_argument("manifest")
    check.add_argument("--allow-missing-cameras", action="store_true")
    imported = commands.add_parser("validate-calibration")
    imported.add_argument("path")
    run = commands.add_parser("reconstruct")
    run.add_argument("manifest")
    run.add_argument("output")
    run.add_argument("--cache", required=True)
    run.add_argument("--workers", type=int, default=1)
    run.add_argument("--model")
    run.add_argument("--allow-missing-cameras", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        if args.command == "board":
            generate_board(args.config, args.output)
        elif args.command == "calibrate":
            calibrate(args.config, args.output)
        elif args.command == "validate":
            session = load_session(args.manifest, args.allow_missing_cameras)
            logging.info("Validated %d camera sources", len(session["cameras"]))
        elif args.command == "validate-calibration":
            validate_calibration(read_json(args.path))
            logging.info("Imported calibration is valid")
        else:
            output = Path(args.output)
            if output.exists() and any(output.iterdir()):
                raise ValueError("Output directory must be absent or empty; originals are never overwritten")
            session = load_session(args.manifest, args.allow_missing_cameras)
            detections = extract(session, args.cache, args.workers, args.model)
            _, report = reconstruct(session, detections, output)
            logging.info("Reconstructed %d frames from %d cameras: %s", report["frames"],
                         report["camera_count"], report["status_counts"])
    except (ValueError, OSError, RuntimeError, KeyError) as error:
        logging.error("%s: %s", args.command, error)
        raise SystemExit(1) from error
