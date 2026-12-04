"""Build the AA J-chute magazine: freecadcmd build_aa.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from holder_common import aa_params, run_build

run_build(aa_params())
