(function (root) {
  "use strict";
  function createDeviceId() {
    if (typeof crypto.randomUUID === "function") return crypto.randomUUID();
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    const hex = Array.from(bytes, byte => byte.toString(16).padStart(2, "0"));
    return [hex.slice(0, 4), hex.slice(4, 6), hex.slice(6, 8), hex.slice(8, 10), hex.slice(10)].map(part => part.join("")).join("-");
  }

  root.KickitDevice = Object.freeze({
    identity(name = "") {
      let deviceId = localStorage.getItem("kickit-device-id");
      if (!deviceId) {
        deviceId = createDeviceId();
        localStorage.setItem("kickit-device-id", deviceId);
      }
      if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(deviceId))
        throw new Error("Invalid saved device ID. Clear this site's device settings and retry.");
      const deviceName = name.trim() || localStorage.getItem("kickit-device-name") || `Camera ${deviceId.slice(0, 6)}`;
      if (deviceName.length > 60 || /[\u0000-\u001f\u007f]/.test(deviceName))
        throw new Error("Device names must be 60 characters or shorter, without control characters.");
      localStorage.setItem("kickit-device-name", deviceName);
      return { deviceId, deviceName };
    }
  });
})(globalThis);
