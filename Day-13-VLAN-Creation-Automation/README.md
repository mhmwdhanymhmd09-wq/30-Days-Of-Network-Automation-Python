# Day 13: VLAN Creation Automation

A Python network automation script that reads VLAN definitions from `vlans.json`, validates VLAN IDs (`1`–`4094`) and names, generates switch configuration commands, supports dry-run or SSH execution modes, and saves timestamped reports under `reports/`.

## Features

- Validates VLAN IDs (`1` to `4094`) and normalizes VLAN names.
- Generates structured VLAN configuration CLI commands (`vlan <id>`, `name <name>`).
- Supports dry-run mode by default and optional SSH execution mode (`yes`).
- Saves timestamped execution reports under `reports/`.

## Requirements

- Python 3.x
- `paramiko` (`pip install paramiko`)
- Built-in libraries: `datetime`, `json`, `pathlib`, `socket`

## How to Run

1. Update `vlans.json` with your target and VLAN list.
2. Run:
   ```bash
   python vlan_automation.py
