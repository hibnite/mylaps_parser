"""
This module houses the Lap class, which is convenient for parsing, storing,
and operating on lap information (lap number, lap time, diff-to-last).

This is intended for parsing CSV files from speedhive.mylaps.com, which
is most notable in the implementation of the methods:
  Lap.from_dictionary()
  Lap.parse_time()
"""

from functools import total_ordering
import re
from datetime import datetime,timedelta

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

    def __init__(self, lap_number: int, lap_time: timedelta, diff_to_last: timedelta) -> None:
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
    def number(self) -> int:
        """Lap number"""
        return self._number

    @property
    def time(self) -> timedelta:
        """Lap time"""
        return self._time

    @property
    def diff_to_last(self) -> timedelta:
        """Time difference to previous lap"""
        return self._diff_to_last

    def __str__(self) -> str:
        """
        @return a human-readable string containing lap time and number.
        """
        return f"{self.time}, #{self.number}"

    def __repr__(self):
        """
        @return a string containing a printable representation of this object.
        """
        return f"Lap(lap_number={repr(self.number)}, " \
                   f"lap_time={repr(self.time)}, "     \
                   f"diff_to_last={repr(self.diff_to_last)})"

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
