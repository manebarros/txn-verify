#!/usr/bin/env python3
"""Compiler from While language to 3-address code."""

import sys
import argparse

from languages.while_lang import parse_while_file, parse_while_program
from languages.three_addr import string_of_listing
from compiler.while_to_3addr import compile_while_to_3addr

def main():
    parser = argparse.ArgumentParser(description='Compile While programs to 3-address code')
    parser.add_argument('file', nargs='?', help='While program file (default: stdin)')
    parser.add_argument('-v', '--verbose', action='store_true', help='Show compilation details')
    
    args = parser.parse_args()
    
    try:
        if args.file:
            while_ast = parse_while_file(args.file)
        else:
            # Read from stdin
            text = sys.stdin.read()
            while_ast = parse_while_program(text)
        
        if args.verbose:
            print(f"Parsed While AST: {while_ast}")
            print()
        
        # Compile to 3-address code
        listing = compile_while_to_3addr(while_ast)
        
        if args.verbose:
            print("Generated 3-address code:")
        
        # Print the listing
        print(string_of_listing(listing))
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()