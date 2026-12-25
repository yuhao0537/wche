from __future__ import annotations
import math
import numpy as np

_EPS = 1e-9

def vec3(value=(0.0, 0.0, 0.0)) -> np.ndarray:
    a = np.asarray(value, dtype=float)
    if a.shape != (3,):
        raise ValueError("Expected a 3D vector")
    return a

def quat_identity() -> np.ndarray:
    return np.array([1.0, 0.0, 0.0, 0.0], dtype=float)

def quat_normalize(q) -> np.ndarray:
    q = np.asarray(q, dtype=float)
    if q.shape != (4,):
        raise ValueError("Quaternion must be (w,x,y,z)")
    n = np.linalg.norm(q)
    if n < _EPS:
        raise ValueError("Zero-length quaternion")
    return q / n

def quat_multiply(a, b) -> np.ndarray:
    aw, ax, ay, az = quat_normalize(a)
    bw, bx, by, bz = quat_normalize(b)
    return quat_normalize(np.array([
        aw*bw-ax*bx-ay*by-az*bz,
        aw*bx+ax*bw+ay*bz-az*by,
        aw*by-ax*bz+ay*bw+az*bx,
        aw*bz+ax*by-ay*bx+az*bw,
    ]))

def quat_from_euler_xyz_degrees(degrees) -> np.ndarray:
    x, y, z = np.radians(vec3(degrees)) * 0.5
    qx = np.array([math.cos(x), math.sin(x), 0, 0])
    qy = np.array([math.cos(y), 0, math.sin(y), 0])
    qz = np.array([math.cos(z), 0, 0, math.sin(z)])
    return quat_multiply(quat_multiply(qx, qy), qz)

def quat_rotate(q, v) -> np.ndarray:
    q = quat_normalize(q)
    v = vec3(v)
    t = 2.0 * np.cross(q[1:], v)
    return v + q[0] * t + np.cross(q[1:], t)

def quat_slerp(a, b, t: float) -> np.ndarray:
    qa, qb = quat_normalize(a), quat_normalize(b)
    t = float(np.clip(t, 0.0, 1.0))
    dot = float(np.dot(qa, qb))
    if dot < 0:
        qb, dot = -qb, -dot
    if dot > 0.9995:
        return quat_normalize(qa + t * (qb - qa))
    theta0 = math.acos(float(np.clip(dot, -1, 1)))
    theta = theta0 * t
    return (math.sin(theta0-theta)/math.sin(theta0))*qa + (math.sin(theta)/math.sin(theta0))*qb

def clamp_euler_degrees(euler, limits):
    e = vec3(euler)
    lim = np.asarray(limits, dtype=float)
    if lim.shape != (3, 2):
        raise ValueError("limits must have shape (3,2)")
    return np.clip(e, lim[:, 0], lim[:, 1])
