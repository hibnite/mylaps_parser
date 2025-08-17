"""
This module houses the Stint class, which is convenient for housing/analyzing
"per-driver" driving stint information.  This has quite a bit of overlap
with the Laps class, so it might eventually disappear, who knows.
"""

from datetime import timedelta
from mylaps_parser.lap import Lap

class Stint:
    def __init__(self, stint_number: int = 1) -> None:
        self.number: int = stint_number
        self.laps: list[Lap] = []
        self.fastest_lap: Lap | None = None
        self.slowest_lap: Lap | None = None # so we can discount pit lap

    def add_lap(self, lap: Lap) -> None:
        #print(f"Adding lap: {lap}")
        self.laps.append(lap)
        if self.fastest_lap is None or lap.time < self.fastest_lap.time:
            self.fastest_lap = lap
        if self.slowest_lap is None or lap.time > self.slowest_lap.time:
            self.slowest_lap = lap
        #print(self)

    def get_average(self, exclude_slowest_lap: bool = False) -> timedelta:
        if exclude_slowest_lap and len(self.laps) > 1:
            less_slowest = (self.time_in_car() - self.slowest_lap.time).seconds
            return timedelta(seconds = (less_slowest / (len(self.laps) - 1)))

        return timedelta(seconds = self.time_in_car().seconds / len(self.laps))

    def time_in_car(self) -> timedelta:
        return sum([lap.time for lap in self.laps], timedelta())

    def __str__(self) -> str:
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
