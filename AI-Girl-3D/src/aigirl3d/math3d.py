from __future__ import annotations

import math
import numpy as np

_EPS = 1e-9


def vec3(value=(0.0, 0.0, 0.0)) -> np.ndarray:
    """Return a finite 3D vector as a float array."""
    result = np.asarray(value, dtype=float)
    if result.shape != (3,) or not np.isfinite(result).all():
        raise ValueError("Expected a finite 3D vector")
    return result.copy()


def quat_identity() -> np.ndarray:
    """Quaternion layout is (w, x, y, z)."""
    return np.array([1.0, 0.0, 0.0, 0.0], dtype=float)


def quat_normalize(q) -> np.ndarray:
    result = np.asarray(q, dtype=float)
    if result.shape != (4,) or not np.isfinite(result).all():
        raise ValueError("Quaternion must be a finite (w,x,y,z) vector")
    norm = float(np.linalg.norm(result))
    if norm < _EPS:
        raise ValueError("Zero-length quaternion")
    return result / norm


def quat_conjugate(q) -> np.ndarray:
    w, x, y, z = quat_normalize(q)
    return np.array([w, -x, -y, -z], dtype=float)


def quat_multiply(a, b) -> np.ndarray:
    """Hamilton product. Both operands and the result are unit rotations."""
    aw, ax, ay, az = quat_normalize(a)
    bw, bx, by, bz = quat_normalize(b)
    product = np.array([
        aw*bw - ax*bx - ay*by - az*bz,
        aw*bx + ax*bw + ay*bz - az*by,
        aw*by - ax*bz + ay*bw + az*bx,
        aw*bz + ax*by - ay*bx + az*bw,
    ])
    return quat_normalize(product)


def quat_from_euler_xyz_degrees(degrees) -> np.ndarray:
    """Build a quaternion from XYZ Euler angles expressed in degrees."""
    x, y, z = np.radians(vec3(degrees)) * 0.5
    qx = np.array([math.cos(x), math.sin(x), 0.0, 0.0])
    qy = np.array([math.cos(y), 0.0, math.sin(y), 0.0])
    qz = np.array([math.cos(z), 0.0, 0.0, math.sin(z)])
    return quat_multiply(quat_multiply(qx, qy), qz)


def quat_rotate(q, vector) -> np.ndarray:
    """Rotate a 3D vector by a unit quaternion."""
    w, xyz = quat_normalize(q)[0], quat_normalize(q)[1:]
    v = vec3(vector)
    t = 2.0 * np.cross(xyz, v)
    return v + w * t + np.cross(xyz, t)


def quat_slerp(a, b, t: float) -> np.ndarray:
    """Shortest-path spherical interpolation between two rotations."""
    qa, qb = quat_normalize(a), quat_normalize(b)
    amount = float(t)
    if not math.isfinite(amount):
        raise ValueError("Interpolation amount must be finite")
    amount = float(np.clip(amount, 0.0, 1.0))
    dot = float(np.dot(qa, qb))
    if dot < 0.0:
        qb, dot = -qb, -dot
    dot = float(np.clip(dot, -1.0, 1.0))
    if dot > 0.9995:
        return quat_normalize(qa + amount * (qb - qa))
    theta_0 = math.acos(dot)
    sin_theta_0 = math.sin(theta_0)
    theta = theta_0 * amount
    return quat_normalize(
        (math.sin(theta_0 - theta) / sin_theta_0) * qa
        + (math.sin(theta) / sin_theta_0) * qb
    )


def clamp_euler_degrees(euler, limits) -> np.ndarray:
    """Clamp XYZ Euler components against a (3,2) min/max degree array."""
    angles = vec3(euler)
    bounds = np.asarray(limits, dtype=float)
    if bounds.shape != (3, 2) or not np.isfinite(bounds).all():
        raise ValueError("limits must be a finite array with shape (3,2)")
    if np.any(bounds[:, 0] > bounds[:, 1]):
        raise ValueError("Each lower rotation limit must be <= its upper limit")
    return np.clip(angles, bounds[:, 0], bounds[:, 1])
