# Calibrated multi-camera motion pipeline

Offline workflow for any array of **two or more** fixed calibrated cameras:

```text
videos / image-landmark JSON -> timestamped 2D detections
  -> robust N-view metric triangulation -> one named 3D joint stream
  -> Blender fixed-length IK bake -> GLB / local bone quaternions -> Babylon.js
```

This is separate from the viewer's experimental **Fused cameras** mode, which combines monocular estimates without calibration. Existing comparison and fusion remain available. The live capture server still supports eight participants; offline processing has no fixed camera-count cap.

## Install

From the repository root, with Python 3.9+:

```sh
python3 -m venv pipeline/.venv
pipeline/.venv/bin/python -m pip install --upgrade pip
pipeline/.venv/bin/python -m pip install -e 'pipeline[video,test]'
pipeline/.venv/bin/python -m pip check
```

Omit `video` if processing only pose JSON. Blender 4.2 LTS is a separate executable; use its bundled Python. OpenCV is constrained to a binary-wheel-compatible range, and MediaPipe to 0.10.14: later Intel macOS wheels examined during validation declared macOS 14 internally even when their filenames claimed macOS 11. Unsupported platforms fail rather than overriding wheel checks.

## Calibrate the physical setup first

Copy [calibration-capture.json](examples/calibration-capture.json) to your private session folder. Assign stable camera IDs and profile IDs for each exact camera/lens, resolution, rotation and mirror setting.

```sh
pipeline/.venv/bin/kickit-pipeline board session/calibration-capture.json session/board.png
pipeline/.venv/bin/kickit-pipeline calibrate session/calibration-capture.json session/calibration.json
pipeline/.venv/bin/kickit-pipeline validate-calibration session/calibration.json
```

The example lists only one shot per camera as a template: add **at least six diverse usable board poses per camera**. Record simultaneous views with identical `shot_id` values, with enough shared shots to connect every camera to the others. Keep camera positions fixed while moving the board; use different tilts, distances and locations throughout each image. All images must already match the declared oriented/mirrored image profile. Calibration rejects disconnected groups and excessive residuals.

Print without distortion. The PNG includes a 20-pixel border: measure the **actual black/white board squares**, not the image edge. For the example, each square must measure 40 mm and each marker 30 mm. Set the initial board flat on the floor to make its XY plane the floor; +Z is the board normal. Inspect the resulting world orientation before interpreting foot heights. Reprojection error alone is not an accuracy guarantee.

External calibration import is supported with the same contract: pinhole `K`, OpenCV distortion coefficients, and proper `R`, `t` with:

```text
X_camera = R * X_world + t
world = meters, right-handed Z-up
```

There is no fisheye, moving-camera or automatic natural-feature calibration. Moving a phone, changing lens/zoom/crop/stabilization, or rotating/mirroring the analyzed image invalidates the calibration unless a matching profile is provided.

**The existing three recordings have no historical metric calibration. Recalibrating newly positioned phones cannot retroactively calibrate them.** Keep using their approximate fusion/comparison unless matching external historical calibration is available.

## Prepare the session and synchronize

Copy [session.json](examples/session.json); paths are relative to the manifest. Add an arbitrary array of camera objects whose IDs and entire `profile` match calibration:

- `type`: `pose-json` or `video`.
- `time_offset_seconds`, `time_scale`: explicit mapping `session_time = offset + source_time * scale`.
- `fps`: uniform output rate, 1–120.
- `settings`: optional overrides for the documented solver gates.

Shared browser pose timestamps retain their scheduled session origin, including delayed detections. Native movie uploads are not automatically synchronized: determine offsets/drift from independently verified signals. Equal frame indices and upload filenames are not clocks.

New browser exports record actual analysis dimensions and unmirrored image coordinates in `capture`. Legacy pose files require the manifest's explicit matching image profile. Triangulation uses normalized **image landmarks**, never estimated `worldLandmarks`. Exported image metadata, when present, must match. Hidden-page/interrupted-timing warnings require inspection before explicitly setting `accept_timing_warning: true` on that source.

The image profile is frozen when capture starts. A mid-capture resolution change stops capture with a visible message; existing points retain their original dimensions, even if the live camera changes before export.

For videos, supply a local MediaPipe Tasks pose-landmarker `.task` model:

```sh
pipeline/.venv/bin/kickit-pipeline validate session/session.json
pipeline/.venv/bin/kickit-pipeline reconstruct session/session.json session/reconstruction \
  --cache session/detection-cache --workers 2 --model /absolute/path/pose_landmarker.task
```

The CLI does not download models. Decode uses native PTS rather than assuming constant frame indices; rotation is clockwise before optional mirroring. A single athlete is expected; ambiguous multiple-person frames are omitted. Each bounded worker owns its detector, and detections are cached by source/model/profile/session hashes. Corrupt caches fail validation.

### Missing cameras: strict unless explicitly allowed

By default, a missing declared source or detection stream fails the run. If a camera did not record, explicitly opt into partial processing:

```sh
pipeline/.venv/bin/kickit-pipeline validate session/session.json --allow-missing-cameras
pipeline/.venv/bin/kickit-pipeline reconstruct session/session.json session/partial-reconstruction \
  --cache session/detection-cache --workers 2 --allow-missing-cameras
```

At least two calibrated source/detection streams must remain. Omitted camera IDs and reasons are logged and recorded in `source_summary`; quality includes declared/active/omitted counts, input/aligned frame counts and temporal overlap. The opt-in allows **absent files/streams only**: bad calibration/profiles, duplicates, corrupt inputs, permission failures and detector errors still fail. Empty joints in an otherwise valid frame remain a timed gap, not a skipped camera. No temporal overlap or no observed 3D joints produces explicit quality warnings.

The ideas in [next2](../next2/) strengthen these native contracts; there is deliberately no additional `session_config`/`camera_2d_stream` input dialect or duplicate parser. Keep anatomical `left_hip`/`right_hip` observations distinct; Blender derives pelvis from their reconstructed 3D midpoint. A rig bone named `Hips` is not a replacement for both anatomical hips.

## Reconstruction outputs and quality gates

- `motion-raw.json`: unchanged calibrated observations.
- `motion.json`: named 3D joints with short interior fills explicitly `estimated`.
- `quality.json`: coverage/status/reason counts, inlier counts and reprojection statistics.

All use versioned contracts; see [schemas](schemas/contracts.schema.json). Raw sources are never overwritten. JSON publication uses private temporary files and atomic exclusive publication; output directories must be absent or empty. A failed run may leave already completed derived files; inspect them and retry into a new output folder.

Defaults: confidence >=0.4, observation skew <=25 ms, ray intersection angle >=2 degrees, reprojection error <=3 pixels, at most 128 deterministic pair hypotheses. Final reconstruction uses all consensus inliers with confidence-weighted DLT and nonlinear refinement, not pairwise averaging. Two-view output is labeled `two-view-geometric` because it lacks redundant outlier consensus.

Raw low-confidence detections are retained; changing a solver threshold does not require re-extracting valid caches. Alignment keeps unequal/dropped-frame arrays intact and prefers the earlier observation in an equal-distance tie. No frame-index synchronization or NaN persistence is used.

Negative depth, poor geometry, occlusion or failed refinement produce explicit missing joints. No monocular estimate is substituted under a calibrated label. Interior gap fills require endpoint separation <=100 ms and implied speed <=15 m/s; there is no leading/trailing extrapolation. More cameras improve coverage, not guaranteed zero blind spots.

**Resource behavior:** videos are decoded frame-by-frame with bounded workers; raw video frames are not retained. Detection documents and output joint streams are currently retained in memory. `chunk_frames` bounds alignment work, not total recording memory. Very long sessions require sufficient RAM; no constant-memory claim is made.

## Blender bake and export

First exercise the freely generated test armature:

```sh
blender --background --python pipeline/blender_bake.py -- \
  --motion session/reconstruction/motion.json --output session/avatar --test-rig
```

For your licensed character, supply a `.blend` containing the armature and its skinned child meshes:

```sh
blender --background --python pipeline/blender_bake.py -- \
  --motion session/reconstruction/motion.json --output session/avatar \
  --rig /absolute/path/character.blend --mapping pipeline/rigs/mixamo.json
```

Adapt [mixamo.json](rigs/mixamo.json) to exact bone/armature names. Apply armature scale and remove source constraints; standard parent inheritance and contiguous limb chains are required. Source armature animations are cleared **only in the working copy**, with a notification. The original `.blend` is not saved over.

The mapped hips must be a root bone under the current root-only translation policy. Motion is validated before modifying the rig: anatomical joint names, finite coordinates, consistent observed/estimated/missing status and uniform increasing timestamps are required. Alignment uses a complete **observed** body frame, not an interpolated pose. Bone output carries calibration/source provenance and marks frames whose required-body joints include estimates.

Actor scale and alignment come from the first complete reliable body frame. Hips/root travel and torso orientation drive fixed-length, non-stretch two-bone IK with observed elbow/knee poles. Near-straight limbs retain pole direction; axial twist is inferred, not measured. Missing required-body intervals become separate clips. Feet/hands/head retain rest-relative orientation; this first implementation does not solve finger motion, measured wrist roll, physical contacts or technique scoring.

Outputs: `avatar.glb`, `bone-animation.json`, `evaluated-joints.json`, `baked.blend`. Files are staged privately before exclusive publication. Only root translation is animated; other local translations/rest lengths remain fixed. Quaternions are normalized, sign-continuous, **xyzw, glTF right-handed Y-up, parent-local**, not Blender's raw wxyz/matrix_basis. JSON preserves original timestamps and `glbTimeOffsetSeconds` maps them to GLB time.

## Viewer

The viewer loads a bundled 0.55-second synthetic avatar demo by default. Uncheck **Load synthetic avatar demo** to unload it; recheck to reload. Successfully loading your own GLB or bone-animation file deselects the demo. This fixture is not a recorded athlete or complete Poomsae. The checkbox keeps the demo loaded; select the rigged-avatar **View** to display it rather than camera points.

No new recording or manual file selection is needed for the demo. Custom GLB/JSON imports are grouped under **Advanced: load your own avatar and animation**. The panel explains availability: bone JSON requires a loaded rig, quaternion playback requires matching JSON, and embedded playback requires GLB animation groups. Rig playback is disabled in camera/fusion views because those use recorded points instead.

Open [poomsae.html](../poomsae.html), load **Rigged avatar GLB**, then its optional **Bone animation JSON**. Select **Rigged avatar**. Use existing play/pause/seek/speed controls. Choose **Baked GLB** or **Bone quaternions**; the latter requires matching JSON and exact rig node names. Controllers are mutually exclusive. JSON supplies original timeline/gap metadata; GLB alone uses its exported animation timeline.

Animation import checks rest rotations, positions and hierarchy against the loaded GLB, not just matching bone names. Clip segments must exactly cover valid runs; malformed masks, cyclic hierarchies and animated non-root translations are rejected.

Files are loaded locally, not uploaded by these controls. Babylon and its glTF loader use the existing CDN and require internet access. The LAN server allowlist includes the new helper, but an already running server needs a controlled restart to pick up that route. Do not restart during capture or while unsaved points remain on devices.

**Front / Back** buttons select opposite fixed viewing angles for comparison, fused and rigged playback. They rotate only the viewing camera: recorded joints, anatomical left/right, playback position, zoom and elevation remain unchanged. Drag to orbit freely. These are scene viewpoints, not automatic tracking of the athlete's face during turns.

## Validation

```sh
pipeline/.venv/bin/python -m pytest pipeline/tests -q
pipeline/.venv/bin/python pipeline/tests/make_motion.py /private/path/test-motion.json
blender --background --python pipeline/blender_bake.py -- \
  --motion /private/path/test-motion.json --output /private/path/test-avatar --test-rig
pipeline/.venv/bin/python pipeline/tests/check_export.py /private/path/test-avatar
pipeline/.venv/bin/python pipeline/tests/check_video.py \
  --model /absolute/path/pose_landmarker.task --output /private/path/test-pts.mp4
```

Open [rigged-playback.test.html](../tests/rigged-playback.test.html), plus existing motion/multiview tests, for browser contracts. Synthetic geometry covers 2/3/8/12/20 cameras, distortion, noise, outliers and missing views. Controlled Blender validation compares actual GLB hierarchy world positions with evaluated poses to <1 mm, as well as GLB/JSON local transforms. Blank-video validation exercises the actual model, orientation/mirroring and irregular PTS, but does not establish athlete detection accuracy.

On macOS, `pipeline/tests/check_javascript.py` runs the same contract tests in JavaScriptCore and tests capture-profile freezing. `check_avatar_controller.py TEST_AVATAR_DIR --babylon /path/to/babylon.js` compares both controllers at multiple timestamps using the actual Babylon library/animation groups with NullEngine; this checks animation mathematics, not a rendered browser screenshot. Supply the same public Babylon library used by the viewer. `pipeline/tests/benchmark.py --cameras N` measures a small JSON-adapter/reconstruction fixture in a fresh process.

For a single full-body synthetic test of the whole chain on macOS:

```sh
pipeline/.venv/bin/python pipeline/tests/check_end_to_end.py \
  --output /private/path/new-full-chain-demo \
  --blender /absolute/path/to/blender --babylon /absolute/path/to/babylon.js
```

It generates three calibrated camera observation files, runs the real reconstruction CLI with two workers, bakes the reconstructed motion with Blender, verifies the actual GLB hierarchy and Babylon controllers, checks missing intervals and confirms source files were not overwritten. No server is required. Load the resulting `avatar/avatar.glb` and `avatar/bone-animation.json` in the viewer to test the short generated movement. This is a test skeleton, not your athlete's recording.

For automated Blender invocations use `--python-exit-code 1` before `--python`; otherwise Blender may exit successfully despite a Python script error.

Validated baseline: 57 Python tests; generated-rig fixed limb lengths, knee pole direction, root travel, gap segmentation and quaternion continuity; GLB evaluated-position error <0.001 mm; Babylon baked/quaternion controller error <0.000001 in the controlled fixture. The full calibrated camera-observation -> CLI -> Blender -> Babylon chain and rendered browser loading/playback in both modes were exercised.

Measured Intel macOS fixture (8 output frames, 33 joints, two extraction workers, chunk size 256):

| Cameras | Runtime (s) | Parent peak (MiB) | Largest child peak (MiB) |
|---|---:|---:|---:|
| 2 | 2.204 | 65.14 | 63.53 |
| 12 | 18.647 | 66.16 | 63.52 |
| 20 | 47.128 | 67.66 | 63.70 |

These are small synthetic JSON fixtures, not video throughput measurements or aggregate process-pool memory. More views cost more solver work; no linear-speedup or long-session constant-memory claim is made.

Real athlete accuracy and final-character animation still require a matching physical calibration and your licensed rig. Synthetic tests prove pipeline mechanics, not measurement-grade performance on the old recordings.
