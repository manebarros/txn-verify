import argparse
import time
from pathlib import Path

from analysis.cfg import build_cfgs
from isolde.better_synthesize import Scope, get_level
from isolde.cegis import synthesize
from isolde.check import serializability
from isolde.symbolic_execution import build_all_templates
from languages.three_txn_addr import parse_three_addr_file


def parse_args():
    parser = argparse.ArgumentParser(description="Run the isolation-level analyzer.")

    parser.add_argument(
        "isolation_level",
        choices=["ra", "cc", "pc", "psi", "si"],
        help="Isolation level to use",
    )

    parser.add_argument("file", type=Path, help="Path to the input file")

    # Optional arguments
    parser.add_argument(
        "--transactions",
        "-t",
        type=int,
        default=3,
        help="Number of transactions to consider",
    )

    parser.add_argument(
        "--objects", "-o", type=int, default=3, help="Number of objects to consider"
    )

    return parser.parse_args()


def main():
    args = parse_args()

    level = args.isolation_level
    scope = Scope(args.transactions, list(range(args.objects)))
    program = parse_three_addr_file(args.file)
    cfgs = build_cfgs(program)
    all_templates = build_all_templates(cfgs)

    start = time.perf_counter()

    sol = synthesize(
        scope,
        all_templates,
        get_level(level),
        (get_level("ser"), serializability),
    )

    end = time.perf_counter()
    elapsed = end - start

    if sol == None:
        print("UNSAT")
    else:
        vars, model = sol
        print("Non-serializable history:")
        vars.print_execution(scope, all_templates, model)
    print(f"\nElapsed time: {elapsed:.3f} seconds.")


if __name__ == "__main__":
    main()
