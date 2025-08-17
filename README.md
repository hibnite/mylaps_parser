# mylaps_parser

A python library for analyzing race timing info from speedhive.mylaps.com.

## Getting Started

Before you can do anything, you'll need to get an account [here](https://speedhive.mylaps.com).

- Login
- Search and find a specific team racing session you are interested in analyzing.
- Download the corresponding CSV file containing that race session's lap timing.
- Feed the CSV file into mylaps_parser

## Usage

```
python3 -m mylaps_parser [csv_filename]
```

### Example

```
$ python3 -m mylaps_parser mylaps_parser/tests/sample_files/luckydog_brainerd_07-23-2022_cutlass.csv
sys.argv: ['C:\\code\\mylaps_parser\\mylaps_parser\\__main__.py', 'mylaps_parser/tests/sample_files/luckydog_brainerd_07-23-2022_cutlass.csv']
Filename: mylaps_parser/tests/sample_files/luckydog_brainerd_07-23-2022_cutlass.csv
Found 159 laps
Found 5 over 0:02:00 diff-to-last-lap pit threshold
# of laps between pits: [23, 12, 31, 30, 21, 42]
Combining stint 1 and 2 makes 35 laps
Driver change assumed @ 0:09:36.123000, #35, driving time: 1:39:08.007000
Driver change assumed @ 0:11:22.688000, #66, driving time: 1:28:40.368000
Driver change assumed @ 0:07:39.628000, #96, driving time: 1:20:44.170000
Driver change assumed @ 0:07:17.370000, #117, driving time: 0:55:24.198000
Driver Analysis: [
            Stint #1, Laps: 35 (1-35)
                Total driving time: 1:39:08.007000
                Fastest laptime: 0:02:19.987000, #33
                Slowest laptime: 0:09:36.123000, #35
                Average laptime: 0:02:49.942857
                Average laptime: 0:02:37.970588  (less slowest lap),
            Stint #2, Laps: 31 (36-66)
                Total driving time: 1:28:40.368000
                Fastest laptime: 0:02:17.425000, #64
                Slowest laptime: 0:11:22.688000, #66
                Average laptime: 0:02:51.612903
                Average laptime: 0:02:34.566667  (less slowest lap),
            Stint #3, Laps: 30 (67-96)
                Total driving time: 1:20:44.170000
                Fastest laptime: 0:02:14.915000, #93
                Slowest laptime: 0:07:39.628000, #96
                Average laptime: 0:02:41.466667
                Average laptime: 0:02:31.172414  (less slowest lap),
            Stint #4, Laps: 21 (97-117)
                Total driving time: 0:55:24.198000
                Fastest laptime: 0:02:14.907000, #112
                Slowest laptime: 0:07:17.370000, #117
                Average laptime: 0:02:38.285714
                Average laptime: 0:02:24.300000  (less slowest lap),
            Stint #5, Laps: 42 (118-159)
                Total driving time: 1:27:46.758000
                Fastest laptime: 0:02:00.482000, #124
                Slowest laptime: 0:02:19.789000, #132
                Average laptime: 0:02:05.380952
                Average laptime: 0:02:05.024390  (less slowest lap)]
```

## Test(s)

```
python3 -m pytest
```

## Linter

```
python3 -m pylint mylaps_parser
```