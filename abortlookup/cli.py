"""Command line: explain one abort."""
import argparse
import sys

from .decode import explain, parse


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="abortlookup",
        description="Decode an Aptos Move abort into the framework error it names.",
    )
    parser.add_argument("abort", help='for example "Move abort in 0x1::coin: 0x10006"')
    args = parser.parse_args(argv)

    try:
        abort = parse(args.abort)
    except ValueError as problem:
        print(problem, file=sys.stderr)
        return 2

    explanation = explain(abort)
    print(explanation.render())
    return 0 if explanation.found else 1


if __name__ == "__main__":
    sys.exit(main())
