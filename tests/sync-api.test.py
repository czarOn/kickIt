"""Exercise the running LAN server with its trusted local certificate."""
import concurrent.futures
import http.client
import json
import pathlib
import ssl
import sys
import time
import uuid


address = sys.argv[1]
config = pathlib.Path(sys.argv[2])
context = ssl.create_default_context(
    cadata=ssl.DER_cert_to_PEM_cert((config / "kickit-root.cer").read_bytes())
)
code = (config / "access-code.txt").read_text().strip()
origin = f"https://{address}:8443"
joined = []


def call(action, data=None, expected=200, extra=None, method="POST"):
    connection = http.client.HTTPSConnection(address, 8443, context=context, timeout=10)
    headers = {"Origin": origin, "X-KickIt-Code": code, "Content-Type": "application/json"}
    headers.update(extra or {})
    connection.request(method, "/api/sync/" + action, json.dumps(data or {}) if method == "POST" else None, headers)
    response = connection.getresponse()
    body = response.read()
    location = response.getheader("Location")
    connection.close()
    assert response.status == expected, (action, response.status, body)
    return (json.loads(body) if body else None), location


def join():
    response, location = call("participants", expected=201)
    participant = response["participantId"]
    joined.append(participant)
    assert location == f"/api/sync/participants/{participant}"
    assert call(f"participants/{participant}", method="GET")[0]["participantId"] == participant
    return participant


def poll(participant, ready=True):
    return call("poll", {"participantId": participant, "ready": ready, "uncertaintyMs": 20})[0]


def leave(participant):
    call("leave", {"participantId": participant}, expected=204)
    joined.remove(participant)


try:
    call("participants", expected=401, extra={"X-KickIt-Code": "wrong"})
    call("participants", expected=403, extra={"Origin": "https://invalid.example"})
    call("poll", {"participantId": str(uuid.uuid4()), "ready": True, "uncertaintyMs": 20}, expected=404)
    first, second = join(), join()
    call(f"participants/{first}", expected=401, extra={"X-KickIt-Code": "wrong"}, method="GET")
    call("poll", {"padding": "x" * 5000}, expected=413)
    call("start", {"participantId": first}, expected=409)
    poll(first)
    call("start", {"participantId": first}, expected=409)
    poll(second)
    call("poll", {"participantId": first, "ready": True, "uncertaintyMs": -1}, expected=400)
    call("poll", {"participantId": first, "ready": True, "uncertaintyMs": 101}, expected=400)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        starts = list(pool.map(lambda participant: call("start", {"participantId": participant})[0], [first, second]))
    assert starts[0]["sessionId"] == starts[1]["sessionId"]
    assert starts[0]["startTimeMs"] == starts[1]["startTimeMs"]
    assert set(starts[0]["participants"]) == {first, second}
    assert abs(starts[0]["startTimeMs"] - starts[0]["serverTimeMs"] - 3000) < 100
    assert starts[0]["stopTimeMs"] - starts[0]["startTimeMs"] == 120000
    points = [{"x": 0.5, "y": 0.5, "z": 0, "visibility": 1}] * 33
    timing = {"sessionId": starts[0]["sessionId"], "participantId": first,
              "clockId": starts[0]["clockId"], "startTimeUnixMs": starts[0]["startTimeMs"]}
    recording = {"format": "kickit-pose-landmarks", "version": 1, "synchronization": timing,
                 "frames": [{"timeSeconds": t, "landmarks": points, "worldLandmarks": points} for t in (0.05, 0.1)]}
    connection = http.client.HTTPSConnection(address, 8443, context=context, timeout=10)
    connection.request("POST", "/api/recordings", json.dumps(recording),
                       {"Origin": origin, "X-KickIt-Code": code, "Content-Type": "application/json"})
    response = connection.getresponse()
    saved = json.loads(response.read())
    connection.close()
    assert response.status == 200, saved
    assert pathlib.Path(saved["file"]).name == saved["file"] and saved["file"].startswith("pose-landmarks-")
    path = pathlib.Path(__file__).resolve().parents[1] / "poomse" / saved["file"]
    try:
        assert json.loads(path.read_text()) == recording, "server did not preserve timing metadata"
    finally:
        path.unlink()
        (config / "upload-metadata" / (saved["file"] + ".json")).unlink(missing_ok=True)
    call("participants", expected=409)
    cancellation = call("stop", {"participantId": first})[0]
    assert cancellation["stopTimeMs"] < cancellation["startTimeMs"]
    assert poll(second)["revision"] == cancellation["revision"]
    call("stop", {"participantId": first}, expected=409)
    leave(first)
    leave(second)

    first, second = join(), join()
    poll(first)
    poll(second)
    start = call("start", {"participantId": first})[0]
    deadline = time.monotonic() + 3.2
    signals = []
    while time.monotonic() < deadline:
        signals.extend([poll(first), poll(second)])
        time.sleep(0.2)
    assert all(a["serverTimeMs"] <= b["serverTimeMs"] for a, b in zip(signals, signals[1:]))
    clap_request = {"participantId": first, "sessionId": start["sessionId"],
                    "firstTimeMs": start["startTimeMs"], "secondTimeMs": start["startTimeMs"] + 200,
                    "uncertaintyMs": 20}
    call("sequence-clap", {**clap_request, "secondTimeMs": clap_request["firstTimeMs"] + 100}, expected=400)
    call("sequence-clap", {**clap_request, "sessionId": str(uuid.uuid4())}, expected=409)
    marker = call("sequence-clap", clap_request)[0]["sequenceClap"]
    assert marker["sourceParticipantId"] == first
    assert marker["secondTimeMs"] == clap_request["secondTimeMs"], "Server used receipt instead of capture time"
    assert call("sequence-clap", clap_request)[0]["sequenceClap"] == marker, "Retry was not idempotent"
    assert poll(second)["sequenceClap"] == marker, "Marker was not relayed to every camera"
    call("sequence-clap", {**clap_request, "participantId": second}, expected=409)
    stop = call("stop", {"participantId": second})[0]
    assert abs(stop["stopTimeMs"] - stop["serverTimeMs"] - 1000) < 100
    assert poll(first)["stopTimeMs"] == stop["stopTimeMs"]
    leave(first)
    leave(second)
    time.sleep(1.1)

    first, second = join(), join()
    poll(first)
    poll(second)
    call("start", {"participantId": first})
    leave(second)
    cancelled = poll(first)
    assert cancelled["stopTimeMs"] < cancelled["startTimeMs"], "departing camera did not cancel countdown"
    leave(first)

    first = join()
    poll(first)
    time.sleep(2.1)
    call("start", {"participantId": first}, expected=409)
    time.sleep(28.1)
    poll(first)
    leave(first)

    for _ in range(8):
        join()
    call("participants", expected=409)
    for participant in joined[:]:
        leave(participant)
    print("PASS: authentication/origin, readiness, shared clock/deadlines, concurrent clap triggers, "
          "cancellation, shared stop, departure, stale readiness, expiry, capacity and cleanup.")
finally:
    for participant in joined[:]:
        call("leave", {"participantId": participant}, expected=204)
