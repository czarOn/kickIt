from itertools import combinations

import cv2
import numpy as np
from scipy.optimize import least_squares

from .session import DEFAULTS, finite_number


def projection(camera, point):
    r = np.asarray(camera["R"], dtype=float)
    t = np.asarray(camera["t"], dtype=float)
    rv, _ = cv2.Rodrigues(r)
    pixels, _ = cv2.projectPoints(np.asarray(point, dtype=float).reshape(1, 3), rv, t,
                                 np.asarray(camera["K"], dtype=float),
                                 np.asarray(camera["distortion"], dtype=float))
    return pixels.reshape(2)


def dlt(views):
    rows = []
    for view in views:
        p = view["P"]
        x, y = view["ray"][:2]
        weight = np.sqrt(view["confidence"])
        rows.extend((weight * (x * p[2] - p[0]), weight * (y * p[2] - p[1])))
    _, singular, vh = np.linalg.svd(np.asarray(rows))
    homogeneous = vh[-1]
    if abs(homogeneous[3]) < 1e-12 or singular[-2] < 1e-10:
        return None
    point = homogeneous[:3] / homogeneous[3]
    return point if np.isfinite(point).all() else None


def solve_joint(observations, cameras, settings=None):
    settings = {**DEFAULTS, **(settings or {})}
    views = []
    for identity in sorted(observations):
        value = observations[identity]
        if identity not in cameras:
            raise ValueError(f"Unknown observation camera {identity}")
        if value is None:
            continue
        if not isinstance(value, dict):
            raise ValueError(f"{identity}: observation must be an object")
        coordinates = value.get("xy")
        confidence = value.get("confidence", 0)
        if (not isinstance(coordinates, list) or len(coordinates) != 2 or
                not all(finite_number(x) for x in coordinates) or not finite_number(confidence) or
                not 0 <= confidence <= 1):
            raise ValueError(f"{identity}: invalid joint observation")
        xy = np.asarray(coordinates, dtype=float)
        if confidence < settings["confidence"]:
            continue
        camera = cameras[identity]
        r = np.asarray(camera["R"], dtype=float)
        t = np.asarray(camera["t"], dtype=float)
        ray = cv2.undistortPoints(xy.reshape(1, 1, 2), np.asarray(camera["K"], dtype=float),
                                  np.asarray(camera["distortion"], dtype=float)).reshape(2)
        direction = r.T @ np.r_[ray, 1]
        direction /= np.linalg.norm(direction)
        views.append({"id": identity, "camera": camera, "xy": xy, "confidence": confidence,
                      "ray": np.r_[ray, 1], "direction": direction,
                      "P": np.column_stack((r, t))})
    missing = {"xyz": None, "status": "missing", "inliers": [], "reprojection_px": None}
    if len(views) < 2:
        return {**missing, "reason": "fewer-than-two-views"}

    def angle_ok(group):
        return any(np.degrees(np.arccos(np.clip(abs(np.dot(a["direction"], b["direction"])), 0, 1))) + 1e-10 >=
                   settings["min_ray_angle_degrees"] for a, b in combinations(group, 2))

    def errors(point):
        return np.asarray([np.linalg.norm(projection(v["camera"], point) - v["xy"]) for v in views])

    def positive(point, group):
        return all((v["P"] @ np.r_[point, 1])[2] > 1e-8 for v in group)

    if not angle_ok(views):
        return {**missing, "reason": "degenerate-ray-angle"}
    maximum = settings["ransac_hypotheses"]
    pair_count = len(views) * (len(views) - 1) // 2
    if pair_count <= maximum:
        pairs = list(combinations(range(len(views)), 2))
    else:
        rng = np.random.default_rng(0)
        pairs = set()
        while len(pairs) < maximum:
            a, b = rng.choice(len(views), 2, replace=False)
            pairs.add((min(a, b), max(a, b)))
        pairs = sorted(pairs)
    candidates = [list(range(len(views)))] + [list(pair) for pair in pairs]
    best = None
    for indices in candidates:
        subset = [views[i] for i in indices]
        if not angle_ok(subset):
            continue
        point = dlt(subset)
        if point is None:
            continue
        residual = errors(point)
        inliers = [i for i in range(len(views)) if residual[i] <= settings["reprojection_px"] and positive(point, [views[i]])]
        if len(inliers) < 2:
            continue
        score = (len(inliers), -float(np.median(residual[inliers])))
        if best is None or score > best[0]:
            best = (score, inliers)
    if best is None:
        return {**missing, "reason": "no-reprojection-consensus"}
    inliers = best[1]
    for _ in range(3):
        subset = [views[i] for i in inliers]
        if len(subset) < 2 or not angle_ok(subset):
            return {**missing, "reason": "degenerate-inliers"}
        point = dlt(subset)
        if point is None:
            return {**missing, "reason": "singular-dlt"}

        def residual(x):
            return np.concatenate([(projection(v["camera"], x) - v["xy"]) * np.sqrt(v["confidence"]) for v in subset])

        result = least_squares(residual, point, loss="huber", f_scale=settings["reprojection_px"], max_nfev=100)
        if not result.success or not np.isfinite(result.x).all():
            return {**missing, "reason": "refinement-failed"}
        point = result.x
        error = errors(point)
        retained = [i for i in inliers if error[i] <= settings["reprojection_px"] and positive(point, [views[i]])]
        if retained == inliers:
            return {"xyz": point.tolist(), "status": "observed",
                    "inliers": [views[i]["id"] for i in inliers],
                    "reprojection_px": float(np.sqrt(np.mean(error[inliers] ** 2))),
                    "consensus": "two-view-geometric" if len(views) == 2 else "robust-n-view"}
        inliers = retained
    return {**missing, "reason": "unstable-inliers"}
