"""
This module is intended for parsing CSV files from speedhive.mylabs.com.
They post a CSV file per team per race.  For most race series, each day
is timed as a separate race.  However, Lemons always times it as one race.
"""

import sys
import csv
import re
from datetime import datetime,timedelta

class Lap:
    def __init__(self, lap_number: int, lap_time: timedelta, diff_to_last: timedelta):
        self.number = lap_number
        self.time = lap_time
        self.diff_to_last = diff_to_last

    def __str__(self):
        return f"{self.time}, #{self.number}"

    def __repr__(self):
        return f"Lap #{self.number}, Time: {self.time}, Diff-to-Last: {self.diff_to_last}"

    @classmethod
    def from_dictionary(cls, entry):
        return cls(int(entry['Lap']), parseLapTime(entry['Lap Time']), parseLapTime(entry['Diff to Last Lap']))

class Laps(list):
    def __init_subclass__(cls) -> None:
        return super().__init_subclass__()

    def over_threshold(self, threshold: timedelta) -> list:
        return [lap for lap in self if lap.diff_to_last > threshold]

    def total_time(self) -> timedelta:
        return sum([lap.time for lap in self], timedelta())

    def total_diff_time(self) -> timedelta:
        return sum([lap.diff_to_last for lap in self], timedelta())

    def average(self) -> Lap:
        return Lap(lap_number = 0,
                   lap_time = self.total_time() / len(self),
                   diff_to_last = self.total_diff_time() / len(self))

# What kind of calculations do we want to do?
# 1. We need to try to split everything into "drivers"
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
# Once we have laps organized per-driver, we can then do per-driver analytics:
# - average lap time (excluding pit lap(s))
# - time in car
# - fastest lap (# and time)
# - number of laps

class Driver:
    def __init__(self, driver_order_number = 1):
        self.driver_number = driver_order_number
        self.laps = Laps()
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
        else:
            return timedelta(seconds = self.time_in_car().seconds / len(self.laps))

    def time_in_car(self) -> timedelta:
        return sum([lap.time for lap in self.laps], timedelta())

    def __str__(self):
        return f"""
            Driver #{self.driver_number}, Laps: {len(self.laps)} ({self.laps[0].number}-{self.laps[-1].number})
                Total driving time: {self.time_in_car()}
                Fastest laptime: {self.fastest_lap}
                Slowest laptime: {self.slowest_lap}
                Average laptime: {self.get_average()}
                Average laptime: {self.get_average(True)}  (less slowest lap)"""

    def __repr__(self):
        return str(self)

def parse(csv_filename) -> Laps:
    """
    @brief Parse the provided CSV file and return a list of Laps.

    The CSV file is assumed to be formatted where the first line is
    the column header, and the rest is lap timeing data following the
    order of the column headings.
    Instead of hardcoding the headings, we want to parse them and use them
    as the dictionary keys.
    Should look something like:
    "Lap","Pos","Lap Time","Diff to Last Lap","Diff to Best Lap","Gap in Front","Diff to P1","Speed"
    "1","18","2:52.343","0.000","51.861","32.297","3:13.111","52.221 mi/h"

    Everything is a string, so part of parsing will be to convert the data
    to a usable form:
    "Lap" -> integer
    "Lap Time" -> timedate.timedelta
    "Diff to Last Lap" -> timedate.timedelta
    """
    print(f"Filename: {csv_filename}")
    laps = Laps()
    # Open read-only, text-mode, UTF-8 encoding
    with open(csv_filename, mode='rt', encoding='utf-8') as csv_file:
        reader = csv.DictReader(csv_file)
        for entry in reader:
            laps.append(Lap.from_dictionary(entry))
        csv_file.close()
    print(f"Found {len(laps)} laps")
    return laps

def parseLapTime(lap_time: str) -> timedelta:
    '''
    Handle time string formats "HH:MM:SS.sss" and "MM:SS.sss"
    NOTE: strptime's %f is expecting microseconds (6 decimal places), so it
          will choke on milliseconds (3 decimal places).  Therefore, append
          some zeroes to get the desired precision.
    NOTE: strptime doesn't support optional fields, so we need to test the
          string first, and then choose the correct parsing format.
    '''
    # Do a little sanitation, remove leading/trailing whitespace and quotations.
    # Normally this isn't necessary, but manually putting whitespace in the
    # CSV to line up the columns for readability burned me.
    lap_time = lap_time.strip().strip('"')

    # Append zeroes until we get microseconds (6 decimal places).
    # The rfind returns -1 if not found, otherwise the array index.
    # The string length minus the index will give us the remaining length
    # INCLUDING the decimal place, hence <= 6.
    while 0 < (len(lap_time) - lap_time.rfind('.')) <= 6:
        lap_time += "0"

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
    elif re.match(has_minutes, lap_time):
        return datetime.strptime(lap_time, '%M:%S.%f') - default_date
    elif re.match(has_seconds, lap_time):
        return datetime.strptime(lap_time, '%S.%f') - default_date
    else:
        #print("Pattern not recognized: ", lap_time)
        return timedelta()

def test_parseLapTime():
    print("test_parseLapTime")
    assert(timedelta(hours =  0, minutes =  0, seconds =  0, microseconds = 0)      == parseLapTime('-0000'))
    assert(timedelta(hours =  0, minutes =  0, seconds = 56, microseconds = 22000)  == parseLapTime(' 56.022'))
    assert(timedelta(hours =  0, minutes =  0, seconds = 56, microseconds = 22000)  == parseLapTime('56.022'))
    assert(timedelta(hours =  0, minutes =  1, seconds = 56, microseconds = 22000)  == parseLapTime('1:56.022'))
    assert(timedelta(hours =  0, minutes =  1, seconds = 56, microseconds = 22000)  == parseLapTime('  "1:56.022"'))
    assert(timedelta(hours =  0, minutes = 15, seconds = 12, microseconds = 1000)   == parseLapTime('15:12.001'))
    assert(timedelta(hours =  2, minutes = 12, seconds = 57, microseconds = 122000) == parseLapTime('2:12:57.122'))
    assert(timedelta(hours =  2, minutes = 12, seconds = 57, microseconds = 122000) == parseLapTime('02:12:57.122'))
    assert(timedelta(hours = 23, minutes = 12, seconds = 57, microseconds = 122000) == parseLapTime('23:12:57.122'))

def guess_drivers(laps: Laps) -> list:
    slow_laps = Laps(laps.over_threshold(timedelta(minutes = 2)))
    print(f"Slow Laps ({len(slow_laps)}):")
    for i, slow_lap in enumerate(slow_laps):
        print(f"[{i}]: {repr(slow_lap)}")
    print(f"Average: {repr(slow_laps.average())}")

    drivers = []
    temp_driver = Driver(1)
    # After parsing the CSV file, all the data is still in string form.
    # Convert the lap numbers into integers and the time durations
    # (ex. "Lap Time" and "Diff to Last Lap") into timedeltas.
    for lap in laps:
        temp_driver.add_lap(lap)
        if lap.diff_to_last > timedelta(minutes = 2):
            print(f"Long lap detected: {lap}, driving time: {temp_driver.time_in_car()}")
            # This is a very long lap.  Likely Possibilities?
            #   1. Pit stop
            #   2. Black flag
            #   3. [unlikely] red flag
            # How to determine if it is a pit stop?
            #   - Let's say, the driver needs to be in the car for at least
            #     an hour before we think it is a pit stop.
            # There's still room for error, but it's a good start.
            if temp_driver.time_in_car() > timedelta(hours = 1):
                drivers.append(temp_driver)
                #print(temp_driver)
                print("Starting new driver")
                temp_driver = Driver(temp_driver.driver_number + 1)
            else:
                print("Ignored")
    drivers.append(temp_driver)
    #print(temp_driver)
    return drivers


def main():
    """Parse the provided CSV file.  If none provided, print the help."""
    # TODO consider using argparse
    # argv[0] is the program name, and should always be provided (ie. len >= 1)
    if len(sys.argv) < 2:
        print("Missing argument. Please provide a CSV file to parse.")
        print(f"Usage: {sys.argv[0]} <csv_filename>")
    else:
        print(f"sys.argv: {sys.argv}") # debug
        laps = parse(sys.argv[1])
        drivers = guess_drivers(laps)
        print(drivers)

    # Not sure how/when tests are normally done in python, so start here:
    test_parseLapTime()

if __name__=="__main__":
    main()
