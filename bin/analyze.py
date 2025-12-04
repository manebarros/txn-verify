#!/usr/bin/env python3
"""Dataflow analysis tool for 3-address code programs."""

import sys
import argparse

from languages.three_addr import parse_three_addr_file, parse_three_addr_program
from analysis.cfg import build_cfg
from analysis.sign_analysis import SignAnalysis
from analysis.inter_sign_analysis import InterSignAnalysis


def main():
    parser = argparse.ArgumentParser(
        description="Run dataflow analysis on 3-address code"
    )
    parser.add_argument("file", nargs="?", help="3-address code file (default: stdin)")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Show CFG information"
    )

    # Analysis type flags
    analysis_group = parser.add_mutually_exclusive_group(required=False)
    analysis_group.add_argument(
        "--sign", action="store_true", help="Run sign analysis (default)"
    )

    # Interprocedural analysis flags
    analysis_group.add_argument(
        "--interprocedural-sign",
        action="store_true",
        help="Run interprocedural sign analysis",
    )

    args = parser.parse_args()

    try:
        if args.file:
            program = parse_three_addr_file(args.file)
        else:
            # Read from stdin
            text = sys.stdin.read()

            program = parse_three_addr_program(text)

        # Check if we need interprocedural analysis
        if args.interprocedural_sign:
            # Interprocedural analysis on full program
            if args.verbose:
                from analysis.cfg import build_call_graph, string_of_call_graph

                call_graph = build_call_graph(program)
                print("Call Graph:")
                print(string_of_call_graph(call_graph))
                print()

            # Create appropriate interprocedural analysis instance
            if args.interprocedural_sign:
                analysis = InterSignAnalysis(program)
                print("Running Interprocedural Sign Analysis:")

            # Run interprocedural analysis
            analysis.analyze_program()
            summaries = analysis.results

            # Report statistics and results
            analysis.report_statistics()
            analysis.report_warnings(summaries)

        else:
            # Intraprocedural analysis on main function only
            if "main" not in program:
                raise ValueError("Program must have a 'main' function")
            listing = program["main"]

            # Build CFG
            cfg = build_cfg(listing)

            if args.verbose:
                from analysis.cfg import string_of_cfg

                print("CFG:")
                print(string_of_cfg(cfg))
                print()

            # Create appropriate analysis instance
            if args.sign:
                analysis = SignAnalysis()
                print("Running Sign Analysis:")
            else:
                raise ValueError("No analysis type specified")

            # Run dataflow analysis
            results = analysis.run_analysis(cfg)

            # Process results for analysis-specific feedback
            analysis.process_results(cfg, results)

    except Exception as e:
        import traceback

        print(f"Error: {e}", file=sys.stderr)
        print("\nFull traceback:", file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
