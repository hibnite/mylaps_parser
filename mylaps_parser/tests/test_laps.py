"""
Unit tests for Laps class functionality (which is a collection of Lap objects).
"""

import os
from datetime import timedelta
from mylaps_parser.laps import Laps

SAMPLE_FILES_DIR =  os.path.join(
                        os.path.dirname(os.path.realpath(__file__)),
                        'sample_files',
                    )

def test_stint_guessing():
    """
    Test the Laps.guess_stints() method using sample CSV file(s) from
    actual races.
    """
    print("test_stint_guessing:")
    # In the Brainerd race, we had 5 drivers.
    # Driver #1 had an extra pit stop, about 1 hour in, to check body bushings
    # because of an excessive popping noise under cornering.
    # Driver #4 came in early because wasn't feeling well.
    #
    # There were pit stops at laps: 23, 35, 66, 96, 117, end-of-race
    #                                \  /    |   |   |     |
    #                     Lap count:  35,   31, 30,  21,  42
    #
    # The guessing algorithm is expected to combine the first pit stop, because
    # it wasn't a driver change, and not be fooled by the early pit stop.
    expected_stints = [ 35, 66, 96, 117 ]
    filename = os.path.join(SAMPLE_FILES_DIR,
                            "luckydog_brainerd_07-23-2022_cutlass.csv")
    stints = Laps.from_csv_file(filename).guess_stints(timedelta(minutes = 2))
    for guess, expected in zip(stints, expected_stints):
        #print(f"guess: {guess.laps[-1].number}, expected: {expected}")
        assert guess.laps[-1].number == expected
    print("Done.  Success!")

def test_csv_no_quotes():
    """
    Test the Laps.guess_stints() method using sample CSV file(s) from
    actual races; newer CSV files don't have double-quotes around everything.

    This was crashing, not because of the missing quotes, but because there
    are actually 3 non-text bytes at the beginning of the file. Hex values:
    `EF BB BF`, which is the UTF-8 BOM (Byte Order Mark).
    """
    print("test_csv_no_quotes:")
    # In the Road America race, we only made 8 laps and got rearended, which
    # ended our race early.
    expected_stints = [ 8 ]
    filename = os.path.join(SAMPLE_FILES_DIR,
                            "lemons_roadamerica_09-07-2024_cutlass.csv")
    stints = Laps.from_csv_file(filename).guess_stints(timedelta(minutes = 2))
    for guess, expected in zip(stints, expected_stints):
        #print(f"guess: {guess.laps[-1].number}, expected: {expected}")
        assert guess.laps[-1].number == expected
    print("Done.  Success!")
