(function (root) {
  "use strict";
  const object = value => value !== null && typeof value === "object" && !Array.isArray(value);
  const vector = (v, n) => Array.isArray(v) && v.length === n && v.every(Number.isFinite);
  const quaternion = v => vector(v, 4) && Math.abs(Math.hypot(...v) - 1) <= .001;
  function validate(data) {
    if (!data || data.format !== "kickit-bone-animation" || data.version !== 1 ||
        data.axes !== "gltf-right-handed-y-up" || data.quaternionOrder !== "xyzw" ||
        !Array.isArray(data.rigNodes) || !data.rigNodes.length ||
        data.rigNodes.some(name => typeof name !== "string" || !name) ||
        new Set(data.rigNodes).size !== data.rigNodes.length ||
        !Array.isArray(data.frames) || !data.frames.length || !Array.isArray(data.clips) || !data.clips.length ||
        !object(data.restTransforms)) {
      throw new Error("Invalid bone-animation format.");
    }
    if (!Number.isFinite(data.glbTimeOffsetSeconds)) throw new Error("Missing GLB time mapping.");
    const names = new Set(data.rigNodes);
    if (Object.keys(data.restTransforms).length !== names.size) throw new Error("Incomplete rig rest transforms.");
    for (const name of names) {
      const rest = data.restTransforms[name];
      if (!object(rest) || !vector(rest.position, 3) || !quaternion(rest.rotation) ||
          rest.parent !== null && !names.has(rest.parent)) throw new Error("Invalid rig rest transform.");
      const visited = new Set([name]);
      let parent = rest.parent;
      while (parent !== null) {
        if (visited.has(parent)) throw new Error("Cyclic rig hierarchy.");
        visited.add(parent);
        const ancestor = data.restTransforms[parent];
        if (!object(ancestor) || ancestor.parent !== null && !names.has(ancestor.parent)) {
          throw new Error("Invalid rig hierarchy.");
        }
        parent = ancestor.parent;
      }
    }
    const segments = [];
    let start = null;
    data.frames.forEach((frame, index) => {
      if (!object(frame) || !Number.isFinite(frame.timeSeconds) || frame.timeSeconds < 0 ||
          index && frame.timeSeconds <= data.frames[index - 1].timeSeconds ||
          typeof frame.valid !== "boolean" || !object(frame.bones)) {
        throw new Error("Invalid bone frame or timestamp.");
      }
      if (frame.valid && data.rigNodes.some(name => !frame.bones[name])) throw new Error("Incomplete bone frame.");
      if (!frame.valid && Object.keys(frame.bones).length) throw new Error("Missing frames must not contain transforms.");
      for (const [name, value] of Object.entries(frame.bones)) {
        const rest = data.restTransforms[name];
        if (!names.has(name) || !object(value) || !quaternion(value.rotation) ||
            rest.parent === null && !vector(value.position, 3) ||
            rest.parent !== null && value.position !== undefined) {
          throw new Error("Invalid bone transform.");
        }
      }
      if (frame.valid && start === null) start = frame.timeSeconds;
      if (start !== null && (!frame.valid || index === data.frames.length - 1)) {
        segments.push([start, data.frames[frame.valid ? index : index - 1].timeSeconds]);
        start = null;
      }
    });
    if (segments.length !== data.clips.length) throw new Error("Clip segments do not match the validity mask.");
    const clipNames = new Set();
    data.clips.forEach((clip, index) => {
      if (!object(clip) || typeof clip.name !== "string" || !clip.name || clipNames.has(clip.name) ||
          clip.startTimeSeconds !== segments[index][0] || clip.endTimeSeconds !== segments[index][1]) {
        throw new Error("Invalid animation segment.");
      }
      clipNames.add(clip.name);
    });
    return data;
  }

  class Avatar {
    constructor(scene) {
      this.scene = scene;
      this.container = null;
      this.animation = null;
      this.mode = "baked";
    }
    clear() {
      if (this.container) this.container.dispose();
      this.container = null;
      this.animation = null;
      this.nodes = null;
      this.restNodes = null;
      this.mode = "baked";
    }
    async load(file) {
      const container = await BABYLON.SceneLoader.LoadAssetContainerAsync("", file, this.scene, undefined, ".glb");
      if (!container.skeletons.length) { container.dispose(); throw new Error("GLB has no rigged skeleton."); }
      this.restNodes = new Map();
      for (const skeleton of container.skeletons) {
        for (const bone of skeleton.bones) {
          const node = bone.getTransformNode();
          if (node) this.restNodes.set(node, {
            position: node.position.clone(),
            rotation: (node.rotationQuaternion || BABYLON.Quaternion.FromEulerVector(node.rotation)).clone(),
            scale: node.scaling.clone()
          });
        }
      }
      if (this.container) this.container.dispose();
      this.container = container;
      this.animation = null;
      this.mode = "baked";
      container.addAllToScene();
      container.animationGroups.forEach(group => { group.start(false); group.pause(); });
      this.setVisible(false);
    }
    setAnimation(data) {
      validate(data);
      if (!this.container) throw new Error("Load a GLB avatar before bone animation.");
      const nodes = new Map();
      for (const skeleton of this.container.skeletons) {
        for (const bone of skeleton.bones) {
          const node = bone.getTransformNode();
          if (node) {
            if (nodes.has(node.name)) throw new Error(`Duplicate rig node: ${node.name}`);
            nodes.set(node.name, node);
          }
        }
      }
      if (nodes.size !== data.rigNodes.length || data.rigNodes.some(name => !nodes.has(name))) {
        throw new Error("Animation and GLB rig names do not match.");
      }
      for (const [name, node] of nodes) {
        const rest = data.restTransforms[name];
        let parent = node.parent;
        while (parent && !nodes.has(parent.name)) parent = parent.parent;
        const original = this.restNodes?.get(node) || {
          position: node.position,
          rotation: node.rotationQuaternion || BABYLON.Quaternion.FromEulerVector(node.rotation)
        };
        const rotation = BABYLON.Quaternion.FromArray(rest.rotation);
        if ((parent?.name || null) !== rest.parent ||
            BABYLON.Vector3.Distance(original.position, BABYLON.Vector3.FromArray(rest.position)) > .001 ||
            1 - Math.abs(BABYLON.Quaternion.Dot(original.rotation, rotation)) > 1e-5) {
          throw new Error(`Animation and GLB rest rig do not match: ${name}`);
        }
      }
      this.animation = data;
      this.nodes = nodes;
    }
    setVisible(visible) {
      if (this.container) this.container.rootNodes.forEach(node => node.setEnabled(visible));
    }
    get duration() {
      if (!this.container) return 0;
      if (this.animation) return this.animation.frames[this.animation.frames.length - 1].timeSeconds;
      return Math.max(0, ...this.container.animationGroups.map(group =>
        group.to / (group.targetedAnimations[0]?.animation.framePerSecond || 30)));
    }
    renderPose(pose) {
      if (!this.container) throw new Error("Load a rig before retargeting a pose.");
      if (!pose) { this.setVisible(false); return false; }
      const names = new Map(Array.from(this.restNodes.keys(), node => [node.name, node]));
      const get = name => {
        const node = names.get(`mixamorig:${name}`);
        if (!node) throw new Error(`Pose retargeting requires the bundled Mixamo rig: ${name}`);
        return node;
      };
      const point = i => {
        const p = pose[i];
        if (!p || ![p.x, p.y, p.z].every(Number.isFinite)) throw new Error("Invalid retargeting joint.");
        return new BABYLON.Vector3(-p.x, -p.y, p.z);
      };
      const torso = point(11).add(point(12)).subtract(point(23).add(point(24)));
      const targets = [["Hips", torso], ["Spine", torso], ["Spine2", torso]];
      for (const [side, a, b, c, d, e, f] of [
        ["Left", 11, 13, 15, 23, 25, 27], ["Right", 12, 14, 16, 24, 26, 28]
      ]) {
        targets.push([`${side}Arm`, point(b).subtract(point(a))],
          [`${side}ForeArm`, point(c).subtract(point(b))],
          [`${side}UpLeg`, point(e).subtract(point(d))],
          [`${side}Leg`, point(f).subtract(point(e))]);
      }
      // Rotate the existing rest rig; never stretch bones to noisy landmark endpoints.
      for (const [name, direction] of targets) {
        get(name);
        if (direction.length() < .000001) throw new Error("Degenerate retargeting bone.");
      }
      this.container.animationGroups.forEach(group => group.stop());
      for (const [node, rest] of this.restNodes) {
        node.position.copyFrom(rest.position);
        node.scaling.copyFrom(rest.scale);
        node.rotationQuaternion = rest.rotation.clone();
        node.computeWorldMatrix(true);
      }
      for (const [name, direction] of targets) {
        const node = get(name), rest = this.restNodes.get(node);
        const inverse = node.parent ? node.parent.computeWorldMatrix(true).clone().invert() : BABYLON.Matrix.Identity();
        const desired = BABYLON.Vector3.TransformNormal(direction, inverse).normalize();
        const matrix = BABYLON.Matrix.Identity();
        rest.rotation.toRotationMatrix(matrix);
        const from = BABYLON.Vector3.TransformNormal(BABYLON.Axis.Y, matrix).normalize();
        const axis = BABYLON.Vector3.Cross(from, desired);
        const cosine = Math.max(-1, Math.min(1, BABYLON.Vector3.Dot(from, desired)));
        let swing = BABYLON.Quaternion.Identity();
        if (axis.length() > .000001) swing = BABYLON.Quaternion.RotationAxis(axis.normalize(), Math.acos(cosine));
        else if (cosine < 0) {
          const perpendicular = BABYLON.Vector3.Cross(from, Math.abs(from.x) < .9 ? BABYLON.Axis.X : BABYLON.Axis.Z);
          swing = BABYLON.Quaternion.RotationAxis(perpendicular.normalize(), Math.PI);
        }
        node.rotationQuaternion = swing.multiply(rest.rotation).normalize();
        node.computeWorldMatrix(true);
      }
      for (const node of this.restNodes.keys()) node.computeWorldMatrix(true);
      this.setVisible(true);
      return true;
    }
    render(time) {
      if (!this.container) return false;
      this.container.animationGroups.forEach(group => group.pause());
      if (this.animation && this.mode === "quaternion") {
        const frames = this.animation.frames;
        let low = 0, high = frames.length - 1;
        while (low < high) {
          const middle = Math.ceil((low + high) / 2);
          if (frames[middle].timeSeconds <= time) low = middle; else high = middle - 1;
        }
        const a = frames[low], b = frames[Math.min(low + 1, frames.length - 1)];
        const atSample = Math.abs(time - a.timeSeconds) < 1e-8;
        const valid = time >= frames[0].timeSeconds && time <= frames[frames.length - 1].timeSeconds &&
          a.valid && (atSample || b.valid);
        this.setVisible(valid);
        if (!valid) return false;
        const amount = atSample || a === b ? 0 : (time - a.timeSeconds) / (b.timeSeconds - a.timeSeconds);
        for (const name of this.animation.rigNodes) {
          const node = this.nodes.get(name), left = a.bones[name], right = b.valid ? b.bones[name] : left;
          node.rotationQuaternion = BABYLON.Quaternion.Slerp(
            BABYLON.Quaternion.FromArray(left.rotation), BABYLON.Quaternion.FromArray(right.rotation), amount);
          if (left.position && right.position) node.position.copyFrom(
            BABYLON.Vector3.Lerp(BABYLON.Vector3.FromArray(left.position), BABYLON.Vector3.FromArray(right.position), amount));
          else node.position.copyFrom(BABYLON.Vector3.FromArray(this.animation.restTransforms[name].position));
        }
        return true;
      }
      let visible = false;
      if (this.mode === "quaternion") throw new Error("Bone quaternion playback requires an animation JSON.");
      const animationTime = time + (this.animation?.glbTimeOffsetSeconds || 0);
      if (this.animation && !this.animation.clips.some(clip => time >= clip.startTimeSeconds && time <= clip.endTimeSeconds)) {
        this.setVisible(false);
        return false;
      }
      for (const group of this.container.animationGroups) {
        const fps = group.targetedAnimations[0]?.animation.framePerSecond || 30;
        const frame = animationTime * fps;
        if (frame + 1e-5 >= group.from && frame - 1e-5 <= group.to) {
          group.goToFrame(Math.min(group.to, Math.max(group.from, frame)));
          visible = true;
        }
      }
      this.setVisible(visible);
      return visible;
    }
  }
  root.KickitRigged = { validate, Avatar };
})(globalThis);
