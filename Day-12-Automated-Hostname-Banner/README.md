# Day 12: Automated Hostname & Banner

A Python SSH automation script that inspects current hostname and MOTD/banner settings across devices defined in `devices.json`, supports dry-run inspection or live updates, and saves timestamped reports under `reports/`.

## Features

- Dry-run mode by default to inspect current hostname and banner before making changes.
- Optional live update mode (`yes`) to update hostname and `/etc/motd` over SSH.
- Saves timestamped reports under `reports/` for auditing.

## Requirements

- Python 3.x
- `paramiko` (`pip install paramiko`)
- Built-in libraries: `datetime`, `json`, `pathlib`, `shlex`, `socket`

## How to Run

1. Update `devices.json` with your target device details.
2. Run:
   ```bash
   python hostname_banner.py
