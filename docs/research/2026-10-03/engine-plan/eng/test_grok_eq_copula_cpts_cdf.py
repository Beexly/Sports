from grok_eq_copula_cpts_cdf import copula_cpts_cdf

def test_fail_closed():
    assert copula_cpts_cdf([-0.1]) is None
    assert copula_cpts_cdf([1.1]) is None

def test_product():
    assert abs(copula_cpts_cdf([0.5, 0.5]) - 0.25) < 1e-9
    assert abs(copula_cpts_cdf([1.0, 1.0, 1.0]) - 1.0) < 1e-9

if __name__ == "__main__":
    test_fail_closed()
    test_product()
    print("5 tests passed")
