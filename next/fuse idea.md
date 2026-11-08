An "on-the-fly" physical setup paired with a Blender-to-Babylon.js runtime pipeline is an excellent, lean choice. Since real-time processing is deferred to later, you can rely on precise asynchronous post-processing tools to build a clean pipeline.
The ideal architecture maps the tracking data cleanly from the physical site into your Babylon.js WebGL Engine runtime using standard glTF/GLB animations:
[3x On-The-Fly Videos] ➔ [Colmap / Anipose (Post-Processing)] ➔ [Blender Rig Constraints] ➔ [Export to .glb] ➔ [Babylon.js Animation Groups]

1. Handling "On-The-Fly" 3-Camera Calibration

Without permanent studio mounts, your camera positions, angles, and focal lengths change every time you record a new Poomsae session.
• Natural Feature Calibration: Before the athlete performs, record a 15-second clip of someone waving a bright object or simply walking around the entire mat.
• The Tool Chain: Use COLMAP or the Anipose Calibration API to automatically calculate the cameras' relative 3D positions (extrinsics) dynamically from the video features alone. No manual tape measures required.

2. The Blender Pipeline (Rigging & Mapping)

To prevent your Taekwondo avatar's limbs from stretching unnaturally during fast kicks, you must anchor the raw spatial coordinates to a rigid armature inside Blender.
• The Avatar Construction: Model or import your character in a clean T-Pose or A-Pose using Blender. Ensure your skeleton follows standard human bone hierarchies (e.g., standard Mixamo structure).
• The Retargeting Driver: Write a simple Python script inside Blender to parse your extracted 3D (X, Y, Z) joint arrays. Instead of directly applying coordinates to mesh vertex locations, use Blender's Inverse Kinematics (IK) Constraints on the limbs. Hook the IK targets to your calculated 3D coordinates.
• Fixing Interpenetration: Taekwondo Poomsae requires crisp stances where feet rest flat on the ground. Use Blender's "Floor" constraints on the feet bones so your tracking noise doesn't force the avatar to clip beneath the virtual floor.

3. Web Delivery & Babylon.js Runtime Optimization

Babylon.js excels at playing back optimized bone-animation data via standard WebGL.
• The Export Format: Bake your constraint-driven animations down into raw keyframes directly onto the skeleton, then export the avatar as a single .glb (glTF 2.0 Binary) file.
• Engine Implementation: In Babylon.js, handle your Poomsae movements natively using AnimationGroups. This gives you precision controls over the playback speed (essential for analyzing martial arts forms frame-by-frame) and clean blending between different forms.
javascript
// Example: Loading and controlling the Poomsae movement in Babylon.js
BABYLON.SceneLoader.ImportMeshAsync("", "models/", "taekwondo_avatar.glb", scene).then((result) => {
    const avatar = result.meshes[0];
    const poomsaeAnim = scene.getAnimationGroupByName("Koryo_Form");
    
    // Smoothly scale speed for martial arts performance analysis
    poomsaeAnim.speedRatio = 0.5; // Play at half speed
    poomsaeAnim.start(true);       // Loop the performance
});
Używaj kodu z rozwagą.
• Future-Proofing for Real-Time: When you migrate to a live system later, you will bypass the .glb export step. Instead, your multi-view calculation engine will stream raw bone rotation vectors (quaternions) over a WebSocket directly into Babylon.js, updating the avatar bones dynamically via transformNode.rotationQuaternion on every render frame.

To implement a bone rotation (quaternion) pipeline for Taekwondo Poomsae using 3 cameras, Blender, and Babylon.js, you must bridge the gap between spatial video data (X,Y,Z) and angular skeletal data (Quaternions).
Because you are planning an on-the-fly camera setup, you cannot rely on fixed studio coordinates. Here is a production-ready blueprint to structure your data pipeline and technical implementation.

1. The Core Data Flow Architecture

The biggest hurdle is that 2D/3D pose estimators (like MediaPipe or YOLO-Pose) only output point coordinates, not rotations. Your architecture must convert those points into relative rotations:
[3x Cameras] ➔ 2D Extraction (MediaPipe) ➔ 3D Triangulation (Anipose) ➔ Rotational Retargeting (Blender/Python) ➔ Runtime (.glb / WebSockets) ➔ Web App (Babylon.js)

2. Step-by-Step Implementation Plan


Phase A: 3D Point Generation (The Foundation)

1. Calibrate: Use a moving wand or AprilTag cube to let Anipose calculate the extrinsic parameters of your three on-the-fly cameras.
2. Triangulate: Run 2D pose detection on all three synchronized videos. Use aniposelib to lift those 2D coordinates into a single 3D coordinate stream (X, Y, Z) per joint, per frame.

Phase B: Solving for Rotations (The "Retargeting" Engine)

You need to convert the absolute 3D joint positions into localized rotations relative to a parent bone. The industry standard for doing this mathematically is called Inverse Kinematics (IK) optimization or Cosines/Cross-Product directional mapping.
Because you are using Blender to rig your avatar, you can use Blender’s headless Python API (bpy) to act as your post-processing math engine:
1. Build a Drive Skeleton in Blender: Create a simple skeleton matching the bone structure of your final avatar.
2. Apply IK Targets: In Blender, place empty 3D objects ("Empties") at the tracked 3D locations (X, Y, Z) generated by your triangulation step. Assign Blender IK Constraints to the hands and feet, pointing to these Empties.
3. Bake and Extract: When Blender's IK system solves the pose to reach the Empties, it automatically calculates the exact quaternion rotations for every single bone in the hierarchy.
4. Export: Export the final animation directly into a .glb file, or save the frame-by-frame quaternion data as a JSON file if you want to test streaming logic.

Phase C: Designing the Data Structure

Whether you write to a file or stream over a network later, your JSON data format for a single frame should look like this:
json
{
  "frame_id": 1420,
  "timestamp": 47.33,
  "bones": {
    "Hips":         {"pos": [0.0, 0.95, -0.1], "rot": [0.0, 0.0, 0.0, 1.0]},
    "LeftUpperArm": {"rot": [0.123, -0.456, 0.789, 0.234]},
    "LeftForearm":  {"rot": [0.57, 0.01, -0.32, 0.76]},
    "RightThigh":   {"rot": [-0.22, 0.44, 0.81, 0.31]},
    "RightShin":    {"rot": [0.91, 0.0, 0.0, 0.41]}
  }
}
Używaj kodu z rozwagą.
Note: Only the Hips (Root) require an absolute spatial position (pos) to move the avatar across the floor. All other limbs only require a rotation (rot).

Phase D: Babylon.js Runtime Integration

Inside Babylon.js, you will target the bones of your loaded GLB model. Because Babylon.js maps GLB bones to TransformNode objects, applying the data is highly performant.
1. Load the Model cleanly: Ensure the model is imported without baked-in default animations conflicting with your data.
2. Map the Hierarchy: Ensure your data keys (LeftUpperArm) exactly match the node IDs inside your Babylon.js skeleton.
3. Apply the Quaternions:
javascript
// Step 1: Find the Babylon transform nodes for your bones
const leftForearmNode = scene.getTransformNodeByName("LeftForearm");
const rootHipsNode = scene.getTransformNodeByName("Hips");

// Step 2: Update per frame (either from a JSON array or a WebSocket)
function updateAvatarFrame(frameData) {
    // Move the whole avatar through space via the root hip
    rootHipsNode.position.set(frameData.bones.Hips.pos[0], frameData.bones.Hips.pos[1], frameData.bones.Hips.pos[2]);

    // Rotate individual joints smoothly
    leftForearmNode.rotationQuaternion.set(
        frameData.bones.LeftForearm.rot[0],
        frameData.bones.LeftForearm.rot[1],
        frameData.bones.LeftForearm.rot[2],
        frameData.bones.LeftForearm.rot[3]
    );
}
Używaj kodu z rozwagą.

3. Pitfalls to Avoid in Taekwondo Tracking

• The T-Pose Offset: If your tracking skeleton’s default "zero rotation" state is different from your Blender avatar's default design pose, your avatar's limbs will bend backward or twist horribly. Ensure your tracking software math and your Blender character share the exact same default T-pose initialization.
• The "Twist" Blindspot: 3-camera setups can easily track the direction of an elbow or knee. However, they struggle to see if a forearm or wrist is twisting (axial rotation) during a punch. To solve this for Taekwondo, you will want to add synthetic constraints in your math layer—for example, forcing the wrist rotation to automatically align with the forearm angle during extended punches.