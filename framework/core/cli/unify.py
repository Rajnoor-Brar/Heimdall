"""`heimdall unify SITE A/E/R [--as A/E/R]` (rank 9, round 64 P10b): a fetched Run copied into this work dir's records,
under its next number (`utilities.fetched`)."""

from __future__ import annotations

import argparse

from core.cli.strict import Parser


def parser() -> argparse.ArgumentParser:
    out = Parser(prog="heimdall unify", description="a fetched Run copied into this work dir's records, "
                                                                     "under its next number")
    out.add_argument("site", help="a site whose Runs retrieve fetched into sites/<site>/")
    out.add_argument("run", metavar="AER", help="the fetched Run, <A>/<E>/<R>")
    out.add_argument("--as", dest="as_", metavar="AER", help="the Run it becomes here (default: its next number)")
    return out


def main(argv: list[str]) -> int:
    from utilities.fetched import fetched
    args = parser().parse_args(argv)
    fetched.unify(args.site, args.run, args.as_)
    return 0
