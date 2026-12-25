import numpy as np
import pytest

from aigirl3d.math3d import (
    quat_from_euler_xyz_degrees,
    quat_identity,
    quat_multiply,
    quat_normalize,
    quat_rotate,
    quat_slerp,
)


def test_identity_rotation_leaves_vector_unchanged():
    assert np.allclose(quat_rotate(quat_identity(), [1, 2, 3]), [1, 2, 3])


def test_quaternion_normalization():
    assert np.allclose(quat_normalize([2, 0, 0, 0]), [1, 0, 0, 0])


def test_quaternion_product_is_unit_length():
    a = quat_from_euler_xyz_degrees([20, 30, 40])
    b = quat_from_euler_xyz_degrees([-10, 15, 5])
    assert np.isclose(np.linalg.norm(quat_multiply(a, b)), 1.0)


def test_slerp_endpoints():
    a = quat_identity()
    b = quat_from_euler_xyz_degrees([0, 90, 0])
    assert np.allclose(quat_slerp(a, b, 0), a)
    assert np.allclose(quat_slerp(a, b, 1), b)


def test_slerp_midpoint_is_normalized():
    a = quat_identity()
    b = quat_from_euler_xyz_degrees([0, 90, 0])
    assert np.isclose(np.linalg.norm(quat_slerp(a, b, 0.5)), 1.0)


def test_invalid_vector_and_quaternion_rejected():
    with pytest.raises(ValueError):
        quat_rotate(quat_identity(), [1, 2])
    with pytest.raises(ValueError):
        quat_normalize([0, 0, 0, 0])
