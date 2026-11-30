from datetime import datetime
import getpass
from pathlib import Path
import socket
import paramiko


DEFAULT_LINUX_BACKUP_CMD = (
    "echo '=== HOSTNAME ===' && hostname && "
    "echo '=== OS RELEASE ===' && cat /etc/os-release && "
    "echo '=== IP ADDRESSES ===' && ip addr && "
    "echo '=== ROUTING TABLE ===' && ip route"
)


def fetch_device_config(
    host: str,
    port: int,
    username: str,
    password: str,
    command: str,
    timeout: int = 8,
) -> tuple[bool, str, str]:
    """Connect over SSH, execute backup/info command, and return (ok, output, error)."""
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
            return False, "", f"Command returned error: {err_text}"

        return True, out_text, err_text

    except paramiko.AuthenticationException:
        return False, "", "Authentication failed — invalid username or password."

    except (socket.timeout, TimeoutError):
        return False, "", f"Connection or command timed out after {timeout}s."

    except paramiko.SSHException as exc:
        return False, "", f"SSH error: {exc}"

    except OSError as exc:
        return False, "", f"Network/socket error: {exc}"

    finally:
        client.close()


def save_backup_file(host: str, command: str, content: str, err_text: str) -> Path:
    """Save backup output with metadata and timestamp into a local backups folder."""
    backup_dir = Path(__file__).resolve().parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    safe_host = host.replace(".", "_").replace(":", "_")
    filename = f"backup_{safe_host}_{timestamp}.txt"
    filepath = backup_dir / filename

    header = (
        f"Device Host : {host}\n"
        f"Timestamp   : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Command     : {command}\n"
        + "=" * 60
        + "\n\n"
    )

    body = content if content else "[No STDOUT returned]"
    if err_text:
        body += f"\n\n{'=' * 60}\nSTDERR:\n{err_text}"

    filepath.write_text(header + body + "\n", encoding="utf-8")
    return filepath


def run_single_device_backup() -> None:
    print("=" * 58)
    print(" Single Device Backup Config Utility (SSH)")
    print("=" * 58)

    host_input = input("Enter target host/IP (default 127.0.0.1): ").strip()
    host = host_input if host_input else "127.0.0.1"

    port_input = input("Enter SSH port (default 22): ").strip()
    if not port_input:
        port = 22
    else:
        try:
            port = int(port_input)
            if not (1 <= port <= 65535):
                print("[!] Invalid port range. Using default port 22.")
                port = 22
        except ValueError:
            print("[!] Invalid port number. Using default port 22.")
            port = 22

    username = input("Enter SSH username: ").strip()
    password = getpass.getpass("Enter SSH password: ")

    print("\nChoose backup command:")
    print("  [Enter] Use default Linux system & network snapshot")
    print("  Or type a custom command (e.g., 'show running-config' or 'cat /etc/hostname')")
    cmd_input = input("Command: ").strip()
    command = cmd_input if cmd_input else DEFAULT_LINUX_BACKUP_CMD

    print(f"\n[*] Connecting to {host}:{port} and collecting backup data...")
    ok, output, err_text = fetch_device_config(
        host=host,
        port=port,
        username=username,
        password=password,
        command=command,
    )

    if not ok:
        print(f"[-] FAILED: {output or err_text}")
        return

    saved_path = save_backup_file(host, command, output, err_text)
    print(f"[+] SUCCESS: Backup saved to -> {saved_path}")


if __name__ == "__main__":
    run_single_device_backup()
