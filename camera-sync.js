(function (root) {
  "use strict";

  async function withTimeout(operation, timeoutMs) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      return await operation(controller.signal);
    } finally {
      clearTimeout(timer);
    }
  }

  class ClockEstimate {
    constructor() {
      this.samples = [];
    }
    add(sent, received, server) {
      if (![sent, received, server].every(Number.isFinite) || received < sent) throw new Error("Invalid server clock signal.");
      const sample = { localTimeMs: (sent + received) / 2, serverTimeMs: server,
        roundTripMs: received - sent, offsetMs: server - (sent + received) / 2 };
      this.samples.push(sample);
      this.samples = this.samples.filter((entry) => received - entry.localTimeMs <= 5000).slice(-24);
      return sample;
    }
    get best() {
      return this.samples.reduce((best, sample) => !best || sample.roundTripMs < best.roundTripMs ? sample : best, null);
    }
    ready(now) {
      return this.samples.length >= 3 && this.best.roundTripMs <= 200 &&
        now - this.best.localTimeMs <= 5000 && now - this.samples[this.samples.length - 1].localTimeMs <= 2000;
    }
    get uncertaintyMs() { return this.best ? this.best.roundTripMs / 2 : Infinity; }
  }

  class CameraSync {
    constructor({ canCapture, onStart, onStop, onChange, now = () => performance.now(),
      request = (url, options) => fetch(url, options) }) {
      Object.assign(this, { canCapture, onStart, onStop, onChange, now, request });
      this.clock = new ClockEstimate();
      this.joined = false;
      this.joining = false;
      this.polling = false;
      this.generation = 0;
      this.schedule = null;
      this.metadata = null;
      this.phase = "idle";
      this.cameras = [];
      this.error = "";
      this.completedSession = null;
    }
    get busy() { return this.joined || this.joining; }
    get ready() { return this.joined && this.clock.ready(this.now()) && this.canCapture(); }
    get allReady() { return this.ready && this.cameras.length > 0 && this.cameras.every((camera) => camera.ready); }

    async api(action, body) {
      const sent = this.now();
      const timeoutMs = action === "participants" ? 15000 : this.schedule ? 2000 : 8000;
      try {
        return await withTimeout(async (signal) => {
          const response = await this.request(`/api/sync/${action}`, {
            method: "POST", headers: { "Content-Type": "application/json", "X-KickIt-Code": this.code },
            body: JSON.stringify(body), signal, cache: "no-store"
          });
          if (!response.ok) {
            const detail = await response.text();
            const error = new Error(`HTTP ${response.status}: ${detail}`);
            error.status = response.status;
            throw error;
          }
          if (response.status === 204) return null;
          const data = await response.json();
          const received = this.now();
          if (!Number.isFinite(data.serverTimeMs) || typeof data.clockId !== "string" ||
              typeof data.participantId !== "string" || !Array.isArray(data.cameras) || !Array.isArray(data.participants) ||
              !Number.isInteger(data.revision)) throw new Error("Invalid synchronization response.");
          if (this.clockId && data.clockId !== this.clockId) throw new Error("The server restarted. Join the timing group again.");
          return { data, sent, received };
        }, timeoutMs);
      } catch (error) {
        if (error.name === "TimeoutError" || error.name === "AbortError")
          throw new Error(`Server connection timed out after ${timeoutMs / 1000} seconds. Check Wi-Fi and certificate trust; keep Safari open. Check the shared capture status before retrying.`);
        throw error;
      }
    }

    accept(result) {
      const { data, sent, received } = result;
      this.clockId = data.clockId;
      const signal = this.clock.add(sent, received, data.serverTimeMs);
      this.lastSignal = received;
      if (this.error.startsWith("Connection interrupted;") || this.error.startsWith("Timing connection interrupted;")) this.error = "";
      this.cameras = data.cameras;
      if (this.metadata && this.phase === "recording" && this.metadata.signals.length < 600) {
        this.metadata.signals.push(signal);
      }
      if (data.sequenceClap && this.metadata && data.sessionId === this.metadata.sessionId) {
        const marker = data.sequenceClap;
        const first = (marker.firstTimeMs - this.metadata.startTimeUnixMs) / 1000;
        const second = (marker.secondTimeMs - this.metadata.startTimeUnixMs) / 1000;
        if (![first, second, marker.uncertaintyMs].every(Number.isFinite) || first < 0 ||
            second > 120 || second - first < .18 - 1e-6 || second - first > 1.2 + 1e-6 ||
            marker.uncertaintyMs < 0 || marker.uncertaintyMs > 100 ||
            typeof marker.sourceParticipantId !== "string") throw new Error("Invalid shared sequence marker.");
        this.metadata.sequenceEvents = [{ type: "double-clap", firstTimeSeconds: first,
          timeSeconds: second, uncertaintyMs: marker.uncertaintyMs, sourceParticipantId: marker.sourceParticipantId }];
      }
      if (!this.schedule && data.sessionId && Number.isFinite(data.stopTimeMs) && data.stopTimeMs <= data.serverTimeMs)
        this.completedSession = data.sessionId;
      if (data.sessionId && data.sessionId !== this.completedSession && data.participants.includes(this.participantId) &&
          (!this.schedule || data.revision >= this.schedule.revision)) {
        if (!Number.isFinite(data.startTimeMs) || !Number.isFinite(data.stopTimeMs)) throw new Error("Invalid shared capture deadline.");
        if (this.schedule && this.schedule.sessionId !== data.sessionId) throw new Error("Shared session changed during capture.");
        if (!this.schedule) {
          if (!this.ready) throw new Error("The shared start arrived before this camera was ready.");
          this.schedule = { sessionId: data.sessionId, startTimeMs: data.startTimeMs,
            localStartMs: data.startTimeMs - this.clock.best.offsetMs, offsetMs: this.clock.best.offsetMs,
            uncertaintyMs: this.clock.uncertaintyMs };
          this.phase = "scheduled";
        }
        Object.assign(this.schedule, { stopTimeMs: data.stopTimeMs, revision: data.revision });
      }
      this.tick();
      this.onChange();
    }

    async join(code, device = {}) {
      if (this.busy) return;
      if (!/^\d{6}$/.test(code) && !(this.allowCodeFreeCapture === true && code === "")) throw new Error("Enter the six-digit server access code.");
      if (!this.canCapture()) throw new Error("Start a live camera and keep the page visible before joining.");
      this.code = code;
      this.clock = new ClockEstimate();
      this.clockId = null;
      this.schedule = this.metadata = null;
      this.completedSession = null;
      this.error = "";
      this.joining = true;
      const generation = ++this.generation;
      this.onChange();
      try {
        const result = await this.api("participants", device);
        if (generation !== this.generation) {
          await this.api("leave", { participantId: result.data.participantId });
          return;
        }
        this.participantId = result.data.participantId;
        this.joined = true;
        this.phase = "waiting";
        this.accept(result);
        if (this.joined) {
          this.pollTimer = setInterval(() => void this.poll(), 250);
          this.tickTimer = setInterval(() => this.tick(), 40);
        }
      } catch (error) {
        if (generation === this.generation) this.fail(error);
        else console.error("Cancelled camera join failed.", error);
      } finally {
        if (generation === this.generation) {
          this.joining = false;
          this.onChange();
        }
      }
    }

    async poll() {
      if (!this.joined || this.polling) return;
      this.polling = true;
      const generation = this.generation;
      try {
        const result = await this.api("poll", { participantId: this.participantId, ready: this.ready,
          uncertaintyMs: Math.min(100, this.clock.uncertaintyMs) });
        if (generation === this.generation && this.joined) this.accept(result);
      } catch (error) {
        if (generation === this.generation && this.joined) {
          if (error.status === 401 || error.status === 404 || error.message.includes("server restarted")) {
            this.fail(error);
            return;
          }
          console.error("Camera timing poll failed; retrying.", error);
          this.error = `Connection interrupted; retrying. Keep this page open. ${error.message}`;
          if (this.metadata && this.phase === "recording") this.metadata.timingConnectionInterrupted = true;
          this.onChange();
        }
      } finally { this.polling = false; }
    }

    async command(action) {
      if (!this.joined) throw new Error("Join the timing group first.");
      const generation = this.generation;
      try {
        const result = await this.api(action, { participantId: this.participantId });
        if (generation === this.generation && this.joined) this.accept(result);
      } catch (error) {
        console.error("Shared capture command failed.", error);
        this.error = error.message;
        this.onChange();
        throw error;
      }
    }

    async markSequenceClap(first, second) {
      if (this.phase !== "recording" || !this.schedule || !this.clock.ready(this.now()))
        throw new Error("Record first and wait for a fresh shared clock before marking the sequence.");
      const schedule = this.schedule, generation = this.generation;
      try {
        const result = await this.api("sequence-clap", { participantId: this.participantId, sessionId: schedule.sessionId,
          firstTimeMs: first + schedule.offsetMs, secondTimeMs: second + schedule.offsetMs,
          uncertaintyMs: schedule.uncertaintyMs });
        if (generation !== this.generation || this.metadata?.sessionId !== schedule.sessionId)
          throw new Error("Capture changed before the sequence marker was confirmed.");
        this.accept(result);
        return this.metadata.sequenceEvents[0];
      } catch (error) {
        console.error("Could not share the double-clap marker.", error);
        this.error = error.message; this.onChange(); throw error;
      }
    }

    tick() {
      if (!this.joined) return;
      const now = this.now();
      if (now - this.lastSignal > (this.schedule ? 2000 : 10000)) {
        this.error = "Timing connection interrupted; retrying. Keep this page open and save your points.";
        if (this.metadata && this.phase === "recording") this.metadata.timingConnectionInterrupted = true;
      }
      if (!this.schedule) return;
      if (this.metadata) this.metadata.scheduledStopTimeUnixMs = this.schedule.stopTimeMs;
      const serverNow = now + this.schedule.offsetMs;
      if (serverNow >= this.schedule.stopTimeMs) {
        this.finishCapture(this.phase === "recording" ? "shared-stop" : "cancelled");
        return;
      }
      if (this.phase === "scheduled" && now >= this.schedule.localStartMs) {
        if (now - this.schedule.localStartMs > 250) {
          this.fail(new Error("Missed the shared start by more than 250 ms. Join again for a new capture."));
          return;
        }
        this.phase = "recording";
        this.metadata = { sessionId: this.schedule.sessionId, participantId: this.participantId, clockId: this.clockId,
          startTimeUnixMs: this.schedule.startTimeMs, scheduledStopTimeUnixMs: this.schedule.stopTimeMs,
          clockOffsetMs: this.schedule.offsetMs, uncertaintyMs: this.schedule.uncertaintyMs,
          actualStartTimeUnixMs: serverNow, signals: this.clock.samples.slice() };
        try { this.onStart(this.schedule.localStartMs / 1000, this.metadata); }
        catch (error) { this.fail(error); return; }
      }
      this.onChange();
    }

    finishCapture(reason) {
      if (!this.schedule) return;
      const wasRecording = this.phase === "recording";
      const schedule = this.schedule;
      this.completedSession = schedule.sessionId;
      if (this.metadata && wasRecording) {
        this.metadata.stopReason = reason;
        this.metadata.actualStopTimeUnixMs = this.now() + schedule.offsetMs;
      }
      this.phase = "waiting";
      this.schedule = null;
      if (wasRecording) this.onStop(reason);
      this.onChange();
    }

    leave(reason = "left") {
      const id = this.participantId;
      const wasJoined = this.joined;
      this.generation++;
      this.joined = this.joining = false;
      clearInterval(this.pollTimer);
      clearInterval(this.tickTimer);
      if (this.metadata && this.phase === "recording") {
        this.metadata.stopReason = reason;
        this.metadata.actualStopTimeUnixMs = this.now() + this.schedule.offsetMs;
        this.onStop(reason);
      }
      this.phase = "idle";
      this.schedule = null;
      this.cameras = [];
      if (wasJoined) this.api("leave", { participantId: id }).catch((error) => {
        console.error("Could not leave the camera timing group.", error);
        this.error = error.message;
        this.onChange();
      });
      this.onChange();
    }

    fail(error) {
      console.error("Camera timing synchronization failed.", error);
      this.error = error.message;
      this.leave("timing-lost");
    }
  }

  root.KickitSync = Object.freeze({ ClockEstimate, CameraSync, withTimeout });
})(globalThis);
