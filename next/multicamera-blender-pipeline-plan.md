# Camera-agnostic Blender/Python pipeline

## Approved next2 integration revision

Both `next2/The Data Parsing Layer Script.md` and `next2/the JSON data structure for your multi-camera tracking engine.md` were reviewed completely. Their stage separation, stable camera identities, independent timelines and confidence-based blind spots are integrated into existing native contracts, not copied as another parser/input dialect.

Confirmed decisions:

- Keep current session/calibration/detection/motion/bone-animation formats; no external-format importer or aniposelib migration.
- Missing cameras fail by default. Explicit `--allow-missing-cameras` may omit absent sources/streams, with diagnostics and at least two calibrated streams remaining.
- Malformed data, unknown/duplicate IDs, profile/calibration mismatches, permission errors and detector failures remain fatal.
- Preserve timestamps, explicit offsets/drift and unequal frame arrays. Align within bounded skew; equal-distance ties choose the earlier sample.
- Retain raw confidence for audit/cache reuse. Filter at triangulation and serialize gaps explicitly, never NaN/Infinity.
- Keep anatomical left/right hips separate; derive pelvis after 3D reconstruction and map to `Hips` only in Blender.

The sketches contain invalid/incomplete JSON/Python, a camera-count mismatch, timestamp-discarding “alignment,” silent malformed-joint skipping and rig/anatomical naming ambiguity. None of those behaviors are adopted.

Implementation surfaces: shared validators/schemas under `pipeline/`, CLI source policy, timeline/coverage diagnostics, frozen capture-image metadata in `pose.html`, tests and documentation. Existing comparison/fusion modes, recordings, source rigs and live server membership remain unchanged.

Integration verification: Python parsing/geometry/calibration regressions; actual MediaPipe/PyAV irregular-PTS extraction; generated Blender rig with fixed limb lengths, knee poles, root travel, gaps and quaternion continuity; GLB hierarchy round-trip; numerical Babylon baked/quaternion controller comparison; JavaScript contracts/capture-profile tests; server build without restart. See [usage and measured resource behavior](../pipeline/README.md).

Physical calibrated athlete recordings and a licensed final character remain external prerequisites. Synthetic/NullEngine tests do not claim final-character accuracy or replace rendered real-data validation. The live server's new helper allowlist has not been deployed by restarting it.

### Original-plan continuation: full-chain acceptance

A full-body synthetic end-to-end runner now generates three camera-observation streams, runs the actual CLI reconstruction, bakes that reconstructed stream in Blender, compares GLB hierarchy and Babylon controllers, verifies preserved gaps and source hashes, and exports a locally loadable test avatar. This goes beyond testing reconstruction and Blender with unrelated fixtures.

Motion-to-Blender validation is shared with Python contracts. The viewer now verifies compatible rest transforms/hierarchy and exact clip/validity runs. Complete observed-body alignment is required; estimated-body frames and calibration/source provenance remain explicit in bone output. The mapped hips must be a root under the initial root-translation policy.

57 Python tests pass. The generated full-chain avatar was loaded in a fresh browser tab with both playback modes and a missing interval verified, without modifying the existing recording-comparison tab or restarting the server. Real calibrated athlete/final-character acceptance remains open.

## Approved approach

```text
N camera videos / pose JSON + calibration + timing manifest
 -> independent timestamped 2D detections
 -> robust calibrated N-view triangulation
 -> metric named 3D joints with quality/validity
 -> Mixamo-compatible Blender IK and evaluated bake
 -> animated GLB + local xyzw bone quaternions
 -> Babylon rigged-avatar playback
```

Support arbitrary N (tested at 2/3/8/12/20), not hardcoded camera slots. Preserve existing browser comparison and approximate fusion. The live eight-camera joining limit is unchanged.

Inputs require matching known-size ChArUco or imported calibration: K, distortion, world-to-camera R/t, image dimensions/orientation/profile and timestamp mapping. Old normalized landmarks need explicit matching capture metadata; estimated MediaPipe world points are not triangulation ground truth.

Use Python NumPy/OpenCV-contrib/SciPy for calibration and weighted DLT, deterministic bounded RANSAC and robust reprojection refinement. PyAV supplies video PTS; MediaPipe is the optional detector. Bound worker count and processing chunks.

Use a metric right-handed Z-up world and explicit camera/Blender/glTF conversions. Version schemas for observations, unified 3D and parent-local xyzw rotations. Keep missing samples null, provenance, inliers and residuals.

Initial quality gates: confidence 0.4, temporal skew 25 ms, minimum ray angle 2 degrees and reprojection threshold 3 px. Interior fills are bounded at 100 ms and marked estimated; no long-gap interpolation or extrapolation.

Mixamo mapping is configurable. Generate a test armature; a licensed final character must be supplied separately. Create external IK targets and elbow/knee poles, disable stretching, preserve fixed lengths, align rest frames and actor scale, then visually bake evaluated deform bones. Twist remains estimated where unobservable.

Export GLB and JSON in matching glTF node-local conventions, not raw Blender matrix_basis. Split invalid motion into segments. Browser GLB and quaternion controllers are mutually exclusive and share playback controls.

## Todos

1. Package, schemas, manifest validation and arbitrary-N fixtures.
2. ChArUco generation/calibration/import with connected shared-world diagnostics.
3. Video/legacy adapters, timestamps, capture metadata and bounded workers.
4. Weighted DLT, robust all-inlier refinement and geometry rejection.
5. Unified metric motion, reports and marked bounded fills.
6. Mixamo mapping, generated armature, IK and evaluated bake.
7. GLB/quaternion export and round-trip checks.
8. Browser rigged playback alongside existing modes.
9. End-to-end tests, documentation and calibrated real-data verification.

Calibration and detection both depend on contracts; triangulation depends on both. Motion, Blender, exports and browser follow that order. End-to-end validation depends on all stages.

## Acceptance and limitations

Test N=2/3/8/12/20 and camera permutations; <1 mm noiseless synthetic error; <30 mm median on documented fixed-seed 1-pixel-noise geometry. Test outliers, missing views, distortion, low-angle/negative-depth geometry, irregular PTS, calibration/profile mismatch and exact gates.

Test Blender rest/bend/root/stretch/pole/gaps, normalized continuous rotations and GLB/quaternion pose agreement within 1 mm on a controlled rig. Benchmark resources without promising linear speedup.

All three original suggestions here were reviewed. Their assumed aniposelib APIs, target-bone space handling and claimed automatic bake need replacement. More cameras do not guarantee zero blind spots, exact metric calibration or measured axial twist.

Real athlete accuracy requires matching historical calibration and capture settings. Blender availability and a licensed final character are explicit verification prerequisites. No native camera control, live streaming, moving-camera calibration, multi-athlete tracking or technique grading.
