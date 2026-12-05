#!/usr/bin/env xonsh
import sys

from pathlib import Path

def test(arg):
    project_dir = Path(__file__).resolve().parents[0]
    tests_dir = project_dir / "tests"

    l_cand_name = "test_" + Path(a).stem + Path(a).suffix
    r_cand_name = Path(a).stem + "_test" + Path(a).suffix

    l_cand_path = Path(a).parents[0] / l_cand_name
    r_cand_path = Path(a).parents[0] / r_cand_name

    if (p := tests_dir / l_cand_path).is_file():
        return ![xpython -m pytest -s @(p)]
    elif (p := tests_dir / r_cand_path).is_file():
        return ![xpython -m pytest -s @(p)]


if __name__ == "__main__":
    if len(sys.argv) == 1:
        sys.exit(0)
    for a in sys.argv[1:]:
        result = None
        result = test(a)
        if result is not None and result.rtn != 0:
            sys.exit(result.rtn)


# vim: ft=python
