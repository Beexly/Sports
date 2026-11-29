import sys
sys.path.insert(0, '.')
from grok_eq_meyer_mahalanobis_score import meyer_mahalanobis_score
import math

def test_finite():
    # Identity, mean 0, residual [3,4] -> 25
    cov = [[1.0, 0.0], [0.0, 1.0]]
    assert meyer_mahalanobis_score([3.0, 4.0], [0.0, 0.0], cov) == 25.0
    assert meyer_mahalanobis_score([1.0], [0.0], [[1.0]]) == 1.0

def test_nonfinite():
    cov = [[1.0, 0.0], [0.0, 1.0]]
    assert meyer_mahalanobis_score([float('nan'), 1.0], [0,0], cov) is None
    assert meyer_mahalanobis_score([1.0, 1.0], [0,0], [[float('inf'), 0], [0, 1]]) is None

def test_shape_mismatch():
    assert meyer_mahalanobis_score([1.0, 2.0], [0], [[1.0]]) is None
    assert meyer_mahalanobis_score([], [], []) is None

def test_nonnumeric():
    assert meyer_mahalanobis_score(['a'], [0], [[1]]) is None
    assert meyer_mahalanobis_score(None, [0], [[1]]) is None

if __name__ == '__main__':
    test_finite()
    test_nonfinite()
    test_shape_mismatch()
    test_nonnumeric()
    print('all tests passed')
