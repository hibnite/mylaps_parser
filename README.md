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

## Test(s)

```
python3 -m pytest
```

## Linter

```
python3 -m pylint mylaps_parser
```