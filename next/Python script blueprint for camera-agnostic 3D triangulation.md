This modular, production-ready Python blueprint uses aniposelib and OpenCV to handle camera-agnostic 3D triangulation. It dynamically loops over anywhere from 2 to 12+ camera inputs, filters out occluded joints based on a confidence threshold, and saves a single, clean 3D point cloud file ready for your Blender skeleton driver.
Make sure you install the required packages first:
bash
pip install numpy aniposelib opencv-python
Używaj kodu z rozwagą.

The Camera-Agnostic Triangulation Blueprint

python
import numpy as np
import json
import os
from typing import List, Dict, Any
from aniposelib.cameras import CameraGroup

# ==========================================
# 1. CONFIGURATION & THRESHOLDS
# ==========================================
CONFIDENCE_THRESHOLD = 0.4  # Ignore 2D joints with lower confidence (0.0 - 1.0)

def load_session_config(config_path: str) -> List[Dict[str, Any]]:
    """
    Loads camera calibration matrices dynamically.
    Works whether you have 2 cameras or 12 cameras.
    
    Expected JSON Structure:
    [
      {
        "camera_id": "cam_01",
        "matrix_k": [[f_x, 0, c_x], [0, f_y, c_y], [0, 0, 1]],  # Intrinsics
        "dist_coef": [k1, k2, p1, p2],                          # Distortion
        "rotation": [[r11, r12, r13], ...],                     # Extrinsics R
        "translation": [t1, t2, t3]                             # Extrinsics T
      },
      ...
    ]
    """
    with open(config_path, 'r') as f:
        return json.load(f)

# ==========================================
# 2. CORE TRIANGULATION ENGINE
# ==========================================
def triangulate_multi_view(
    camera_configs: List[Dict[str, Any]], 
    all_camera_2d_data: Dict[str, Dict[int, Dict[str, List[float]]]]
) -> Dict[int, Dict[str, List[float]]]:
    """
    Triangulates 2D coordinates into a single 3D point cloud over N cameras.
    
    :param camera_configs: List of dicts containing loaded camera matrices.
    :param all_camera_2d_data: Structured 2D data: { cam_id: { frame_idx: { joint_name: [x, y, confidence] } } }
    :return: Structured 3D data: { frame_idx: { joint_name: [X, Y, Z] } }
    """
    
    # Initialize aniposelib's CameraGroup to handle multi-view math automatically
    cam_names = [cam["camera_id"] for cam in camera_configs]
    cgroup = CameraGroup(cam_names)
    
    # Dynamically inject matrices into the CameraGroup object based on camera count
    for cam in camera_configs:
        cgroup.set_camera_matrices(
            name=cam["camera_id"],
            matrix_k=np.array(cam["matrix_k"]),
            dist_coef=np.array(cam["dist_coef"]),
            rotation=np.array(cam["rotation"]),
            translation=np.array(cam["translation"])
        )
        
    # Discover all frames and unique joint names across the datasets
    sample_cam = cam_names[0]
    frame_indices = sorted(list(all_camera_2d_data[sample_cam].keys()))
    joint_names = list(all_camera_2d_data[sample_cam][frame_indices[0]].keys())
    
    num_cameras = len(cam_names)
    print(f"Initializing triangulation loop for {num_cameras} cameras across {len(frame_indices)} frames...")

    output_3d_data = {}

    # Loop frame by frame
    for frame_idx in frame_indices:
        output_3d_data[frame_idx] = {}
        
        for joint in joint_names:
            points_2d = []
            
            # Gather coordinates from all N cameras for this specific joint
            for cam_id in cam_names:
                # [x, y, confidence]
                raw_point = all_camera_2d_data[cam_id][frame_idx].get(joint, [0.0, 0.0, 0.0])
                
                # If confidence is below threshold, mark it as NaN so aniposelib ignores it
                if raw_point[2] < CONFIDENCE_THRESHOLD:
                    points_2d.append([np.nan, np.nan])
                else:
                    points_2d.append([raw_point[0], raw_point[1]])
            
            points_2d = np.array(points_2d).reshape(1, num_cameras, 2)
            
            # Count how many cameras actually see the joint on this frame
            valid_cameras = np.sum(~np.isnan(points_2d[0, :, 0]))
            
            if valid_cameras >= 2:
                # Robust algebraic multi-view triangulation (ignores NaN views automatically)
                points_3d = cgroup.triangulate(points_2d)
                
                # Extract coordinates [X, Y, Z]
                output_3d_data[frame_idx][joint] = points_3d[0].tolist()
            else:
                # If less than 2 cameras see the joint, it's impossible to triangulate (blind spot)
                output_3d_data[frame_idx][joint] = [None, None, None]
                
    return output_3d_data

# ==========================================
# 3. PIPELINE ORCHESTRATION / EXECUTION
# ==========================================
if __name__ == "__main__":
    # --- STEP A: Load Configuration ---
    # This automatically accommodates 2, 4, 8, or 12 cameras based on file contents
    config_file = "camera_setup_config.json"
    
    if not os.path.exists(config_file):
        print(f"Error: Please generate a valid {config_file} containing your multi-camera matrices first.")
        exit(1)
        
    camera_setups = load_session_config(config_file)
    
    # --- STEP B: Mock Data Loader (Replace with your actual pipeline parsing) ---
    # In a real environment, this dictionary is populated by processing each camera's 
    # tracking video (.mp4) through MediaPipe or YOLOv10-Pose.
    mock_2d_pipeline_data = {}
    for cam in camera_setups:
        cam_id = cam["camera_id"]
        # Generate 10 dummy frames for testing purposes
        mock_2d_pipeline_data[cam_id] = {
            frame_i: {
                "RightKnee": [320.0 + frame_i, 240.0, 0.95],
                "LeftAnkle": [150.0, 400.0 - frame_i, 0.88],
                "Hips": [300.0, 300.0, 0.99]
            } for frame_i in range(10)
        }

    # --- STEP C: Run Multi-View Triangulation ---
    clean_3d_points = triangulate_multi_view(camera_setups, mock_2d_pipeline_data)
    
    # --- STEP D: Export Unified 3D Data for Blender ---
    output_filename = "unified_poomsae_3d_points.json"
    with open(output_filename, 'w') as out_f:
        json.dump(clean_3d_points, out_f, indent=2)
        
    print(f"Successfully processed and written clean 3D coordinates to '{output_filename}'!")
Używaj kodu z rozwagą.

Architectural Key Elements

1. Dynamic Scaling: The loop over for cam_id in cam_names: expands or contracts cleanly based on your calibration configuration file.
2. The NaN Strategy: Stripping weak data lines out and changing them to np.nan signals aniposelib's underlying optimizer to automatically recalculate using only the active, highly visible cameras.
3. Decoupled Strategy: The resulting output file removes camera dimensions completely. It generates standard 3D keypoint arrays that can be handed to a Blender script seamlessly.