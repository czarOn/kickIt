"""Check shared clap relay on a running idle LAN server without changing real recordings."""
import http.client
import json
import pathlib
import ssl
import sys
import time
import uuid


address, config_path = sys.argv[1:3]
config = pathlib.Path(config_path)
context = ssl.create_default_context(cadata=ssl.DER_cert_to_PEM_cert((config / "kickit-root.cer").read_bytes()))
origin = f"https://{address}:8443"
code = (config / "access-code.txt").read_text().strip()
joined = []
saved = None


def call(path, body=None, expected=200, method="POST"):
    connection = http.client.HTTPSConnection(address, 8443, context=context, timeout=10)
    connection.request(method, path, json.dumps(body) if body is not None else None, {
        "Origin": origin, "X-KickIt-Code": code, "Content-Type": "application/json"
    })
    response = connection.getresponse()
    result = response.read()
    connection.close()
    assert response.status == expected, (path, response.status, result)
    return json.loads(result) if result else None


try:
    assert not call("/api/manage/", method="GET")["cameras"], "Do not run while real cameras are joined."
    for _ in range(3):
        camera = call("/api/sync/participants", {}, expected=201)["participantId"]
        joined.append(camera)
    for camera in joined:
        call("/api/sync/poll", {"participantId": camera, "ready": True, "uncertaintyMs": 10})
    schedule = call("/api/sync/start", {"participantId": joined[0]})
    request = {"participantId": joined[0], "sessionId": schedule["sessionId"],
               "firstTimeMs": schedule["startTimeMs"] + 200, "secondTimeMs": schedule["startTimeMs"] + 700,
               "uncertaintyMs": 10}
    call("/api/sync/sequence-clap", request, expected=409)
    deadline = time.monotonic() + 3.8
    while time.monotonic() < deadline:
        for camera in joined:
            call("/api/sync/poll", {"participantId": camera, "ready": True, "uncertaintyMs": 10})
        time.sleep(.1)
    call("/api/sync/sequence-clap", {**request, "secondTimeMs": request["firstTimeMs"] + 100}, expected=400)
    call("/api/sync/sequence-clap", {**request, "uncertaintyMs": -1}, expected=400)
    call("/api/sync/sequence-clap", {**request, "sessionId": str(uuid.uuid4())}, expected=409)
    marker = call("/api/sync/sequence-clap", request)["sequenceClap"]
    assert marker["secondTimeMs"] == request["secondTimeMs"]
    assert call("/api/sync/sequence-clap", request)["sequenceClap"] == marker
    for camera in joined:
        snapshot = call(f"/api/sync/participants/{camera}", method="GET")
        assert snapshot["sequenceClap"] == marker, "Camera missed shared marker."
    call("/api/sync/sequence-clap", {**request, "participantId": joined[1]}, expected=409)
    points = [{"x": .5, "y": .5, "z": 0, "visibility": 1}] * 33
    event = {"type": "double-clap", "firstTimeSeconds": .2, "timeSeconds": .7,
             "uncertaintyMs": 10, "sourceParticipantId": joined[0]}
    recording = {"format": "kickit-pose-landmarks", "version": 1,
                 "synchronization": {"sessionId": schedule["sessionId"], "participantId": joined[0],
                                     "clockId": schedule["clockId"], "startTimeUnixMs": schedule["startTimeMs"],
                                     "sequenceEvents": [event]},
                 "frames": [{"timeSeconds": t, "landmarks": points, "worldLandmarks": points} for t in (.7, .8)]}
    saved = call("/api/recordings", recording)["file"]
    stored = call(f"/api/manage/files/{saved}", method="GET")
    assert stored == recording, "Upload dropped or changed sequence metadata."
    invalid = {**recording, "sequenceEvents": [{**event, "timeSeconds": .21}]}
    call("/api/recordings", invalid, expected=400)
    call("/api/sync/stop", {"participantId": joined[0]})
    print("Shared clap API: PASS (3 cameras, frozen timestamps, retries, conflicts, validated persistence)")
finally:
    if saved:
        call(f"/api/manage/files/{saved}", expected=204, method="DELETE")
    for camera in joined:
        call("/api/sync/leave", {"participantId": camera}, expected=204)
