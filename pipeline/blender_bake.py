"""Run with Blender --background --python blender_bake.py -- --motion FILE --output DIR --test-rig."""
import argparse
import json
import math
import os
import tempfile
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from kickit_pipeline.session import read_json, validate_motion

CONVERSION = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
REQUIRED = ("left_hip", "right_hip", "left_shoulder", "right_shoulder",
            "left_elbow", "right_elbow", "left_wrist", "right_wrist",
            "left_knee", "right_knee", "left_ankle", "right_ankle")


def read(path):
    return read_json(path)


def target(name):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def test_rig(mapping):
    data = bpy.data.armatures.new("KickItTestArmature")
    obj = bpy.data.objects.new(mapping["armature"], data)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    definitions = {
        "hips": ((0, 0, 1), (0, 0, 1.12), None),
        "spine": ((0, 0, 1.12), (0, 0, 1.4), "hips"),
        "chest": ((0, 0, 1.4), (0, 0, 1.6), "spine"),
        "head": ((0, 0, 1.6), (0, 0, 1.85), "chest"),
    }
    for side, sign in (("left", 1), ("right", -1)):
        definitions.update({
            f"{side}_upper_arm": ((sign * .2, 0, 1.55), (sign * .5, 0, 1.55), "chest"),
            f"{side}_forearm": ((sign * .5, 0, 1.55), (sign * .78, 0, 1.55), f"{side}_upper_arm"),
            f"{side}_hand": ((sign * .78, 0, 1.55), (sign * .88, 0, 1.55), f"{side}_forearm"),
            f"{side}_thigh": ((sign * .12, 0, 1), (sign * .12, 0, .55), "hips"),
            f"{side}_shin": ((sign * .12, 0, .55), (sign * .12, 0, .1), f"{side}_thigh"),
            f"{side}_foot": ((sign * .12, 0, .1), (sign * .12, -.2, .04), f"{side}_shin"),
        })
    bones = {}
    for key, (head, tail, parent) in definitions.items():
        bone = data.edit_bones.new(mapping["prefix"] + mapping["bones"][key])
        bone.head, bone.tail = head, tail
        if parent:
            bone.parent = bones[parent]
        bones[key] = bone
    bpy.ops.object.mode_set(mode="OBJECT")
    # A simple skinned fixture ensures exports contain a renderable skeleton/mesh.
    vertices, faces, groups = [], [], []
    for bone in obj.data.bones:
        for p in (bone.head_local, bone.tail_local):
            index = len(vertices)
            vertices.extend([tuple(p + Vector(offset)) for offset in ((-.04, -.04, 0), (.04, -.04, 0), (.04, .04, 0), (-.04, .04, 0))])
            groups.extend([bone.name] * 4)
            if index % 8 == 4:
                start = index - 4
                faces.extend([(start, start + 1, start + 2, start + 3),
                              (index, index + 3, index + 2, index + 1)] +
                             [(start + j, start + (j + 1) % 4, index + (j + 1) % 4, index + j) for j in range(4)])
    mesh = bpy.data.meshes.new("KickItTestMesh")
    mesh.from_pydata(vertices, [], faces)
    skin = bpy.data.objects.new("KickItTestMesh", mesh)
    bpy.context.scene.collection.objects.link(skin)
    skin.parent = obj
    modifier = skin.modifiers.new("Armature", "ARMATURE")
    modifier.object = obj
    for name in set(groups):
        group = skin.vertex_groups.new(name=name)
        group.add([i for i, value in enumerate(groups) if value == name], 1, "REPLACE")
    return obj


def body_frame(left, right, bottom, top):
    x = left - right
    z = top - bottom
    if x.length < 1e-6 or z.length < 1e-6 or x.cross(z).length < 1e-6:
        return None
    x.normalize()
    y = z.cross(x).normalized()
    z = x.cross(y).normalized()
    return Matrix((x, y, z)).transposed().to_4x4()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--motion", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--rig")
    parser.add_argument("--mapping", default=str(Path(__file__).parent / "rigs/mixamo.json"))
    parser.add_argument("--test-rig", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    output = Path(args.output).resolve()
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output must be absent or empty; rig files are never overwritten")
    data = validate_motion(read(args.motion))
    frames = data["frames"]
    times = [frame["timeSeconds"] for frame in frames]
    mapping = read(args.mapping)
    keys = ("hips", "spine", "chest", "head", "left_upper_arm", "left_forearm", "left_hand",
            "right_upper_arm", "right_forearm", "right_hand", "left_thigh", "left_shin", "left_foot",
            "right_thigh", "right_shin", "right_foot")
    if (type(mapping.get("version")) is not int or mapping["version"] != 1 or
            not isinstance(mapping.get("armature"), str) or not mapping["armature"] or
            not isinstance(mapping.get("prefix"), str) or not isinstance(mapping.get("bones"), dict) or
            set(mapping["bones"]) != set(keys) or any(not isinstance(v, str) or not v for v in mapping["bones"].values()) or
            len(set(mapping["bones"].values())) != len(keys)):
        raise ValueError("Invalid version 1 Mixamo rig mapping")
    if args.rig and args.test_rig:
        raise ValueError("Choose --rig or --test-rig, not both")
    if args.rig:
        bpy.ops.wm.open_mainfile(filepath=str(Path(args.rig).resolve()))
    if args.test_rig:
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete()
        obj = test_rig(mapping)
    else:
        obj = bpy.data.objects.get(mapping["armature"])
    if obj is None or obj.type != "ARMATURE":
        raise ValueError("A Mixamo armature is required; supply --rig or --test-rig")
    names = {key: mapping["prefix"] + value for key, value in mapping["bones"].items()}
    if any(name not in obj.pose.bones for name in names.values()):
        raise ValueError("Rig mapping references missing bones")
    if obj.data.bones[names["hips"]].parent is not None:
        raise ValueError("Mapped hips must be a root bone for root-only translation")
    if any(abs(scale - 1) > 1e-6 for scale in obj.scale):
        raise ValueError("Apply armature object scale before baking")
    if obj.constraints or any(bone.constraints for bone in obj.pose.bones):
        raise ValueError("Remove source rig constraints before baking a working copy")
    if any(bone.use_inherit_rotation is False or bone.inherit_scale != "FULL" for bone in obj.data.bones):
        raise ValueError("Rig requires standard inherited bone transforms")
    if obj.animation_data:
        print("KickIt: clearing source armature animations in the working copy")
        obj.animation_data_clear()
    for key, ancestor in (("spine", "hips"), ("chest", "spine")):
        parent = obj.data.bones[names[key]].parent
        while parent and parent.name != names[ancestor]:
            parent = parent.parent
        if parent is None:
            raise ValueError("Rig mapping must follow hips -> spine -> chest ancestry")
    for side in ("left", "right"):
        for child, parent in (("forearm", "upper_arm"), ("shin", "thigh")):
            if obj.data.bones[names[f"{side}_{child}"]].parent != obj.data.bones[names[f"{side}_{parent}"]]:
                raise ValueError("Rig limb mapping must use contiguous two-bone chains")
    first = next((frame for frame in frames if all(
        frame["joints"].get(name, {}).get("status") == "observed" for name in REQUIRED)), None)
    if first is None:
        raise ValueError("No complete observed required-body pose for rig alignment")
    point = lambda frame, name: Vector(frame["joints"][name]["xyz"])
    rest_hips = (point(first, "left_hip") + point(first, "right_hip")) * .5
    actor_length = (point(first, "left_hip") - point(first, "left_knee")).length + (
        point(first, "left_knee") - point(first, "left_ankle")).length
    rig_length = obj.data.bones[names["left_thigh"]].length + obj.data.bones[names["left_shin"]].length
    if actor_length < .1:
        raise ValueError("Degenerate actor limb length")
    scale = rig_length / actor_length
    rest_body = body_frame(point(first, "left_hip"), point(first, "right_hip"), rest_hips,
                           (point(first, "left_shoulder") + point(first, "right_shoulder")) * .5)
    if rest_body is None:
        raise ValueError("Degenerate rest body orientation")
    rest_origin = obj.matrix_world @ obj.data.bones[names["hips"]].head_local
    rest_rig = body_frame(
        obj.matrix_world @ obj.data.bones[names["left_thigh"]].head_local,
        obj.matrix_world @ obj.data.bones[names["right_thigh"]].head_local, rest_origin,
        obj.matrix_world @ ((obj.data.bones[names["left_upper_arm"]].head_local +
                            obj.data.bones[names["right_upper_arm"]].head_local) * .5))
    if rest_rig is None:
        raise ValueError("Degenerate rig body orientation")
    alignment = (rest_rig @ rest_body.inverted()).to_3x3()
    transform_point = lambda p: rest_origin + (alignment @ (p - rest_hips)) * scale
    rest_chest = body_frame(point(first, "left_shoulder"), point(first, "right_shoulder"), rest_hips,
                           (point(first, "left_shoulder") + point(first, "right_shoulder")) * .5)
    if rest_chest is None:
        raise ValueError("Degenerate rest chest orientation")
    object_rotation = obj.matrix_world.to_3x3()
    def pose_rotation(current, rest):
        world = alignment @ (current @ rest.inverted()).to_3x3() @ alignment.inverted()
        return (object_rotation.inverted() @ world @ object_rotation).to_4x4()
    helpers, limb_targets = [], {}
    for side in ("left", "right"):
        for kind, proximal, distal, end in (("arm", "upper_arm", "forearm", "wrist"), ("leg", "thigh", "shin", "ankle")):
            goal = target(f"KickIt-{side}-{kind}-goal")
            pole = target(f"KickIt-{side}-{kind}-pole")
            helpers.extend([goal, pole])
            limb_targets[(side, kind)] = (goal, pole, end)
            constraint = obj.pose.bones[names[f"{side}_{distal}"]].constraints.new("IK")
            constraint.name = "KickItIK"
            constraint.target, constraint.pole_target = goal, pole
            constraint.chain_count = 2
            constraint.use_stretch = False
            base = obj.data.bones[names[f"{side}_{proximal}"]]
            distal_bone = obj.data.bones[names[f"{side}_{distal}"]]
            joint_name = "elbow" if kind == "arm" else "knee"
            initial_pole = transform_point(point(first, f"{side}_{joint_name}"))
            head = obj.matrix_world @ base.head_local
            axis = object_rotation @ (base.tail_local - base.head_local)
            normal = (obj.matrix_world @ distal_bone.tail_local - head).cross(initial_pole - head)
            projected = normal.cross(axis)
            if projected.length > 1e-8:
                x_axis = object_rotation @ base.matrix_local.to_3x3().col[0]
                angle = x_axis.angle(projected)
                constraint.pole_angle = -angle if x_axis.cross(projected).dot(axis) >= 0 else angle
            else:
                print(f"KickIt: estimated rest pole roll for straight {side} {kind}")
            for key in (proximal, distal):
                obj.pose.bones[names[f"{side}_{key}"]].ik_stretch = 0
    scene = bpy.context.scene
    scene.render.fps = round(data["fps"])
    scene.render.fps_base = scene.render.fps / data["fps"]
    scene.frame_start, scene.frame_end = 1, len(frames)
    samples, validities, expected = [], [], []
    previous = {}
    clips = []
    start = None
    for index, frame in enumerate(frames, 1):
        scene.frame_set(index)
        complete = all(frame["joints"].get(name, {}).get("xyz") is not None for name in REQUIRED)
        validities.append(complete)
        if not complete:
            if start is not None:
                clips.append((start, index - 1))
                start = None
            samples.append(None)
            expected.append(None)
            continue
        hips = (point(frame, "left_hip") + point(frame, "right_hip")) * .5
        shoulders = (point(frame, "left_shoulder") + point(frame, "right_shoulder")) * .5
        orientation = body_frame(point(frame, "left_hip"), point(frame, "right_hip"), hips, shoulders)
        if orientation is None:
            validities[-1] = False
            if start is not None:
                clips.append((start, index - 1))
                start = None
            samples.append(None)
            expected.append(None)
            continue
        if start is None:
            start = index
        for bone in obj.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        # Seed straight knees away from the IK solver's collinear singularity.
        for side in ("left", "right"):
            shin = obj.pose.bones[names[f"{side}_shin"]]
            shin.rotation_mode = "QUATERNION"
            shin.rotation_quaternion = Quaternion(Vector((1, 0, 0)), .01)
        rotation = pose_rotation(orientation, rest_body)
        hips_bone = obj.pose.bones[names["hips"]]
        hips_matrix = rotation @ hips_bone.bone.matrix_local
        hips_matrix.translation = obj.matrix_world.inverted() @ transform_point(hips)
        hips_bone.matrix = hips_matrix
        bpy.context.view_layer.update()
        chest_orientation = body_frame(point(frame, "left_shoulder"), point(frame, "right_shoulder"), hips, shoulders)
        if chest_orientation is not None:
            spine = obj.pose.bones[names["spine"]]
            matrix = pose_rotation(chest_orientation, rest_chest) @ spine.bone.matrix_local
            matrix.translation = spine.matrix.translation
            spine.matrix = matrix
        for (side, kind), (goal, pole, end) in limb_targets.items():
            goal.location = transform_point(point(frame, f"{side}_{end}"))
            joint = "elbow" if kind == "arm" else "knee"
            upper = "shoulder" if kind == "arm" else "hip"
            a, b, c = (point(frame, f"{side}_{name}") for name in (upper, joint, end))
            axis = c - a
            bend = b - (a + axis * ((b - a).dot(axis) / max(axis.length_squared, 1e-12)))
            if bend.length < .005:
                bend = previous.get((side, kind), Vector((0, -1, 0)))
            else:
                bend.normalize()
                previous[(side, kind)] = bend
            pole.location = transform_point(b + bend * .4)
        bpy.context.view_layer.update()
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        matrices = {bone.name: bone.matrix.copy() for bone in evaluated.pose.bones}
        samples.append(matrices)
        expected.append({name: list(evaluated.matrix_world @ matrix.translation) for name, matrix in matrices.items()})
    if start is not None:
        clips.append((start, len(frames)))
    if not clips:
        raise ValueError("No valid animation segments")
    for bone in obj.pose.bones:
        for constraint in list(bone.constraints):
            if constraint.name == "KickItIK":
                bone.constraints.remove(constraint)
    for helper in helpers:
        bpy.data.objects.remove(helper, do_unlink=True)
    output.mkdir(parents=True, exist_ok=True, mode=0o700)
    destination = output
    staging = tempfile.TemporaryDirectory(prefix=".kickit-bake-", dir=destination)
    output = Path(staging.name)
    animation_frames = []
    exported_clips = []
    rest_transforms = {}
    for bone in obj.data.bones:
        local = bone.parent.matrix_local.inverted() @ bone.matrix_local if bone.parent else bone.matrix_local
        converted = local if bone.parent else CONVERSION @ local
        location, quaternion, _ = converted.decompose()
        rest_transforms[bone.name] = {"position": list(location), "rotation": [quaternion.x, quaternion.y, quaternion.z, quaternion.w],
                                     "parent": bone.parent.name if bone.parent else None}
    actions = []
    previous_quats = {}
    for begin, end in clips:
        action = bpy.data.actions.new(f"KickIt_{begin}_{end}")
        obj.animation_data_create()
        obj.animation_data.action = action
        for index in range(begin, end + 1):
            scene.frame_set(index)
            matrices = samples[index - 1]
            for bone in obj.pose.bones:
                bone.rotation_mode = "QUATERNION"
                arguments = {"matrix": matrices[bone.name], "matrix_local": bone.bone.matrix_local, "invert": True}
                if bone.parent:
                    arguments.update(parent_matrix=matrices[bone.parent.name],
                                     parent_matrix_local=bone.parent.bone.matrix_local)
                bone.matrix_basis = bone.bone.convert_local_to_pose(**arguments)
                if bone.parent:
                    if bone.location.length > .001:
                        raise ValueError(f"Non-root translation exceeds fixed-rig tolerance: {bone.name}")
                    bone.location = Vector((0, 0, 0))
            bpy.context.view_layer.update()
            rotations = {}
            for bone in obj.pose.bones:
                bone.keyframe_insert(data_path="rotation_quaternion", frame=index)
                if not bone.parent:
                    bone.keyframe_insert(data_path="location", frame=index)
                evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
                actual = evaluated.pose.bones[bone.name]
                local = actual.parent.matrix.inverted() @ actual.matrix if actual.parent else actual.matrix
                converted = local if bone.parent else CONVERSION @ local
                location, quaternion, _ = converted.decompose()
                quaternion.normalize()
                if bone.name in previous_quats and quaternion.dot(previous_quats[bone.name]) < 0:
                    quaternion.negate()
                previous_quats[bone.name] = quaternion.copy()
                rotations[bone.name] = {"rotation": [quaternion.x, quaternion.y, quaternion.z, quaternion.w],
                                        **({"position": list(location)} if not bone.parent else {})}
            animation_frames.append({"timeSeconds": frames[index - 1]["timeSeconds"], "valid": True, "bones": rotations,
                                     "estimatedBody": any(frames[index - 1]["joints"][name]["status"] == "estimated"
                                                          for name in REQUIRED)})
        for curve in action.fcurves:
            for key in curve.keyframe_points:
                key.interpolation = "LINEAR"
        track = obj.animation_data.nla_tracks.new()
        track.name = action.name
        track.strips.new(action.name, begin, action)
        actions.append(action)
        exported_clips.append({"name": action.name, "startTimeSeconds": frames[begin - 1]["timeSeconds"],
                               "endTimeSeconds": frames[end - 1]["timeSeconds"]})
    obj.animation_data.action = None
    for index, valid in enumerate(validities):
        if not valid:
            animation_frames.append({"timeSeconds": frames[index]["timeSeconds"], "valid": False, "bones": {}})
    animation_frames.sort(key=lambda frame: frame["timeSeconds"])
    payload = {"format": "kickit-bone-animation", "version": 1, "axes": "gltf-right-handed-y-up",
               "quaternionOrder": "xyzw", "rigNodes": list(obj.data.bones.keys()),
               "restTransforms": rest_transforms, "clips": exported_clips, "frames": animation_frames,
               "glbTimeOffsetSeconds": 1 / data["fps"] - times[0],
               "provenance": {"motion": data["session_id"], "calibration_id": data.get("calibration_id"),
                              "source_summary": data.get("source_summary"), "estimatedTwist": True, "actorScale": scale}}
    with (output / "bone-animation.json").open("x") as handle:
        json.dump(payload, handle, allow_nan=False)
    with (output / "evaluated-joints.json").open("x") as handle:
        json.dump(expected, handle, allow_nan=False)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    for child in obj.children:
        if child.type == "MESH":
            child.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=str(output / "avatar.glb"), export_format="GLB",
                              use_selection=True, export_animations=True, export_nla_strips=True,
                              export_force_sampling=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "baked.blend"))
    for path in output.iterdir():
        if path.is_file():
            os.chmod(path, 0o600)
            with path.open("rb") as handle:
                os.fsync(handle.fileno())
            os.link(path, destination / path.name)
    staging.cleanup()
    print(f"KickIt baked {sum(validities)} valid poses in {len(clips)} segments to {destination}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"KickIt Blender failed: {error}", file=sys.stderr)
        raise
