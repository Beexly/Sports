import sys
sys.path.insert(0, '.')
from grok_eq_copulacpts_nonconformity import copulacpts_nonconformity

def test_finite():
    assert copulacpts_nonconformity(1.0, 2.0) == 1.0
    assert copulacpts_nonconformity(0, 0) == 0.0
    assert copulacpts_nonconformity(5.5, 3.0) == 2.5

def test_nonfinite():
    assert copulacpts_nonconformity(float('nan'), 1.0) is None
    assert copulacpts_nonconformity(1.0, float('inf')) is None

def test_nonnumeric():
    assert copulacpts_nonconformity('a', 1) is None
    assert copulacpts_nonconformity(None, 1.0) is None
    assert copulacpts_nonconformity([1], 1.0) is None

if __name__ == '__main__':
    test_finite()
    test_nonfinite()
    test_nonnumeric()
    print('all tests passed')
