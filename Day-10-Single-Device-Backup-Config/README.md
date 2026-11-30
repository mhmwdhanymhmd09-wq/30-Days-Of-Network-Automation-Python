# Day 10: Single Device Backup Config

A Python-based network automation script that connects to a single remote host or network device over SSH, collects configuration or system state output, and saves a timestamped backup file locally.

## Features

- Connects over SSHv2 using `paramiko` with masked password entry via `getpass`.
- Supports a built-in default Linux system/network snapshot command or any custom command (such as `show running-config` on network devices).
- Automatically creates a `backups/` directory and saves timestamped text backup files with command metadata.
- Handles authentication errors, connection timeouts, and network errors cleanly.

## Requirements

- Python 3.x
- External library: `paramiko` (`pip install paramiko`)
- Built-in libraries: `datetime`, `getpass`, `pathlib`, `socket`

## How to Run

1. Install `paramiko` if not already installed:
   ```bash
   pip install paramiko
