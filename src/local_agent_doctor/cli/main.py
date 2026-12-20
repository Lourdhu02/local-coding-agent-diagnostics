import argparse
import sys
from collections.abc import Sequence

from local_agent_doctor import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="local-agent-doctor")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    build_parser().parse_args(argv)
    return 0


def entry() -> None:
    sys.exit(main(sys.argv[1:]))
