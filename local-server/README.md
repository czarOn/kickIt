# Private LAN recording server

## Calibrated offline avatar reconstruction

The separate [Python/Blender pipeline](../pipeline/README.md) reconstructs one metric motion stream from any number of fixed calibrated cameras, then exports a rigged GLB/avatar animation for the Poomsae viewer. Historical uncalibrated point files remain suitable for comparison/experimental fusion, not automatically calibrated 3D. New point captures retain their original analyzed image dimensions.

The viewer's local GLB and bone-animation inputs do not upload assets. Its new static playback helper requires a controlled server restart to deploy the updated allowlist; never restart during capture or with unsaved device points. The offline pipeline does not change the live eight-camera limit or trigger server restarts.

This experimental server serves KickIt over HTTPS on a selected private IPv4 address. It saves explicitly submitted pose landmarks to `poomse/` and uploaded movie files to `movies/` on this computer. It does not capture video or audio itself, provide user accounts, or upload data to the internet. Use a trusted home network only. Anyone with access to the recording folders can read their files.

## Interactive Poomsae coach

Open `/trainer.html` from the playback or camera page. This separate, silent prototype defaults to the existing bundled GLB rest rig with fixed bone lengths. Your selected recording drives torso and limb rotations through `KickitRigged.Avatar.renderPose`; the synthetic demo animation is not played. Hands, feet and head inherit the rest rig's orientation: fingers, foot placement and gaze are not reconstructed. Camera roll/depth errors are not corrected, and this is not calibrated 3D or the offline Blender IK bake. **Coach view → Original landmarks** retains the previous point display for comparison. WebGL/internet loading errors are shown explicitly; choose landmarks if the rig is unavailable. Matching, target camera overlay, segmentation and exports still use the original landmarks, not the retargeted rig, so display proportions do not alter assessment or recordings.

Enable the selfie camera, then **Show step**. The coach demonstrates, freezes at the target, and advances after 0.9 seconds of matching observations. **Pause**, **Repeat slowly**, **Skip step**, and a step selector are available. Colors, text, target overlay, and a slow-repeat suggestion are independently selectable. Hidden/stale points never satisfy the hold.

Segments use approximate landmark stops; review the flagged intervals and edit/split boundaries before practice. Edits remain in the page's memory and reset on reload or changing recordings. Matching compares body-relative limb directions, with adjustable 20/30/45-degree tolerances. It removes facing and does **not** assess form directions, balance, power, technique, or the entire movement. The target overlay is approximate rather than a calibrated registration onto the student. The camera stays local, requests no audio and never records/uploads student points. MediaPipe code/model downloads need internet access and a trusted secure context; GPU failure is reported before attempting CPU.

**Easy** is the default matching mode for uncalibrated cameras. It weights estimated depth at 0.2, uses RMS segment-angle error per limb, requires mean limb error at most 40 degrees, each limb at most 60 degrees, and no segment over 90 degrees. Student landmark confidence can be 0.35 instead of 0.5, but all required joints must still be in frame; missing joints never pass. The original 20/30/45-degree 3D modes remain available. Across modes, glitches up to 300 ms preserve accumulated hold time without adding time; only consecutive matching observations contribute (at most 200 ms per observation). Longer interruptions reset progress. Diagnostics show matching limb count and accumulated time. These are prototype similarity thresholds, not validated technique scores.

The compact `trainer-reference.js` bundle is derived from the three selected originals using existing experimental shared-session fusion. It preserves source filenames and gaps; original recordings are untouched. The personal reference bundle is Git-ignored. **The example contains the user's motion and is served to anyone able to open this trusted-LAN page**, independently of protected management downloads. Do not deploy that asset publicly without permission. Regenerate it only with explicitly selected files:

```sh
python3 pipeline/build_trainer_reference.py poomse/<camera-a>.json poomse/<camera-b>.json poomse/<camera-c>.json
```

After explicitly confirming boundaries, add `--start <seconds> --end <seconds>` to persist a trimmed default lesson. Both values are original session times, not rebased playback time. This retains the full fused reference in the local bundle for **Restore full recording**, leaves the three source files untouched, and records `sequenceTrim.confirmed` provenance. The builder never guesses boundaries or treats a missing clap marker as a detected clap.

The builder accepts 1–3 recordings and uses macOS JavaScriptCore. With one camera it retains the original points and sampling, without fusion. With multiple cameras it requires shared-session timing and downsamples the fused stream to 0.15-second intervals. To use one camera, pass only its file path to the command above. Custom 1–3 recording imports stay in browser memory; multi-camera imports require matching shared-session timing. The new static routes require a controlled restart after building the server, never during capture. Physical-device camera and instructional usefulness still require real student/coach validation.

## Start

### Optional home capture mode

Add `--home-capture` after the private IP address to explicitly allow recording, timing synchronization and movie uploads without a code:

```sh
~/.kickit-dotnet/dotnet run --project local-server/KickItLocalServer.csproj -- 192.168.50.154 --home-capture
```

Default startup remains authenticated. Home mode still requires HTTPS, the exact server origin for writes and all upload limits. **Every device on the LAN can join, trigger/stop capture and upload files in this mode.** Use only on your trusted home network. Management, listing/download through management and deletion still require the rotating access code. Restart without the flag to restore code-protected capture. Reload device pages after changing mode, only after saving existing points.

The camera page now explicitly selects front/selfie or rear camera. Where the browser exposes camera zoom capabilities, it shows their supported range; select the lowest value for the widest available view. Zoom changes are blocked during joined/capturing sessions. Changing camera requires stopping/leaving first. Safari may not expose front-camera zoom or an ultraswide lens; browser zoom cannot create a wider optical field of view. Lens/zoom changes invalidate matching metric calibration.

With the .NET 8 SDK installed, find the PC's private IPv4 address (`Get-NetIPAddress -AddressFamily IPv4` in PowerShell) and run from the repository root, replacing the example address:

```powershell
dotnet run --project .\local-server\KickItLocalServer.csproj -- 192.168.1.25
```

Keep the process running. It prints the HTTPS address, certificate path and SHA-256 fingerprint, access-code file location and recording folder. The access code is regenerated every time the server starts; open the file in `%LOCALAPPDATA%\KickItLocalServer\access-code.txt` on the PC and enter it on each device. Do not send the code to people who should not upload.

On macOS, find the Wi-Fi address with `ipconfig getifaddr en0` and run:

```sh
dotnet run --project local-server/KickItLocalServer.csproj -- 192.168.50.154
```

Replace the example IP with your current private LAN address. If installed using Microsoft's user-local installer, use `~/.dotnet/dotnet` instead of `dotnet`. On macOS, the certificate and access-code files are normally in `~/Library/Application Support/KickItLocalServer/`; use the exact paths printed at startup.

The VS Code task **KickIt LAN upload server** uses the SDK installed in `~/.kickit-dotnet/` and detects the Wi-Fi IPv4 address on `en0` each time it starts. Run it from Terminal > Run Task; keep its terminal open and stop it with Ctrl+C. Adjust the SDK path or network interface in `.vscode/tasks.json` if your setup differs. Do not start a second instance while port 8443 is in use.

## Trust and access

Transfer only `%LOCALAPPDATA%\KickItLocalServer\kickit-root.cer` securely from the PC to each iPhone/iPad. Never transfer the `.pfx` or the certificate password. Verify its SHA-256 fingerprint against the server's displayed fingerprint using a trusted channel. Install the profile in iOS Settings, then enable full trust for this certificate under Settings > General > About > Certificate Trust Settings. Use the printed `https://<PC address>:8443/pose.html` address. A certificate warning must be resolved, not bypassed. Remove the trusted certificate from the device when no longer needed.

Windows Firewall or Wi-Fi client isolation may block access. If necessary, allow inbound TCP port 8443 **only on the private network**, and do not forward the port from a router or expose this service to the public internet. If the PC address changes, restart with the new address. The local CA lasts one year; its private key and password remain in the current Windows user's local app data and must be kept private. Delete those files only when retiring the installation; deleting them changes the CA and requires reinstalling trust on every device.

## Record

Start the camera on the local HTTPS page and enter the current PC access code. **Automatically save points to this PC** is checked by default on each fresh page; you may uncheck it to keep points only in browser memory. After capture stops, keep the page open and wait for the saved filename. Alternatively, press **Save points to this PC** manually. If saving fails, the points remain in memory and can still be exported or retried. Automatic saving applies only when the local server is available and requires a valid code; confirm permission before recording another person. The server validates the pose format, limits uploads to 50 MiB, and uses a timestamp and random identifier for each filename. It creates files without overwriting existing ones, including when devices save at the same time. Use the protected management panel to list, preview, download or delete completed recordings, or inspect `poomse/` on the PC directly. Manual downloads also have distinct timestamped names. The regular GitHub Pages page and its local download option remain available. The Taegeuk Il Jang learning pilot is currently hidden and its reference animation is disabled.

## Upload movies from Apple devices

After trusting the certificate, open `https://<computer address>:8443/upload.html` in Safari on the same Wi-Fi. Enter the current access code and choose movies from Photos or Files. Uploads run sequentially, show transfer progress, and confirm each server filename only after it is saved. Keep Safari open and the device awake until completion.

Each file must be non-empty, at most **500 MB (500,000,000 bytes)**, and have a `.mov`, `.mp4` or `.m4v` extension. The server streams raw bytes to disk without conversion or buffering the whole movie in memory; it checks the extension and size, not the actual media format. Files receive unique timestamped names in `movies/`, which is excluded from Git. The protected management panel provides listing, previews, downloads and confirmed deletion. Failed or interrupted writes are removed; confirmed files remain saved, so retry only unfinished movies to avoid duplicates. Ensure sufficient free disk space and upload only recordings you have permission to share.

On macOS, allow the server through the firewall for your trusted LAN if prompted. Wi-Fi client isolation can prevent devices from reaching each other. Do not expose port 8443 to the internet. Never transfer the `.pfx`, certificate password or access-code file to untrusted devices; transfer only the public `.cer` to devices you intend to trust.

## Multi-camera point timing

### Three-front-camera trainer capture and junbi trimming

Place cameras at front-left, center-front and front-right with the entire movement area visible. A wider angular baseline can help visibility, but three front views are still **uncalibrated** and may all lose a joint together. Keep cameras fixed and use the same session; this is not a substitute for physical calibration.

For a new trainer recording:

1. Join all three devices and **Start all cameras**. Wait for the shared capture to be recording.
2. On **one** recording device, select **Mark sequence with two claps** and grant microphone permission. This is separate from the older **Start on two claps** button.
3. Once listening is indicated, clap twice (180–1200 ms apart), then perform the complete opening basic junbi, poomsae, and return to basic junbi. Hold closing junbi for at least one second. Keep capture pages visible.
4. Stop all cameras and wait for saved-file confirmations. Audio is neither recorded nor uploaded. The device detects amplitude transients heuristically, and sends only the two detected times and clock uncertainty. The server relays one immutable marker per session; conflicting triggers cannot overwrite it.
5. Import the three files into `/trainer.html`. Expand **Trim sequence**. Preview the proposed start/end, adjust if needed and explicitly **Confirm coach trim**. The opening preparation and closing return remain included. Export the trimmed points JSON if you want to retain the confirmed result. Original files and absolute session-relative timestamps are unchanged.

`synchronization.sequenceEvents` contains one `{type:"double-clap", firstTimeSeconds, timeSeconds, uncertaintyMs, sourceParticipantId}` marker, relative to capture start. Standalone camera captures use the same shape in top-level `sequenceEvents`. Clock uncertainty is **not** an acoustic classification confidence: noise can trigger the detector. Fusion preserves markers and reports how many source files contained them; disagreement is an explicit error. Without a recorded event, historical point files cannot reconstruct audio claps and only manual boundaries are offered.

The basic-junbi proposal is a conservative, rule-based landmark heuristic: low symmetric hands, near-straight knees, shoulder-width parallel feet, and a stable hold. It cannot verify clenched fists or identify all junbi variants. It seeks opening ready posture after the marker and a later ready return after intervening movement; multiple return candidates, occlusion, or a missing ending need review. No unconfirmed proposal trims a lesson, recording, or export. The suggested start uses visible separation of hands after the second clap, so inspect it carefully for the precise end of clapping. This is not a trained or validated technique recognizer.

Terminology background: [Kukkiwon Technical Terminology](https://www.stevenagetaekwondo.co.uk/downloads/kukkiwon-terminology.pdf) and [Seogi and Junbijase](https://www.mastkd.com/2026/09/seogi-and-junbijase-stances-and-forms-of-preparation-in-taekwondo/) distinguish basic junbi/baro from other preparatory postures. This version supports only the user's selected basic ready posture.

1. Open `https://<computer address>:8443/pose.html` on each participating device on the same trusted Wi-Fi. Loaded movie playback is not eligible for shared capture.
2. Enter the current server code and choose **Join and arm this camera** on every device. Joining starts the camera if needed; grant the browser's camera permission. Joining is explicit consent to the next shared point capture and asks before replacing existing points. Up to eight cameras can join.
3. Wait until the ready-camera count includes every device. Choose **Start all cameras**, or **Start on two claps** on just one joined device and clap twice. Both schedule the same three-second countdown. Simultaneous clap/button triggers share one session rather than restarting it. The synchronized clap path does not asynchronously reload the pose model at the start; standalone two-clap capture still does.
4. **Start all cameras** automatically starts point capture on every ready device after the countdown; do not press the separate Start point capture button. Wait for **Shared point capture is active** and check the frame count is increasing on every device before moving. Keep all pages visible and devices awake. Choose **Stop all cameras** (or **Stop capture** on a joined camera) to stop together one second later. Stop during the countdown cancels it. Capture is capped at 120 seconds.
5. Cameras remain joined after stopping. Automatic point saving is enabled by default: enter the correct code on every device and wait for each saved filename before closing. Save and export remain available while joined; a camera with unsaved points is not ready for a new shared capture until saved or explicitly cleared. If a save request fails temporarily, it is retried up to twice; a lost response may cause duplicate files. If saving still fails, retry manually or export the points; do not refresh or close the page before doing so.

The server uses a monotonic clock anchored to Unix milliseconds at startup and sends timing signals every 250 ms in response to authenticated readiness heartbeats. Clients estimate server minus local `performance.now()` using request/response midpoints and the lowest-round-trip sample from the last five seconds. Three samples and an estimated network uncertainty of at most 100 ms are required. The shared time origin is frozen for each capture so subsequent clock corrections cannot make frame timestamps move backwards. A start delayed by more than 250 ms is rejected, not silently treated as synchronized. This is software timestamp alignment, **not frame-perfect hardware synchronization**, spatial camera calibration, movie recording, or remote control of the native Apple Camera app. Network asymmetry, scheduling, model inference and camera frame timing add error beyond the displayed network estimate.

Version-1 pose exports retain their existing `frames[].timeSeconds` shape. For a shared capture, these times are relative to the scheduled server start, not the first detected pose; missing poses therefore remain visible as timing gaps. The optional `synchronization` object includes `sessionId`, `participantId`, `clockId`, `startTimeUnixMs`, `scheduledStopTimeUnixMs`, estimated `clockOffsetMs` and `uncertaintyMs`, actual software start/stop times, `stopReason`, and bounded clock `signals`. Raw uploaded movies have no such metadata.

Open `https://<computer address>:8443/poomsae.html` to view up to three pose recordings as separate avatars or select **Fused cameras** for one estimated avatar. Enter the server code and choose **Load latest three recordings**, or select the JSON files manually. The latest-three action only loads them if all three have matching shared-session and clock metadata and distinct participants; otherwise it reports an error without replacing the current view. Matching recordings use the shared start and retain missing initial or later frames as gaps. Individual camera views and common play, pause, speed and seek controls remain available. **Export fused points JSON** downloads a derived recording with its source participant IDs, per-frame and per-joint contributor counts, and timing warnings; it does not modify the source recordings.

Shared-session fusion uses an approximate 20 Hz common timeline, estimates relative horizontal orientation from overlapping pose landmarks, and combines visible hip-relative world points weighted by visibility and bone-length stability. When an orientation cannot be estimated, the separate views remain available instead of claiming a fused result. The viewer reports the fraction of the timeline with zero, one, two or three contributing cameras and the current frame's count; a camera can contribute hips while individual joints remain unavailable. Long gaps and periods with no usable camera are not reconstructed. This is an experimental combination of monocular model estimates, not calibrated multiview triangulation, guaranteed anatomical accuracy, or a technique assessment. Camera perspective, occlusion, inference error and approximate clock alignment can distort it. For unrelated recordings without matching shared timing, playback explicitly warns that each starts at its first detected frame.

Initial joining allows 15 seconds for certificate/TLS and Wi-Fi setup; idle heartbeat requests allow eight seconds. During brief connection errors clients keep their membership, retry, and show a warning. A camera that loses timing signals during capture marks `timingConnectionInterrupted` in its exported synchronization metadata; alignment cannot be guaranteed during that interruption. A hidden page marks `pageHidden`; Safari may suspend or stop its camera, so recordings may be incomplete. Keep the page visible and the device awake.

The server retains memberships until explicit leave, manager disconnect, or server restart. Offline cameras remain listed but not ready; remove them in the management panel if they cannot return. A returning device with the same browser identity can rejoin without creating a duplicate membership when no capture is active. The server rejects a shared start unless every joined camera has a ready heartbeat within two seconds. An explicit departure cancels a pending group start or schedules a shared stop. If the server cannot be reached when Stop is pressed, the local camera stops and saves its own points, but the other cameras might continue until they reconnect or reach the capture limit. Membership and session state are memory-only and reset on server restart.

All timing endpoints require `X-KickIt-Code`; POSTs also require the exact local HTTPS origin and are limited to 4 KiB. `sync.http` contains manual examples. Run the API regression test against an otherwise idle running server:

```sh
python3 tests/sync-api.test.py 192.168.50.154 "$HOME/Library/Application Support/KickItLocalServer"
```

Open `tests/camera-sync.test.html`, `tests/motion-tracker.test.html`, and `tests/multiview.test.html` in a browser for deterministic clock, playback and fusion tests. The API test briefly creates and removes test memberships; do not run it during real recordings.

## Manage devices and uploads

Open `https://<computer address>:8443/manage.html` and enter the current server code. The panel refreshes every three seconds and groups joined cameras and completed uploads by browser device ID. Set a short **Device name**, such as Camera 1, on the capture or upload page. The same browser profile on the same server origin keeps its random ID and name in local storage; changing browsers, clearing site storage, or changing the server IP creates a different identity. Storage errors are shown rather than silently losing attribution. Identity is a label, not authentication. Previously saved files cannot be reliably attributed and appear under **Unknown device**.

Older Safari versions without `crypto.randomUUID()` use a UUID v4 generated with `crypto.getRandomValues()` instead; existing saved device IDs are preserved.
Camera timing and management request timeouts use `AbortController` and a cleared timer rather than `AbortSignal.timeout()`, so older Safari keeps the same connection and capture deadlines.

File attribution (device ID/name, original movie filename, upload time and byte size) is persisted in `upload-metadata/` in the private server configuration directory, outside Git. Uploaded content is not modified. Transfers use `.uploading` temporary files and do not appear as completed uploads until saving finishes. If the server is forcibly stopped mid-write, a temporary file may remain on disk but is not listed or downloadable.

The panel supports:

- **Preview / Download**: videos use authenticated same-origin streaming with byte-range support, not whole-file browser blobs. Codec support depends on the browser; download when a movie cannot be played. JSON previews show the first 8,000 characters. Neither the entire repository nor the certificate/access-code files are exposed.
- **Disconnect**: removes the chosen camera membership; the device notices on its next heartbeat. Disconnecting a participant can cancel a shared countdown or stop the active group, so the panel asks for confirmation.
- **Delete**: asks for confirmation, then permanently deletes only the chosen completed file and its attribution metadata. It does not delete the source on the phone or points still in browser memory. There is no recycle-bin or undo.

**Anyone with the shared server code can manage every device's uploads, including deletion.** Use only on a trusted LAN. Successful login issues a Secure, HttpOnly, SameSite=Strict cookie scoped to `/api/manage` for one hour; signing keys rotate on restart. The code is not placed in download URLs or browser local storage. Sign out removes the cookie. Management POST/DELETE actions require the exact server origin. Device/upload pages contain a management link; login and all content requests are protected. `manage.http` documents the endpoints.

On an idle server, verify protected access, attribution, movie preview/ranges, disconnect and deletion:

```sh
python3 tests/management-api.test.py 192.168.50.154 "$HOME/Library/Application Support/KickItLocalServer"
```

The test creates its own camera memberships and files and removes only those test objects. Open `tests/camera-device.test.html` for stable-device-ID tests; the test restores the browser's previous device settings.
