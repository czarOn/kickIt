"""Verify management on an idle trusted LAN server; only remove files created by this test."""
import http.client
import json
import pathlib
import ssl
import sys
import urllib.parse
import uuid

address, config = sys.argv[1], pathlib.Path(sys.argv[2])
context = ssl.create_default_context(cadata=ssl.DER_cert_to_PEM_cert((config / "kickit-root.cer").read_bytes()))
code = (config / "access-code.txt").read_text().strip()
origin = f"https://{address}:8443"
created = []
participants = []


def call(method, path, body=None, expected=200, headers=None, authenticated=True):
    connection = http.client.HTTPSConnection(address, 8443, context=context, timeout=15)
    request_headers = {"Origin": origin}
    if authenticated:
        request_headers["X-KickIt-Code"] = code
    request_headers.update(headers or {})
    if isinstance(body, dict):
        body = json.dumps(body)
        request_headers["Content-Type"] = "application/json"
    connection.request(method, path, body, request_headers)
    response = connection.getresponse()
    data, response_headers = response.read(), dict(response.getheaders())
    connection.close()
    assert response.status == expected, (method, path, response.status, data)
    return data, response_headers


try:
    call("GET", "/manage.html")
    call("GET", "/api/manage/", expected=401, authenticated=False)
    call("POST", "/api/manage/login", expected=401, headers={"X-KickIt-Code": "wrong"})
    _, headers = call("POST", "/api/manage/login", expected=204)
    cookie = headers["Set-Cookie"].split(";")[0]
    assert "httponly" in headers["Set-Cookie"].lower() and "secure" in headers["Set-Cookie"].lower()
    call("GET", "/api/manage/", authenticated=False, headers={"Cookie": cookie})
    call("GET", "/api/manage/", authenticated=False, headers={"Cookie": cookie + "x"}, expected=401)
    call("POST", "/api/manage/login", expected=403, headers={"Origin": "https://invalid.example"})
    devices = [(str(uuid.uuid4()), "Test camera front"), (str(uuid.uuid4()), "Test camera side")]
    for device_id, name in devices:
        data, _ = call("POST", "/api/sync/participants", {"deviceId": device_id, "deviceName": name}, expected=201)
        participants.append(json.loads(data)["participantId"])
    panel = json.loads(call("GET", "/api/manage/")[0])
    assert {device_id for device_id, _ in devices} <= {camera["deviceId"] for camera in panel["cameras"]}
    payload = b"\x00\x00\x00\x14ftypqt  \x00\x00\x00\x00qt  "
    for device_id, name in devices:
        data, _ = call("POST", "/api/movies", payload, headers={
            "Content-Type": "application/octet-stream", "X-KickIt-Extension": ".mov",
            "X-KickIt-Device": device_id, "X-KickIt-Device-Name": urllib.parse.quote(name),
            "X-KickIt-Filename": urllib.parse.quote("test clip.mov")
        })
        created.append(json.loads(data)["file"])
    panel = json.loads(call("GET", "/api/manage/")[0])
    for name, (device_id, label) in zip(created, devices):
        file = next(item for item in panel["uploads"] if item["file"] == name)
        assert file["deviceId"] == device_id and file["deviceName"] == label
        assert file["originalName"] == "test clip.mov" and file["bytes"] == len(payload)
        assert (config / "upload-metadata" / (name + ".json")).exists()
    name = created[0]
    call("GET", f"/api/manage/files/{name}", expected=401, authenticated=False)
    preview, _ = call("GET", f"/api/manage/files/{name}", authenticated=False, headers={"Cookie": cookie})
    assert preview == payload
    part, _ = call("GET", f"/api/manage/files/{name}", expected=206, authenticated=False,
                   headers={"Cookie": cookie, "Range": "bytes=0-3"})
    assert part == payload[:4]
    download, headers = call("GET", f"/api/manage/files/{name}?download=true", authenticated=False, headers={"Cookie": cookie})
    assert download == payload and "attachment" in headers["Content-Disposition"]
    call("DELETE", f"/api/manage/files/{name}", expected=403, authenticated=False,
         headers={"Cookie": cookie, "Origin": "https://invalid.example"})
    call("DELETE", "/api/manage/files/access-code.txt", expected=404)
    call("GET", "/api/manage/files/kickit-root.pfx", expected=404)
    call("POST", "/api/movies", payload, expected=400,
         headers={"Content-Type": "application/octet-stream", "X-KickIt-Extension": ".mov", "X-KickIt-Device": "invalid"})
    call("POST", "/api/movies", expected=413, headers={
        "Content-Type": "application/octet-stream", "X-KickIt-Extension": ".mov", "Content-Length": "500000001"
    })
    call("POST", "/api/manage/disconnect/" + participants[0], expected=204)
    call("POST", "/api/sync/poll", {"participantId": participants[0], "ready": True, "uncertaintyMs": 20}, expected=404)
    for name in created[:]:
        call("DELETE", f"/api/manage/files/{name}", expected=204)
        call("GET", f"/api/manage/files/{name}", expected=404)
        assert not (config / "upload-metadata" / (name + ".json")).exists()
        created.remove(name)
    _, logout_headers = call("POST", "/api/manage/logout", expected=204, authenticated=False, headers={"Cookie": cookie})
    assert "max-age=0" in logout_headers["Set-Cookie"].lower() or "expires=" in logout_headers["Set-Cookie"].lower()
    print("PASS: protected panel/session, device attribution, durable metadata, preview/download/ranges, "
          "origin protection, bounded filenames, disconnect and deletion cleanup.")
finally:
    for name in created:
        call("DELETE", f"/api/manage/files/{name}", expected=204)
    for participant in participants:
        call("POST", "/api/sync/leave", {"participantId": participant}, expected=204)
