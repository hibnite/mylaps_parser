"""
Unit tests for Lap class functionality.
"""

import datetime   # needed for test_lap_repr
from datetime import timedelta
import copy
from mylaps_parser.lap import Lap

def test_lap_parse_time():
    """
    Test the Lap.parse_time() method to ensure that it can convert various
    string formats: with and without sign, optional hours and minutes,
    leading and trailing whitespace and quotations.
    """
    print("test_lap_parse_time:")
    assert(Lap.parse_time('-0000')          == timedelta(hours =  0,
                                                         minutes =  0,
                                                         seconds =  0,
                                                         microseconds = 0))
    assert(Lap.parse_time(' 56.022')        == timedelta(hours =  0,
                                                         minutes =  0,
                                                         seconds = 56,
                                                         microseconds = 22000))
    assert(Lap.parse_time('56.022')         == timedelta(hours =  0,
                                                         minutes =  0,
                                                         seconds = 56,
                                                         microseconds = 22000))
    assert(Lap.parse_time('1:56.022')       == timedelta(hours =  0,
                                                         minutes =  1,
                                                         seconds = 56,
                                                         microseconds = 22000))
    assert(Lap.parse_time('  "1:56.022"')   == timedelta(hours =  0,
                                                         minutes =  1,
                                                         seconds = 56,
                                                         microseconds = 22000))
    assert(Lap.parse_time('15:12.001')      == timedelta(hours =  0,
                                                         minutes = 15,
                                                         seconds = 12,
                                                         microseconds = 1000))
    assert(Lap.parse_time('2:12:57.122')    == timedelta(hours =  2,
                                                         minutes = 12,
                                                         seconds = 57,
                                                         microseconds = 122000))
    assert(Lap.parse_time('02:12:57.122')   == timedelta(hours =  2,
                                                         minutes = 12,
                                                         seconds = 57,
                                                         microseconds = 122000))
    assert(Lap.parse_time('23:12:57.122')   == timedelta(hours = 23,
                                                         minutes = 12,
                                                         seconds = 57,
                                                         microseconds = 122000))
    print("Done.  Success!")

def test_lap_operations():
    """
    Test the various Lap operators: +, -, <, <=, >, >=, ==
    Keep in mind, the difference between a Lap instance and a timdelta
    returns from Lap.parse_time().  In general, if a timedelta is used,
    the operator is expected to operate on the Lap.time.
    """
    print("test_lap_operations:")
    first_lap = Lap(1, Lap.parse_time('2:30.1'), Lap.parse_time('-'))
    other_lap = Lap(30, Lap.parse_time('3:30.2'), Lap.parse_time('2:00.0'))

    assert first_lap < other_lap
    assert first_lap < other_lap.time
    assert first_lap != other_lap
    assert first_lap != other_lap.time
    assert other_lap >= first_lap
    assert first_lap == Lap.parse_time('2:30.1')
    # This will test the equals operator too; checks all fields
    assert(other_lap - first_lap == Lap(lap_number = 29,
                                        lap_time = Lap.parse_time('1:00.1'),
                                        diff_to_last = Lap.parse_time('2:00.0')))
    assert(copy.deepcopy(first_lap) + Lap.parse_time('2:00.0') == Lap.parse_time('4:30.1'))
    print("Done.  Success!")

def test_lap_repr():
    """
    Test to ensure one can construct an identical Lap object using its repr().
    """
    print(f"test_lap_repr: (requires {datetime.timedelta})")
    sample_lap = Lap(5, Lap.parse_time('2:34.567'), Lap.parse_time('-'))
    print(f"Sample lap: {sample_lap}, repr(): {repr(sample_lap)}")
    # pylint: disable=eval-used
    reconstructed = eval(repr(sample_lap))
    print(f"reconstructed: {reconstructed}, repr(): {repr(reconstructed)}")
    assert reconstructed == sample_lap, "Lap constructed from repr() should match."
