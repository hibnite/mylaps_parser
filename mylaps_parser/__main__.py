#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
This module is intended for parsing CSV files from speedhive.mylaps.com.
They post a CSV file per team per race.  For most race series, each day
is timed as a separate race.  However, Lemons always times it as one race.
"""

import sys
from mylaps_parser.laps import Laps

def main():
    """Parse the provided CSV file.  If none provided, print the help."""
    # TODO consider using argparse
    # argv[0] is the program name, and should always be provided (ie. len >= 1)
    if len(sys.argv) < 2:
        print("Missing argument. Please provide a CSV file to parse.")
        print(f"Usage: {sys.argv[0]} <csv_filename>")
    else:
        print(f"sys.argv: {sys.argv}") # debug
        print(f"Driver Analysis: {Laps.from_csv_file(sys.argv[1]).guess_stints()}")

if __name__=="__main__":
    main()
