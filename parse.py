"""
This module is intended for parsing CSV files from speedhive.mylabs.com.
They post a CSV file per team per race.  For most race series, each day
is timed as a separate race.  However, Lemons always times it as one race.
"""

import sys
import csv
import re
from datetime import datetime,timedelta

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
    def __init__(self, driver_order_number = 1, starting_lap_number = 0):
        self.driver_number = driver_order_number
        self.starting_lap = starting_lap_number
        self.laps = []
        self.fastest_laptime = timedelta()
        self.fastest_lap_num = 0
        self.slowest_laptime = timedelta() # so we can discount pit lap
        self.slowest_lap_num = 0

    def add_lap(self, lap: timedelta):
        #print(f"Adding lap: {lap}")
        self.laps.append(lap)
        if lap < self.fastest_laptime or self.fastest_laptime == timedelta():
            self.fastest_laptime = lap
            self.fastest_lap_num = self.starting_lap + len(self.laps) - 1
        if lap > self.slowest_laptime:
            self.slowest_laptime = lap
            self.slowest_lap_num = self.starting_lap + len(self.laps) - 1
        #print(self)

    def get_average(self, exclude_slowest_lap = False) -> timedelta:
        if exclude_slowest_lap and len(self.laps) > 1:
            less_slowest = (self.time_in_car() - self.slowest_laptime).seconds
            return timedelta(seconds = (less_slowest / (len(self.laps) - 1)))
        else:
            return timedelta(seconds = self.time_in_car().seconds / len(self.laps))

    def time_in_car(self) -> timedelta:
        return sum(self.laps, timedelta())

    def __str__(self):
        ending_lap = self.starting_lap + len(self.laps) - 1
        return f"""
                Driver #{self.driver_number}, Laps: {len(self.laps)} ({self.starting_lap}-{ending_lap})
                Total driving time: {self.time_in_car()}
                Fastest laptime: {self.fastest_laptime} ({self.fastest_lap_num})
                Slowest laptime: {self.slowest_laptime} ({self.slowest_lap_num})
                Average laptime: {self.get_average()}
                Average laptime: {self.get_average(True)}  (less slowest lap)"""

def parse(csv_filename):
    """
    Parse the provided CSV file and return a dictionary.
    The first line in the file should be the column headings.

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
    "Lap Time" -> time duration MM:SS.sss
    "Diff to Last Lap" -> time duration MM:SS.sss
    NOTE: For Lemons, they time both days as one race, with overnight being
          one reaaaaally long pit stop for everyone.  In that case, the
          format would be HH:MM:SS.ss, but most of the time the HH is omitted.
    NOTE: Some data fields will be kept as strings, if we don't use them.
    """
    print("Filename: ", csv_filename)
    # Open read-only, text-mode, UTF-8 encoding
    with open(csv_filename, mode='rt', encoding='utf-8') as csv_file:
        reader = csv.DictReader(csv_file)
        drivers = []
        temp_driver = Driver(1, 1)
        # After parsing the CSV file, all the data is still in string form.
        # Convert the lap numbers into integers and the time durations
        # (ex. "Lap Time" and "Diff to Last Lap") into timedeltas.
        for entry in reader:
            lap_number = int(entry['Lap'])
            temp_driver.add_lap(parseLapTime(entry['Lap Time']))
            if parseLapTime(entry['Diff to Last Lap']) > timedelta(minutes = 2):
                print(f"Long lap detected: Lap #{lap_number}, driving time: {temp_driver.time_in_car()}")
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
                    print(temp_driver)
                    print("Starting new driver")
                    temp_driver = Driver(temp_driver.driver_number + 1, lap_number + 1)
                else:
                    print("Ignored")
        print(temp_driver)
        csv_file.close()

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




def main():
    """Parse the provided CSV file.  If none provided, print the help."""
    # TODO consider using argparse
    # argv[0] is the program name, and should always be provided (ie. len >= 1)
    if len(sys.argv) < 2:
        print("Missing argument. Please provide a CSV file to parse.")
        print(f"Usage: {sys.argv[0]} <csv_filename>")
    else:
        print(f"sys.argv: {sys.argv}") # debug
        parse(sys.argv[1])

    # Not sure how/when tests are normally done in python, so start here:
    test_parseLapTime()

if __name__=="__main__":
    main()
