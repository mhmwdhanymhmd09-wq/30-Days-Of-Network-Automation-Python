# Day 11: Multi-Device Automated Backup

A Python network automation script that reads a list of target devices from `devices.json`, connects over SSH to each device, collects configuration or system status output, saves timestamped backup files inside `backups/`, and prints an execution summary.

## Features

- Loads multiple target devices and per-device commands from `devices.json`.
- Connects over SSHv2 using `paramiko` with isolated per-device error and timeout handling.
- Saves timestamped backup files under `backups/` and reports a final success/failure summary.

## Requirements

- Python 3.x
- External library: `paramiko` (`pip install paramiko`)
- Built-in libraries: `datetime`, `json`, `pathlib`, `socket`

## How to Run

1. Install `paramiko` if not already installed:
   ```bash
   pip install paramiko
