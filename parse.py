"""
This module is intended for parsing CSV files from speedhive.mylabs.com.
They post a CSV file per team per race day.

The CSV file is assumed to be formatted where the first line is
the column header, and the rest is lap timeing data following the
order of the column headings.
Instead of hardcoding the headings, we want to parse them and use them
as the dictionary keys.
Should look something like:
"Lap","Pos","Lap Time","Diff to Last Lap","Diff to Best Lap","Gap in Front","Diff to P1","Speed"
"1","18","2:52.343","0.000","51.861","32.297","3:13.111","52.221 mi/h"
"""

import sys
import csv

def parse(csv_filename):
    """
    Parse the provided CSV file and return a dictionary.
    The first line in the file should be the column headings.
    """
    print("Filename: ", csv_filename)
    # Open read-only, text-mode, UTF-8 encoding
    with open(csv_filename, mode='rt', encoding='utf-8') as csv_file:
        reader = csv.DictReader(csv_file)
        for entry in reader:
            print(entry)
        csv_file.close()

def main():
    """Parse the provided CSV file.  If none provided, print the help."""
    # argv[0] is the program name, and should always be provided (ie. len >= 1)
    if len(sys.argv) < 2:
        print("Missing argument. Please provide a CSV file to parse.")
        print(f"Usage: {sys.argv[0]} <csv_filename>")
    else:
        print(f"sys.argv: {sys.argv}") # debug
        parse(sys.argv[1])

if __name__=="__main__":
    main()
