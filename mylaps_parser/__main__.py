#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
This module is intended for parsing CSV files from speedhive.mylabs.com.
They post a CSV file per team per race.  For most race series, each day
is timed as a separate race.  However, Lemons always times it as one race.
"""

import sys
from mylaps_parser.laps import Laps


# What kind of calculations do we want to do?
# 1. We need to try to split everything into "stints"
#    I guess part of that could be manual... how many drivers are there?
#    Ideally, we'd be able to determine that automatically.
#    What would such an algorithm look like?
#
#    Take the average of all the laps, and then the std. deviation.
#    if the time is outside average +/- std. deviation, then it is a pit stop.
#
#    Maybe a simpler algorithm... would be to look at "Diff to Last Lap".
#    But what's the threshold there?  2 minutes?
#    Even with just a driver change, it might take 2 minutes, right?
#    Have to balance black flag laps... if you spun the car, then the lap
#    will probably be quite a bit longer than the last.
#
#    Then, there's no guarantee that there was a driver change... let's say
#    the driver has to be in the car for at least an hour.
#    This means that if a driver gets a black flag (or comes in for any reason)
#    and then goes back out, we'll flag it as another driver.
#
#    TODO: What if we look at the slow laps (ie. > 2 min diff to last lap), and
#          we consider it a pit if there isn't another stop in the next hour?
#          I guess... there's really no way to tell.
#          I mean, it could be a new driver that went out, and had to pit again
#          you know?  Like maybe they needed their steering wheel adjusted...
#
# Okay, another idea.
# Unfortunately, this requires repetition, but who cares...
# In fact, this could be part of a DriverList class or something.
# Take an average of the time-between-slow-laps.
#
# Once we have laps organized per-stint, we can then do per-stint analytics:
# - average lap time (excluding pit lap(s))
# - time in car
# - fastest lap (# and time)
# - number of laps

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
