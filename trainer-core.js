(function (root) {
  "use strict";
  const joints = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28];
  const edges = [[11, 12], [11, 13], [13, 15], [12, 14], [14, 16],
    [11, 23], [12, 24], [23, 24], [23, 25], [25, 27], [24, 26], [26, 28]];
  const limbs = [
    { key: "leftArm", edges: [[11, 13], [13, 15]] },
    { key: "rightArm", edges: [[12, 14], [14, 16]] },
    { key: "leftLeg", edges: [[23, 25], [25, 27]] },
    { key: "rightLeg", edges: [[24, 26], [26, 28]] }
  ];
  const swap = i => joints.includes(i) ? (i % 2 ? i + 1 : i - 1) : i;
  const visible = p => p && [p.x, p.y, p.z].every(Number.isFinite) &&
    (p.visibility ?? 0) >= .5;
  const sub = (a, b) => [a.x - b.x, a.y - b.y, a.z - b.z];
  const length = a => Math.hypot(...a);
  const dot = (a, b) => a.reduce((sum, v, i) => sum + v * b[i], 0);
  const unit = a => a.map(v => v / length(a));

  // Facing is removed: this uncalibrated coach compares body-relative pose, not turns.
  function canonical(frame, mirror = false, confidence = .5) {
    const reliable = p => p && [p.x, p.y, p.z].every(Number.isFinite) && (p.visibility ?? 0) >= confidence;
    if (!frame || !joints.every(i => reliable(frame.landmarks?.[i]) && reliable(frame.worldLandmarks?.[i]) &&
      frame.landmarks[i].x >= 0 && frame.landmarks[i].x <= 1 &&
      frame.landmarks[i].y >= 0 && frame.landmarks[i].y <= 1)) return null;
    const p = frame.worldLandmarks;
    const center = { x: (p[23].x + p[24].x) / 2, y: (p[23].y + p[24].y) / 2, z: (p[23].z + p[24].z) / 2 };
    const shoulder = { x: (p[11].x + p[12].x) / 2, y: (p[11].y + p[12].y) / 2, z: (p[11].z + p[12].z) / 2 };
    const torso = length(sub(shoulder, center));
    const axis = [p[12].x - p[11].x, 0, p[12].z - p[11].z];
    if (torso < .05 || length(axis) < .05) return null;
    const x = unit(axis), z = [-x[2], 0, x[0]];
    const result = [];
    for (const i of joints) {
      const delta = sub(p[mirror ? swap(i) : i], center);
      result[i] = { x: dot(delta, x) / torso * (mirror ? -1 : 1),
        y: delta[1] / torso, z: dot(delta, z) / torso, visibility: 1 };
    }
    return result;
  }

  function compare(target, student, tolerance = 30) {
    if (!Number.isFinite(tolerance) || tolerance < 10 || tolerance > 60)
      throw new Error("Pose tolerance must be between 10 and 60 degrees.");
    if (!target || !student) return { visible: false, matched: false, errors: [] };
    const errors = limbs.map(limb => {
      const angles = limb.edges.map(([a, b]) => {
        const t = sub(target[b], target[a]), s = sub(student[b], student[a]);
        if (tolerance === 60) { t[2] *= .2; s[2] *= .2; }
        if (length(t) < .05 || length(s) < .05) return 180;
        return Math.acos(Math.max(-1, Math.min(1, dot(unit(t), unit(s))))) * 180 / Math.PI;
      });
      const endpoint = limb.edges[angles[0] > angles[1] ? 0 : 1][1];
      const delta = sub(target[endpoint], student[endpoint]);
      const axis = Math.abs(delta[1]) >= Math.max(Math.abs(delta[0]), Math.abs(delta[2])) ? 1 :
        Math.abs(delta[0]) >= Math.abs(delta[2]) ? 0 : 2;
      return { key: limb.key, degrees: tolerance === 60 ? Math.hypot(...angles) / Math.sqrt(angles.length) : Math.max(...angles),
        worstDegrees: Math.max(...angles),
        hint: axis === 1 ? (delta[1] < 0 ? "raise" : "lower") : axis === 0 ? "side" : "depth" };
    });
    const average = errors.reduce((sum, error) => sum + error.degrees, 0) / errors.length;
    const matched = tolerance === 60 ? average <= 40 && errors.every(error => error.degrees <= 60 && error.worstDegrees <= 90) :
      errors.every(error => error.degrees <= tolerance);
    return { visible: true, matched, errors, average };
  }

  function sample(recording, time) {
    if (time < recording.frames[0].timeSeconds || time > recording.frames.at(-1).timeSeconds) return null;
    const result = root.KickitMotion.sample(recording.frames, time);
    return result.gap ? null : canonical(result.frame);
  }

  function steps(recording) {
    if (!root.KickitMotion.validate(recording, { requireWorld: true }))
      throw new Error("Expected a valid full-body recording.");
    const first = recording.frames[0].timeSeconds, last = recording.frames.at(-1).timeSeconds;
    const stops = [];
    let previous = null, stillSince = null, run = null, runs = [];
    for (let time = first; time <= last; time += .1) {
      const pose = sample(recording, time);
      if (!pose) {
        if (run !== null && previous && previous.time - run >= .4) runs.push([run, previous.time]);
        previous = null; stillSince = null; run = null; continue;
      }
      if (run === null) run = time;
      const speed = previous ? Math.max(...joints.map(i =>
        length(sub(pose[i], previous.pose[i])) / (time - previous.time))) : Infinity;
      if (speed < .65) {
        if (stillSince === null) stillSince = previous.time;
        if (time - stillSince >= .3 && (!stops.length || time - stops.at(-1) >= 1.2)) stops.push(time);
      } else stillSince = null;
      previous = { pose, time };
    }
    if (run !== null && previous && previous.time - run >= .4) runs.push([run, previous.time]);
    const output = [];
    for (const [start, end] of runs) {
      let cursor = start;
      for (const stop of stops.filter(t => t > start + .4 && t <= end)) {
        // Long moving stretches stay available, but are explicitly marked for review.
        while (stop - cursor > 8) {
          output.push({ start: cursor, end: cursor + 8, automaticStop: false }); cursor += 8;
        }
        output.push({ start: cursor, end: stop, automaticStop: true }); cursor = stop;
      }
      if (end - cursor >= .4) output.push({ start: cursor, end, automaticStop: false });
    }
    if (!output.length) throw new Error("No continuous, fully visible body interval found.");
    return output;
  }

  function validateStep(recording, start, end) {
    if (![start, end].every(Number.isFinite) || end - start < .3 - 1e-6 ||
      start < recording.frames[0].timeSeconds || end > recording.frames.at(-1).timeSeconds)
      throw new Error("Step boundaries must be within the recording and at least 0.3 seconds apart.");
    for (let t = start; t < end; t += .1) {
      if (!sample(recording, t)) throw new Error("The selected step contains missing or unreliable points.");
    }
    if (!sample(recording, end)) throw new Error("The target pose is not fully visible.");
  }

  function prepare(recording) {
    if (!root.KickitMotion.validate(recording, { requireWorld: true }) || !recording.fusion)
      throw new Error("Expected a valid shared-camera fusion.");
    const roundPoints = points => points.map(p => Object.fromEntries(
      ["x", "y", "z", "visibility"].map(key => [key, Math.round(p[key] * 10000) / 10000])));
    return { ...recording, frames: recording.frames.filter((_, i) => i % 3 === 0).map(frame => ({
      ...frame, landmarks: roundPoints(frame.landmarks), worldLandmarks: roundPoints(frame.worldLandmarks)
    })) };
  }

  function isBasicJunbi(frame) {
    const p = canonical(frame);
    if (!p) return false;
    const kneeAngle = (hip, knee, ankle) => {
      const a = sub(p[hip], p[knee]), b = sub(p[ankle], p[knee]);
      return Math.acos(Math.max(-1, Math.min(1, dot(unit(a), unit(b))))) * 180 / Math.PI;
    };
    const width = p[12].x - p[11].x, feet = p[28].x - p[27].x;
    const foot = frame.worldLandmarks;
    if (![29, 30, 31, 32].every(i => visible(foot[i]) && visible(frame.landmarks[i]))) return false;
    const leftFoot = sub(foot[31], foot[29]), rightFoot = sub(foot[32], foot[30]);
    if (length(leftFoot) < .03 || length(rightFoot) < .03 ||
        dot(unit(leftFoot), unit(rightFoot)) < .75) return false;
    return feet >= width * .55 && feet <= width * 1.5 && Math.abs(p[27].y - p[28].y) < .2 &&
      Math.abs(p[27].z - p[28].z) < .35 && kneeAngle(23, 25, 27) >= 155 && kneeAngle(24, 26, 28) >= 155 &&
      Math.abs(p[11].y - p[12].y) < .2 && p[15].x < -.08 && p[16].x > .08 &&
      [15, 16].every(i => Math.abs(p[i].x) < .8 && p[i].y >= -.15 && p[i].y <= .65 && Math.abs(p[i].z) < .9) &&
      Math.abs(p[15].y - p[16].y) < .25 && Math.abs(p[15].z - p[16].z) < .3 &&
      p[13].y > p[11].y + .2 && p[14].y > p[12].y + .2;
  }

  function analyzeSequence(recording) {
    if (!root.KickitMotion.validate(recording, { requireWorld: true })) throw new Error("Invalid sequence recording.");
    const marker = root.KickitMotion.sequenceEvents(recording)[0];
    const proposal = { start: null, end: null, opening: null, closing: null, candidates: [], warnings: [] };
    if (!marker) { proposal.warnings.push("noClap"); return proposal; }
    if (Array.isArray(recording.fusion?.participantIds) &&
        recording.fusion.sequenceMarkerCameraCount < recording.fusion.participantIds.length)
      proposal.warnings.push("partialMarker");
    const frames = recording.frames, last = frames.at(-1).timeSeconds;
    if (marker.timeSeconds >= last) { proposal.warnings.push("clapOutside"); return proposal; }
    const runs = [];
    let run = null, previous = null;
    for (const frame of frames.filter(f => f.timeSeconds >= marker.timeSeconds)) {
      const p = canonical(frame);
      const elapsed = previous ? frame.timeSeconds - previous.time : Infinity;
      const speed = previous && p ? Math.max(...joints.map(i => length(sub(p[i], previous.pose[i])) / elapsed)) : Infinity;
      if (isBasicJunbi(frame) && elapsed <= .25 && speed < .65) {
        if (!run) run = { start: frame.timeSeconds, end: frame.timeSeconds };
        run.end = frame.timeSeconds;
      } else {
        if (run && run.end - run.start >= .8 - 1e-6) runs.push(run);
        run = null;
      }
      previous = p ? { pose: p, time: frame.timeSeconds } : null;
    }
    if (run && run.end - run.start >= .8 - 1e-6) runs.push(run);
    const opening = runs.find(r => r.start <= marker.timeSeconds + 15);
    if (!opening) { proposal.warnings.push("noOpening"); return proposal; }
    proposal.opening = opening;
    // Hands separating after the second clap is only a boundary proposal, not a learned clap classifier.
    const released = frames.find(f => f.timeSeconds >= marker.timeSeconds + .12 && f.timeSeconds <= opening.start &&
      canonical(f) && length(sub(canonical(f)[15], canonical(f)[16])) >= .3);
    if (released) proposal.start = released.timeSeconds;
    else proposal.warnings.push("noRelease");
    const closing = runs.filter(r => r.start - opening.end >= 3 &&
      frames.some(f => f.timeSeconds > opening.end && f.timeSeconds < r.start && canonical(f) && !isBasicJunbi(f)));
    proposal.candidates = closing;
    if (!closing.length) { proposal.warnings.push("noClosing"); return proposal; }
    const selected = closing.at(-1);
    proposal.closing = selected;
    // Retain the return movement and one second of settled closing junbi.
    proposal.end = Math.min(selected.end, selected.start + 1);
    if (closing.length > 1) proposal.warnings.push("multipleClosing");
    if (frames.some((f, i) => f.timeSeconds >= opening.start && f.timeSeconds <= proposal.end &&
      (!canonical(f) || i > 0 && f.timeSeconds - frames[i - 1].timeSeconds > .25)))
      proposal.warnings.push("missingPoints");
    proposal.warnings.push("reviewRequired");
    return proposal;
  }

  function trimSequence(recording, start, end) {
    if (![start, end].every(Number.isFinite) || start < recording.frames[0].timeSeconds ||
        end > recording.frames.at(-1).timeSeconds || end - start < 1)
      throw new Error("Sequence cuts must stay within the recording and retain at least one second.");
    const frames = recording.frames.filter(frame => frame.timeSeconds >= start && frame.timeSeconds <= end);
    if (frames.length < 2) throw new Error("Not enough recorded points in the selected interval.");
    return { ...recording, frames, sequenceTrim: { startTimeSeconds: start, endTimeSeconds: end,
      confirmed: true, method: "manual-confirmation", originalFrameCount: recording.frames.length } };
  }

  class Lesson {
    constructor(recording, segments = steps(recording)) {
      this.recording = recording;
      this.segments = segments;
      this.index = 0;
      this.state = "ready";
      this.position = segments[0].start;
      this.holdSince = null;
      this.lastObservation = null;
      this.lastTick = null;
      this.speed = 1;
      this.holdMs = 0; this.lastMatch = null; this.previousMatched = false;
    }
    demonstrate(speed = 1) {
      if (![.5, 1].includes(speed)) throw new Error("Unsupported demonstration speed.");
      this.speed = speed; this.position = this.segments[this.index].start;
      this.state = "show"; this.holdSince = null; this.lastObservation = null; this.lastTick = null;
      this.holdMs = 0; this.lastMatch = null; this.previousMatched = false;
    }
    pause() {
      this.state = "paused"; this.holdSince = null; this.lastObservation = null; this.lastTick = null;
      this.holdMs = 0; this.lastMatch = null; this.previousMatched = false;
    }
    next() {
      if (this.index + 1 === this.segments.length) { this.state = "done"; this.holdSince = null; this.holdMs = 0; return; }
      this.index++; this.demonstrate();
    }
    tick(now) {
      if (!Number.isFinite(now)) throw new Error("Invalid lesson clock.");
      if (this.state !== "show") return;
      if (this.lastTick !== null) this.position += Math.max(0, Math.min(.2, (now - this.lastTick) / 1000)) * this.speed;
      this.lastTick = now;
      if (this.position >= this.segments[this.index].end) {
        this.position = this.segments[this.index].end; this.state = "wait";
      }
    }
    observe(frame, now, tolerance = 30) {
      const target = sample(this.recording, this.segments[this.index].end);
      const result = compare(target, canonical(frame, true, tolerance === 60 ? .35 : .5), tolerance);
      if (this.state !== "wait") return result;
      const delta = this.lastObservation === null ? 0 : now - this.lastObservation;
      const expired = this.lastMatch === null || now - this.lastMatch > 300 || delta < 0;
      if (expired) { this.holdMs = 0; this.holdSince = null; }
      if (result.matched) {
        if (!expired && this.previousMatched && delta <= 300) this.holdMs = (this.holdMs || 0) + Math.min(delta, 200);
        if (this.holdSince === null) this.holdSince = now;
        this.lastMatch = now;
      }
      this.previousMatched = result.matched;
      this.lastObservation = now;
      if (this.holdMs >= 900) this.next();
      return result;
    }
  }
  root.KickitTrainer = Object.freeze({ joints, edges, limbs, canonical, compare, sample, steps, validateStep, prepare,
    isBasicJunbi, analyzeSequence, trimSequence, Lesson });
})(globalThis);
