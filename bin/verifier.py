import argparse
from pathlib import Path

from analysis.cfg import build_cfgs
from isolde.cegis import synthesize
from isolde.check import serializability
from isolde.synthesize import Scope, get_level
from isolde.templates import build_templates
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
    program = parse_three_addr_file(args.file)
    cfgs = build_cfgs(program)
    all_templates = []
    for txn in cfgs:
        txn_templates = build_templates(txn, *cfgs[txn])
        all_templates.extend(txn_templates)

    sol = synthesize(
        Scope(args.transactions, list(range(args.objects))),
        all_templates,
        get_level(level),
        (get_level("ser"), serializability),
    )

    if sol == None:
        print("UNSAT")
    else:
        history, _ = sol
        print("Non-serializable history:")
        print(history)


if __name__ == "__main__":
    main()
