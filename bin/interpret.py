#!/usr/bin/env python3
"""3-address code interpreter."""

import sys
import argparse

from languages.three_addr import parse_three_addr_file, parse_three_addr_program
from interpreters.three_addr_interp import ThreeAddrInterpreter

def main():
    parser = argparse.ArgumentParser(description='Interpret 3-address code programs')
    parser.add_argument('file', nargs='?', help='3-address code file (default: stdin)')
    parser.add_argument('-v', '--verbose', action='store_true', help='Show execution trace')
    
    args = parser.parse_args()
    
    try:
        if args.file:
            program = parse_three_addr_file(args.file)
        else:
            # Read from stdin
            text = sys.stdin.read()
            program = parse_three_addr_program(text)

        # Create interpreter and run
        interpreter = ThreeAddrInterpreter(program, verbose=args.verbose)
        interpreter.run()
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()