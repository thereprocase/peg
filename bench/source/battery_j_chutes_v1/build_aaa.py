"""Build the AAA J-chute magazine: freecadcmd build_aaa.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from holder_common import aaa_params, run_build

run_build(aaa_params())
