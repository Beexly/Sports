"""Guarded Sklar joint CDF from Pearson et al. arXiv:2607.25020 eq (1).

F(x1,...,xd) = C(F1(x1), ..., Fd(xd))

Fails closed on invalid inputs.
"""

from typing import Callable, Sequence, List

def grok_eq_dvine_sklar(
    marginal_cdfs: Sequence[Callable[[float], float]],
    copula_cdf: Callable[[Sequence[float]], float],
) -> Callable[[Sequence[float]], float]:
    """Return a joint CDF that fails closed on bad inputs."""
    if not callable(copula_cdf):
        raise ValueError("copula_cdf must be callable")
    if not marginal_cdfs or not all(callable(f) for f in marginal_cdfs):
        raise ValueError("all marginal_cdfs must be non-empty sequence of callables")

    def joint(xs: Sequence[float]) -> float:
        if len(xs) != len(marginal_cdfs):
            raise ValueError("dimension mismatch: xs length != number of marginals")
        us: List[float] = []
        for f, x in zip(marginal_cdfs, xs):
            u = f(x)
            if not (0.0 <= u <= 1.0):
                raise ValueError("marginal CDF returned value outside [0,1]")
            us.append(u)
        c = copula_cdf(us)
        if not (0.0 <= c <= 1.0):
            raise ValueError("copula CDF returned value outside [0,1]")
        return c

    return joint
