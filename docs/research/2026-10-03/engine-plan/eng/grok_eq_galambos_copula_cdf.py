"""Guarded Galambos copula CDF from printed equation in arXiv:2209.05795v1 Appendix A.8.
Returns None on invalid inputs."""
import math

def galambos_copula_cdf(u, v, alpha):
    if not isinstance(u, (int, float)) or not isinstance(v, (int, float)) or not isinstance(alpha, (int, float)):
        return None
    if not (0 < u < 1 and 0 < v < 1 and alpha > 0):
        return None
    try:
        x = -math.log(u)
        y = -math.log(v)
        inner = (x ** (-alpha) + y ** (-alpha)) ** (-1 / alpha)
        return math.exp(-x - y + inner)
    except (ValueError, OverflowError, ZeroDivisionError):
        return None
