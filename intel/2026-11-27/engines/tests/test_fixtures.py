"""Reproducibility test: every argument-free run must work from a clean clone.

The failure this guards against is the one the first bundle shipped — engines that only ran because the
author still had capture files in the working directory.
"""
import pathlib
import subprocess
import sys

ENGINES = pathlib.Path(__file__).resolve().parent.parent


def run(*args, timeout=120):
    return subprocess.run([sys.executable, *args], cwd=ENGINES, capture_output=True, text=True,
                          timeout=timeout)


def test_fixtures_present():
    for name in ("czr_tab.json", "covers.json"):
        assert (ENGINES / "fixtures" / name).is_file(), name


def test_hunt_runs_from_fixtures_with_no_arguments():
    p = run("hunt.py", "--min-edge", "0.03")
    assert p.returncode == 0, p.stderr[-2000:]
    assert "prices behind the exchange ladder" in p.stdout
    assert len(p.stdout.splitlines()) > 3


def test_hunt_accepts_explicit_paths():
    p = run("hunt.py", "--book", "fixtures/czr_tab.json", "--covers", "fixtures/covers.json")
    assert p.returncode == 0, p.stderr[-2000:]
    assert "prices behind the exchange ladder" in p.stdout


def test_hunt_exit_zero_on_tight_board():
    """A high threshold must yield a clean empty result, not a traceback."""
    p = run("hunt.py", "--min-edge", "0.50")
    assert p.returncode == 0, p.stderr[-2000:]
    assert "at or above" in p.stdout


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  ", name)
