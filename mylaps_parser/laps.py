"""
This module houses the Laps class, which is convenient for parsing CSV files
from speedhive.mylaps.com into a collection of Lap objects:
  Laps.from_csv_file()

There are also convenience methods for analyzing the collection of Lap data,
such as filtering laps over a certain threshold, or finding the average and
standard deviation.

Additionally, there is an algorithm for "guessing stints", which is an
attempt at dividing up the laps as "driver stints".  This is guesswork,
as it isn't really possible to determine if a driver change has occurred
purely from analyzing lap times.  Pit stops happen for a variety of reasons
(black flag, mechanical issues, exhaustion, fueling only, etc.) and while
most teams operate under similar patterns, there are always exceptions.
For example, a college team might have more than the typical 4 driver
setup, and might also do driver swaps more often to ensure everyone
gets a turn in the car (especially if it isn't expected to make many laps).
"""

import csv
from datetime import timedelta
from statistics import mean,stdev
from mylaps_parser.lap import Lap
from mylaps_parser.stint import Stint

class Laps(list[Lap]):
    """
    @brief A collection of Lap objects, for easily analyzing a group of laps.
    """

    def __init_subclass__(cls) -> None:
        return super().__init_subclass__()

    def over_threshold(self, threshold: timedelta) -> list[Lap]:
        """
        @return a list of Lap objects, where the difference to the previous
                lap exceeds the provided time delta.
        """
        return Laps([lap for lap in self if lap.diff_to_last > threshold])

    def total_time(self) -> timedelta:
        """
        @return the total time for all Laps
        """
        return sum([lap.time for lap in self], timedelta())

    def total_diff_time(self) -> timedelta:
        """
        @return the total time difference between all laps (for averaging)
        """
        return sum([lap.diff_to_last for lap in self], timedelta())

    def average(self) -> Lap:
        """
        @return a Lap object contains the average lap time, average difference
                to the previous lap time, and average number of laps between
                laps (typically 1, but depends on how the collection has
                been filtered).
        """
        # The lap_number will be the "average number of laps" between laps.
        # This is the same as the last lap number / entries
        return Lap(lap_number = self[-1].number / len(self),
                   lap_time = self.total_time() / len(self),
                   diff_to_last = self.total_diff_time() / len(self))

    def guess_stints(self, pit_threshold: timedelta = timedelta(minutes = 2)) -> list[Stint]:
        # First, find all the laps over the threshold (ie. pit laps).
        # These are the interesting points, because it is where a driver
        # change may have occurred (ie. new driving stint)
        pit_laps = self.over_threshold(pit_threshold)
        print(f"Found {len(pit_laps)} over {pit_threshold} diff-to-last-lap pit threshold")

        # However, what we really want to know, is how many laps did the
        # driver perform BETWEEN pit stops.  Be sure to include the last
        # stint in the race (ie. the laps after the last pit stop).
        laps_per_pit: list[int] = []
        last_count: int = 0
        for lap in pit_laps:
            laps_per_pit.append(lap.number - last_count)
            last_count = lap.number
        laps_per_pit.append(len(self) - last_count) # include end of race (ie. last stint)
        print(f"# of laps between pits: {laps_per_pit}")

        # If there's a stint that had less than the average number of laps,
        # see if it is still within the standard deviation when combined
        # with the next stint (if there is one):
        average_lap_count: float = mean(laps_per_pit)
        std_dev_lap_count: float = 0.0
        if len(laps_per_pit) > 1:
            std_dev_lap_count = stdev(laps_per_pit, average_lap_count)
        lower_limit: float = average_lap_count - std_dev_lap_count
        upper_limit: float = average_lap_count + std_dev_lap_count
        #print(f"Average: {average_lap_count}, Std Dev: {std_dev_lap_count}")
        #print(f"Acceptable lap count range: {lower_limit}-{upper_limit}")

        #print(f"Before: {laps_per_pit}")
        for i, lap_count in enumerate(laps_per_pit):
            #print(f"i({i}), lap_count({lap_count})")
            if (lap_count < average_lap_count and i + 1 < len(laps_per_pit) and
                    lower_limit < lap_count + laps_per_pit[i+1] < upper_limit):
                print(f"Combining stint {i+1} and {i+2} makes {lap_count + laps_per_pit[i+1]} laps")
                laps_per_pit[i] += laps_per_pit[i+1]
                del laps_per_pit[i+1]
        #print(f"After: {laps_per_pit}")

        # Convert back to a list of absolute lap numbers.
        driver_change_laps = [ laps_per_pit[0] ]
        # Skip the last entry, since that's the last lap of the race.
        for lap_count in laps_per_pit[1:-1]:
            driver_change_laps.append(lap_count + driver_change_laps[-1])
        #print(f"Driver changes at laps: {driver_change_laps}")

        # Finally, return a list of Stints
        stints: list[Stint] = []
        temp_stint: Stint = Stint(1)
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
        the column header, and the rest is lap timing data following the
        order of the column headings.
        Instead of hardcoding the headings, we want to parse them and use them
        as the dictionary keys.
        Should look something like:
```
"Lap","Pos","Lap Time","Diff to Last Lap","Diff to Best Lap","Gap in Front","Diff to P1","Speed"
"1","18","2:52.343","0.000","51.861","32.297","3:13.111","52.221 mi/h"
```
or, without double quotations:
```
Lap,Pos,Lap Time,Diff to Last Lap,Diff to Best Lap,Gap in Front,Diff to P1,Speed
1,125,24:58.804,0.000,22:05.056,12.366,2 laps,9.723 mi/h
```
        Everything is a string, so part of parsing will be to convert the data
        to a usable form -- but we'll let Lap::from_dictionary() handle that.
        """
        print(f"Filename: {csv_filename}")
        laps = cls()
        # Open read-only, text-mode, UTF-8 encoding with optional BOM support.
        # The BOM (Byte Order Mark) is a special sequence of bytes at the
        # beginning of the file, indicating the file encoding. For example,
        # the UTF-8 BOM is `EF BB BF`.
        with open(csv_filename, mode='rt', encoding='utf-8-sig') as csv_file:
            reader = csv.DictReader(csv_file)
            for entry in reader:
                laps.append(Lap.from_dictionary(entry))
            csv_file.close()
        print(f"Found {len(laps)} laps")
        return laps

# What kind of calculations do we want to do?
# 1. We need to try to split everything into "stints"
#    I guess part of that could be manual... how many drivers are there?
#    Ideally, we'd be able to determine that automatically.
#    What would such an algorithm look like?
#
#    Take the average of all the laps, and then the std. deviation.
#    if the time is outside average +/- std. deviation, then it is a pit stop.
#    Easier math to take the difference between the lap and the average and
#    compare it to the std. deviation.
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
#    Todo: What if we look at the slow laps (ie. > 2 min diff to last lap), and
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
