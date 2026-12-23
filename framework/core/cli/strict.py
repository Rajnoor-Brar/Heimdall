"""The parser each command is made with (round 67.2): an option is given by its whole name. argparse takes any beginning
of one, so `prune --ye` deleted where the console, which knows only whole names, had asked for a plan."""

from __future__ import annotations

import argparse


class Parser(argparse.ArgumentParser):
    """Its sub-parsers are made with it too."""
    def __init__(self, *args, allow_abbrev: bool = False, **kwargs):
        super().__init__(*args, allow_abbrev=allow_abbrev, **kwargs)
