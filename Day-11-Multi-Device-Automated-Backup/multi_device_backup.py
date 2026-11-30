from datetime import datetime
import json
from pathlib import Path
import socket
import paramiko


DEFAULT_COMMAND = "hostname && ip -br a && ip route"


def load_devices(devices_file: Path) -> list[dict]:
    """Load target device definitions from a JSON file."""
    if not devices_file.exists():
        raise FileNotFoundError(f"Devices file not found: {devices_file}")

    data = json.loads(devices_file.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError("devices.json must contain a non-empty JSON list of devices.")

    return data


def collect_device_output(
    host: str,
    port: int,
    username: str,
    password: str,
    command: str,
    timeout: int = 6,
) -> tuple[bool, str, str]:
    """Connect to a single device via SSH and return (ok, stdout, error_msg)."""
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        client.connect(
            hostname=host,
            port=port,
            username=username,
            password=password,
            timeout=timeout,
            banner_timeout=timeout,
            auth_timeout=timeout,
            look_for_keys=False,
            allow_agent=False,
        )

        _, stdout, stderr = client.exec_command(command, timeout=timeout)
        out_text = stdout.read().decode("utf-8", errors="replace").strip()
        err_text = stderr.read().decode("utf-8", errors="replace").strip()

        if not out_text and err_text:
            return False, "", f"Command error: {err_text}"

        combined = out_text
        if err_text:
            combined += f"\n\n[STDERR]\n{err_text}"

        return True, combined, ""

    except paramiko.AuthenticationException:
        return False, "", "Authentication failed (invalid username or password)."

    except (socket.timeout, TimeoutError):
        return False, "", f"Connection or command timed out after {timeout}s."

    except paramiko.SSHException as exc:
        return False, "", f"SSH error: {exc}"

    except OSError as exc:
        return False, "", f"Network/socket error: {exc}"

    finally:
        client.close()


def save_device_backup(
    backup_dir: Path,
    device_name: str,
    host: str,
    port: int,
    command: str,
    content: str,
) -> Path:
    """Save timestamped backup output for a single device."""
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in device_name)
    safe_host = host.replace(".", "_").replace(":", "_")
    filename = f"{safe_name}_{safe_host}_{timestamp}.txt"
    filepath = backup_dir / filename

    header = (
        f"Device Name : {device_name}\n"
        f"Target      : {host}:{port}\n"
        f"Timestamp   : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Command     : {command}\n"
        + "=" * 60
        + "\n\n"
    )

    filepath.write_text(header + content + "\n", encoding="utf-8")
    return filepath


def run_multi_device_backup() -> None:
    base_dir = Path(__file__).resolve().parent
    devices_file = base_dir / "devices.json"
    backup_dir = base_dir / "backups"

    print("=" * 60)
    print(" Multi-Device Automated Backup Utility (SSH)")
    print("=" * 60)

    try:
        devices = load_devices(devices_file)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"[-] Failed to load devices.json: {exc}")
        return

    backup_dir.mkdir(parents=True, exist_ok=True)

    succeeded = 0
    failed = 0

    for idx, dev in enumerate(devices, start=1):
        name = str(dev.get("name", f"device-{idx}")).strip()
        host = str(dev.get("host", "")).strip()
        port = int(dev.get("port", 22))
        username = str(dev.get("username", "")).strip()
        password = str(dev.get("password", ""))
        command = str(dev.get("command", DEFAULT_COMMAND)).strip() or DEFAULT_COMMAND

        print(f"\n[{idx}/{len(devices)}] Backing up '{name}' ({host}:{port})...")

        if not host or not username:
            print("[-] SKIPPED/FAILED: Missing 'host' or 'username' in devices.json.")
            failed += 1
            continue

        ok, output, err_msg = collect_device_output(
            host=host,
            port=port,
            username=username,
            password=password,
            command=command,
        )

        if ok:
            saved_file = save_device_backup(
                backup_dir=backup_dir,
                device_name=name,
                host=host,
                port=port,
                command=command,
                content=output,
            )
            print(f"[+] SUCCESS -> Saved to {saved_file}")
            succeeded += 1
        else:
            print(f"[-] FAILED  -> {err_msg}")
            failed += 1

    print("\n" + "=" * 60)
    print(f" Summary: {succeeded} succeeded, {failed} failed (Total: {len(devices)})")
    print("=" * 60)


if __name__ == "__main__":
    run_multi_device_backup()
