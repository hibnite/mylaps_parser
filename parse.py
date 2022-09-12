"""
This module is intended for parsing CSV files from speedhive.mylabs.com.
They post a CSV file per team per race.  For most race series, each day
is timed as a separate race.  However, Lemons always times it as one race.
"""

from functools import total_ordering
import sys
import csv
import re
from datetime import datetime,timedelta
from statistics import mean,stdev
import copy # for tests

@total_ordering
class Lap:
    """
    @brief Convenient container for tracking data about a lap.

    Attributes:
        number       : int
            The absolute lap number/count.
        time         : timedelta
            The time the lap took to complete.
        diff_to_last : timedelta
            The time difference between this lap and the previous lap.
    """

    def __init__(self, lap_number: int, lap_time: timedelta, diff_to_last: timedelta):
        """
        @brief Initialize the new Lap instance.

        @param[in] lap_number: int
            The absolute lap number or lap count.
        @param[in] lap_time: datetime.timedelta
            The time the lap took to complete, represented by a timedelta.
        @param[in] diff_to_last: datetime.timedelta
            The time difference between this lap time and the previous lap.
        """
        self._number = lap_number
        self._time = lap_time
        self._diff_to_last = diff_to_last

    # Read-only field accessors
    @property
    def number(self):
        """Lap number"""
        return self._number

    @property
    def time(self):
        """Lap time"""
        return self._time

    @property
    def diff_to_last(self):
        """Time difference to previous lap"""
        return self._diff_to_last

    def __str__(self):
        """
        @return a human-readable string containing lap time and number.
        """
        return f"{self.time}, #{self.number}"

    def __repr__(self):
        """
        @return a string containing a printable representation of this object.
        """
        return f"Lap #{self.number}, Time: {self.time}, Diff-to-Last: {self.diff_to_last}"

    def __sub__(self, other):
        """
        @return this lap minus the other lap, all fields
        @return this lap's 'time' and 'time to previous' minus the provided time
        """
        if isinstance(other, Lap):
            return Lap(self.number - other.number,
                       self.time - other.time,
                       self.diff_to_last - other.diff_to_last)

        return Lap(self.number, self.time - other, self.diff_to_last - other)

    def __add__(self, other):
        """
        @return this lap plus the other lap, all fields
        @return this lap's 'time' and 'time to previous' plus the provided time
        """
        if isinstance(other, Lap):
            return Lap(self.number + other.number,
                       self.time + other.time,
                       self.diff_to_last + other.diff_to_last)

        return Lap(self.number, self.time + other, self.diff_to_last + other)

    def __lt__(self, other):
        """@return true if this Lap's time is less than the provided lap time"""
        if isinstance(other, Lap):
            return self.time < other.time

        return self.time < other

    def __eq__(self, other):
        """
        @return True if this Lap equals the provided Lap, all fields
        @return True if this Lap's time equals the provided time
        """
        if isinstance(other, Lap):
            return (self.number == other.number and
                    self.time == other.time and
                    self.diff_to_last == other.diff_to_last)

        return self.time == other

    @classmethod
    def from_dictionary(cls, entry):
        """
        @brief Create a Lap from a dictionary entry (parsed from a CSV file)

        Requires the dictionary entry to contain the following key/value pairs:
            'Lap'              -> str   (ex. "12")
            'Lap Time'         -> str   (ex. "2:15.123" or "10:04:05.026")
            'Diff to Last Lap' -> str   (ex. "0.000" or "-" or "3:15.943")

        The corresponding string values will be converted to data formats
        required by the Lap::__init__() method.
        """
        return cls(lap_number = int(entry['Lap']),
                   lap_time = cls.parse_time(entry['Lap Time']),
                   diff_to_last = cls.parse_time(entry['Diff to Last Lap']))

    @staticmethod
    def parse_time(lap_time: str) -> timedelta:
        """
        @brief Create a datetime.timedelta from a time string.

        Accepted formats:
            "HH:MM:SS.sss", where hours (HH) can be single or double digits.
            "MM:SS.sss", where minutes (MM) can be single or double digits.
            "SS.sss", where seconds (SS) can be single or double digits.

        @param lap_time: str
            Lap time string formats "HH:MM:SS.sss" and "MM:SS.sss"

        @return the corresponding datetime.timedelta;
                it will be 0 if the string format wasn't recognized.
        """
        # Do a little sanitation, remove leading/trailing whitespace and quotations.
        # Normally this isn't necessary, but manually putting whitespace in the
        # CSV to line up the columns for readability burned me.
        lap_time = lap_time.strip().strip('"')

        # datetime.strptime's %d is expecting microseconds (6 decimal places),
        # and it will choke with anything less (ex. 3 decimal places).
        #
        # Therefore, append zeroes until we get microseconds (6 decimal places).
        # The rfind returns -1 if not found, otherwise the array index.
        # The string length minus the index will give us the remaining length
        # INCLUDING the decimal place, hence <= 6.
        while 0 < (len(lap_time) - lap_time.rfind('.')) <= 6:
            lap_time += "0"

        # datetime.strptime doesn't support optional fields, so we need to
        # test the string first, and then choose the correct parsing format.
        # Regular expressions are handy, even if not the most efficient.

        #                            [H] H: M M: S S. s s s
        has_hours   = re.compile(r"""\d?\d:\d\d:\d\d.\d\d\d""")
        #                            [M] M: S S. s s s
        has_minutes = re.compile(r"""\d?\d:\d\d.\d\d\d""")
        #                            [S] S. s s s
        has_seconds = re.compile(r"""\d?\d.\d\d\d""")

        # DateTime defaults to January 1st 1900.
        # The 'lap_time' input isn't expected to have actual date information,
        # so the defaults will be used -- so make an empty datetime to make
        # it easy to convert to a timedelta.
        default_date = datetime.strptime('00:00:00', '%H:%M:%S')
        if re.match(has_hours, lap_time):
            return datetime.strptime(lap_time, '%H:%M:%S.%f') - default_date
        if re.match(has_minutes, lap_time):
            return datetime.strptime(lap_time, '%M:%S.%f') - default_date
        if re.match(has_seconds, lap_time):
            return datetime.strptime(lap_time, '%S.%f') - default_date

        #print("Pattern not recognized: ", lap_time)
        return timedelta()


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

class Stint:
    def __init__(self, stint_number = 1):
        self.number = stint_number
        self.laps = []
        self.fastest_lap = None
        self.slowest_lap = None # so we can discount pit lap

    def add_lap(self, lap: Lap):
        #print(f"Adding lap: {lap}")
        self.laps.append(lap)
        if self.fastest_lap is None or lap.time < self.fastest_lap.time:
            self.fastest_lap = lap
        if self.slowest_lap is None or lap.time > self.slowest_lap.time:
            self.slowest_lap = lap
        #print(self)

    def get_average(self, exclude_slowest_lap = False) -> timedelta:
        if exclude_slowest_lap and len(self.laps) > 1:
            less_slowest = (self.time_in_car() - self.slowest_lap.time).seconds
            return timedelta(seconds = (less_slowest / (len(self.laps) - 1)))

        return timedelta(seconds = self.time_in_car().seconds / len(self.laps))

    def time_in_car(self) -> timedelta:
        return sum([lap.time for lap in self.laps], timedelta())

    def __str__(self):
        if len(self.laps) == 0:
            return "No Laps"
        return f"""
            Stint #{self.number}, Laps: {len(self.laps)} ({self.laps[0].number}-{self.laps[-1].number})
                Total driving time: {self.time_in_car()}
                Fastest laptime: {self.fastest_lap}
                Slowest laptime: {self.slowest_lap}
                Average laptime: {self.get_average()}
                Average laptime: {self.get_average(True)}  (less slowest lap)"""

    def __repr__(self):
        return str(self)


class Laps(list):
    def __init_subclass__(cls) -> None:
        return super().__init_subclass__()

    def over_threshold(self, threshold: timedelta) -> list:
        return Laps([lap for lap in self if lap.diff_to_last > threshold])

    def total_time(self) -> timedelta:
        return sum([lap.time for lap in self], timedelta())

    def total_diff_time(self) -> timedelta:
        return sum([lap.diff_to_last for lap in self], timedelta())

    def average(self) -> Lap:
        # The lap_number will be the "average number of laps" between laps.
        # This is the same as the last lap number / entries
        return Lap(lap_number = self[-1].number / len(self),
                   lap_time = self.total_time() / len(self),
                   diff_to_last = self.total_diff_time() / len(self))

    def guess_stints(self, pit_threshold = timedelta(minutes = 2)) -> list:
        # First, find all the laps over the threshold (ie. pit laps).
        # These are the interesting points, because it is where a driver
        # change may have occurred (ie. new driving stint)
        pit_laps = self.over_threshold(pit_threshold)
        print(f"Found {len(pit_laps)} over {pit_threshold} diff-to-last-lap pit threshold")

        # However, what we really want to know, is how many laps did the
        # driver perform BETWEEN pit stops.  Be sure to include the last
        # stint in the race (ie. the laps after the last pit stop).
        laps_per_pit = []
        last_count = 0
        for lap in pit_laps:
            laps_per_pit.append(lap.number - last_count)
            last_count = lap.number
        laps_per_pit.append(len(self) - pit_laps[-1].number) # include end of race (ie. last stint)
        print(f"# of laps between pits: {laps_per_pit}")

        # If there's a stint that had less than the average number of laps,
        # see if it is still within the standard deviation when combined
        # with the next stint (if there is one):
        average_lap_count = mean(laps_per_pit)
        std_dev_lap_count = stdev(laps_per_pit, average_lap_count)
        lower_limit = average_lap_count - std_dev_lap_count
        upper_limit = average_lap_count + std_dev_lap_count
        #print(f"Average: {average_lap_count}, Std Dev: {std_dev_lap_count}")
        #print(f"Acceptable lap count range: {lower_limit}-{upper_limit}")

        #print(f"Before: {laps_per_pit}")
        for i, lap_count in enumerate(laps_per_pit):
            #print(f"i({i}), lap_count({lap_count})")
            if (lap_count < average_lap_count and i + 1 < len(laps_per_pit) and
                    lower_limit < lap_count + laps_per_pit[i+1] < upper_limit):
                print(f"Combining stint {i+1} and {i+2} makes {lap_count + laps_per_pit[i+1]} laps")
                laps_per_pit[i] += laps_per_pit[i+1]
                laps_per_pit.remove(laps_per_pit[i+1])
        #print(f"After: {laps_per_pit}")

        # Convert back to a list of absolute lap numbers.
        driver_change_laps = [ laps_per_pit[0] ]
        # Skip the last entry, since that's the last lap of the race.
        for lap_count in laps_per_pit[1:-1]:
            driver_change_laps.append(lap_count + driver_change_laps[-1])
        #print(f"Driver changes at laps: {driver_change_laps}")

        # Finally, return a list of Stints
        stints = []
        temp_stint = Stint(1)
        # After parsing the CSV file, all the data is still in string form.
        # Convert the lap numbers into integers and the time durations
        # (ex. "Lap Time" and "Diff to Last Lap") into timedeltas.
        for lap in self:
            temp_stint.add_lap(lap)
            if lap.number in driver_change_laps:
                print(f"Driver change assumed @ {lap}, driving time: {temp_stint.time_in_car()}")
                # This is a guess.  Likely Possibilities?
                #   1. Pit stop
                #   2. Black flag
                #   3. [unlikely] red flag
                # There's still room for error, but it's a good start.
                stints.append(temp_stint)
                #print(temp_stint)
                #print("Starting new driver stint...")
                temp_stint = Stint(temp_stint.number + 1)
        stints.append(temp_stint)
        #print(temp_stint)
        return stints

    @classmethod
    def from_csv_file(cls, csv_filename):
        """
        @brief Parse the provided CSV file and return a Laps object.

        The CSV file is assumed to be formatted where the first line is
        the column header, and the rest is lap timeing data following the
        order of the column headings.
        Instead of hardcoding the headings, we want to parse them and use them
        as the dictionary keys.
        Should look something like:
        "Lap","Pos","Lap Time","Diff to Last Lap","Diff to Best Lap","Gap in Front","Diff to P1","Speed"
        "1","18","2:52.343","0.000","51.861","32.297","3:13.111","52.221 mi/h"

        Everything is a string, so part of parsing will be to convert the data
        to a usable form -- but we'll let Lap::from_dictionary() handle that.
        """
        print(f"Filename: {csv_filename}")
        laps = cls()
        # Open read-only, text-mode, UTF-8 encoding
        with open(csv_filename, mode='rt', encoding='utf-8') as csv_file:
            reader = csv.DictReader(csv_file)
            for entry in reader:
                laps.append(Lap.from_dictionary(entry))
            csv_file.close()
        print(f"Found {len(laps)} laps")
        return laps

def test_lap_parse_time():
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


def test_stint_guessing():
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
    filename = "./sample_files/luckydog_brainerd_07-23-2022_cutlass.csv"
    stints = Laps.from_csv_file(filename).guess_stints(timedelta(minutes = 2))
    for guess, expected in zip(stints, expected_stints):
        #print(f"guess: {guess.laps[-1].number}, expected: {expected}")
        assert guess.laps[-1].number == expected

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

    # Not sure how/when tests are normally done in python, so start here:
    test_lap_parse_time()
    test_lap_operations()
    test_stint_guessing()

if __name__=="__main__":
    main()
