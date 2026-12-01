# Day 14: Interface Status Checker

A Python SSH automation utility that inspects network interface states on a target host, verifies expected interfaces defined in `interfaces.json`, prints a status summary, and saves timestamped reports under `reports/`.

## Features

- Connects over SSH using `paramiko` and retrieves interface states.
- Compares live interface states against `expected_interfaces` from `interfaces.json`.
- Displays summary counts (`UP` vs non-`UP`/missing) and saves timestamped reports under `reports/`.

## Requirements

- Python 3.x
- `paramiko` (`pip install paramiko`)
- Built-in libraries: `datetime`, `json`, `pathlib`, `socket`

## How to Run

1. Update `interfaces.json` with your target connection details and expected interfaces.
2. Run:
   ```bash
   python interface_checker.py
