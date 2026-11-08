"""Build the local trainer example from one camera or an explicitly selected shared recording set."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recordings", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, default=Path("trainer-reference.js"))
    parser.add_argument("--start", type=float, help="Explicitly confirmed cut start in original session seconds")
    parser.add_argument("--end", type=float, help="Explicitly confirmed cut end in original session seconds")
    args = parser.parse_args()
    if not 1 <= len(args.recordings) <= 3:
        parser.error("Choose 1–3 recordings; multiple cameras must share a session")
    if (args.start is None) != (args.end is None):
        parser.error("--start and --end must be supplied together")
    root = Path(__file__).resolve().parents[1]
    runtime = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc")
    if not runtime.is_file():
        raise RuntimeError("This fixture builder requires macOS JavaScriptCore")
    paths = [str(p.resolve()) for p in args.recordings]
    script = """
globalThis.window=globalThis;
""" + (root / "motion-tracker.js").read_text() + (root / "multiview.js").read_text() + (root / "trainer-core.js").read_text() + """
const sources=PATHS.map(path=>JSON.parse(readFile(path)));
if(!sources.every(source=>KickitMotion.validate(source,{requireWorld:true})))
  throw Error("Invalid original recording.");
let originalRecording=sources[0];
if(sources.length>1){
  const fused=KickitFusion.fuseShared(sources);
  if(!fused.frames)throw Error("Cannot fuse selected recordings: "+fused.reason);
  originalRecording=KickitTrainer.prepare(KickitFusion.sharedRecording(sources,fused));
}
const cut=CUT;
const recording=cut===null?originalRecording:KickitTrainer.trimSequence(originalRecording,cut[0],cut[1]);
print(JSON.stringify({recording,...(cut===null?{}:{originalRecording}),sources:PATHS.map(path=>path.split("/").pop())}));
""".replace("PATHS", json.dumps(paths)).replace("CUT", json.dumps(
        None if args.start is None else [args.start, args.end], allow_nan=False))
    with tempfile.TemporaryDirectory(prefix="kickit-trainer-") as directory:
        source = Path(directory) / "build.js"
        source.write_text(script)
        result = subprocess.run([str(runtime), str(source)], text=True, capture_output=True, check=True)
    reference = json.loads(result.stdout)
    args.output.write_text("globalThis.KickitTrainerReference=" +
                           json.dumps(reference, separators=(",", ":")) + ";\n")
    print(f"Built {args.output}: {len(reference['recording']['frames'])} frames from {len(paths)} camera(s)")


if __name__ == "__main__":
    main()
