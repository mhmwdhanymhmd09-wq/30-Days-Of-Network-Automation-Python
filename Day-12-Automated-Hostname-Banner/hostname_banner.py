from datetime import datetime
import json
from pathlib import Path
import shlex
import socket
import paramiko


def load_devices(devices_file: Path) -> list[dict]:
    if not devices_file.exists():
        raise FileNotFoundError(f"Devices file not found: {devices_file}")

    data = json.loads(devices_file.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError("devices.json must contain a non-empty JSON list.")
    return data


def run_ssh_cmd(client: paramiko.SSHClient, cmd: str, timeout: int = 8) -> tuple[bool, str, str]:
    try:
        _, stdout, stderr = client.exec_command(cmd, timeout=timeout)
        out = stdout.read().decode("utf-8", errors="replace").strip()
        err = stderr.read().decode("utf-8", errors="replace").strip()
        return True, out, err
    except (socket.timeout, TimeoutError):
        return False, "", f"Timed out after {timeout}s."
    except paramiko.SSHException as exc:
        return False, "", f"SSH error: {exc}"


def inspect_or_apply_linux(
    host: str,
    port: int,
    username: str,
    password: str,
    new_hostname: str,
    banner_text: str,
    apply_changes: bool,
    timeout: int = 8,
) -> tuple[bool, str]:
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

        ok_h, cur_host, err_h = run_ssh_cmd(client, "hostname", timeout)
        if not ok_h:
            return False, f"Failed reading hostname: {err_h}"

        ok_m, cur_motd, _ = run_ssh_cmd(
            client,
            "cat /etc/motd 2>/dev/null || echo '[No /etc/motd]'",
            timeout,
        )
        if not ok_m:
            cur_motd = "[Unavailable]"

        report_lines = [
            f"Device        : {host}:{port}",
            f"Mode          : {'APPLY CHANGES' if apply_changes else 'DRY-RUN (Inspection Only)'}",
            f"Before Host   : {cur_host}",
            f"Before MOTD   :\n{cur_motd}",
        ]

        if apply_changes:
            quoted_pass = shlex.quote(password)
            quoted_host = shlex.quote(new_hostname)
            quoted_banner = shlex.quote(banner_text + "\n")

            update_cmd = (
                f"echo {quoted_pass} | sudo -S hostnamectl set-hostname {quoted_host} && "
                f"printf %s {quoted_banner} | echo {quoted_pass} | sudo -S tee /etc/motd > /dev/null"
            )
            ok_u, _, err_u = run_ssh_cmd(client, update_cmd, timeout)
            if not ok_u:
                return False, f"Failed applying changes: {err_u}"

            _, after_host, _ = run_ssh_cmd(client, "hostname", timeout)
            _, after_motd, _ = run_ssh_cmd(client, "cat /etc/motd 2>/dev/null || true", timeout)

            report_lines.extend([
                "-" * 50,
                f"After Host    : {after_host}",
                f"After MOTD    :\n{after_motd}",
            ])

        return True, "\n".join(report_lines)

    except paramiko.AuthenticationException:
        return False, "Authentication failed (invalid username or password)."
    except (socket.timeout, TimeoutError):
        return False, f"Connection timed out after {timeout}s."
    except paramiko.SSHException as exc:
        return False, f"SSH error: {exc}"
    except OSError as exc:
        return False, f"Network/socket error: {exc}"
    finally:
        client.close()


def save_report(reports_dir: Path, name: str, host: str, content: str) -> Path:
    reports_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in name)
    safe_host = host.replace(".", "_").replace(":", "_")
    path = reports_dir / f"{safe_name}_{safe_host}_{ts}.txt"
    header = f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n" + ("=" * 55) + "\n\n"
    path.write_text(header + content + "\n", encoding="utf-8")
    return path


def run_day_12() -> None:
    base_dir = Path(__file__).resolve().parent
    devices_file = base_dir / "devices.json"
    reports_dir = base_dir / "reports"

    print("=" * 60)
    print(" Day 12: Automated Hostname & Banner Utility (SSH)")
    print("=" * 60)

    mode = input("Apply changes on remote host? Type 'yes' to apply, or [Enter] for dry-run: ").strip().lower()
    apply_changes = mode == "yes"

    try:
        devices = load_devices(devices_file)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"[-] Failed loading devices.json: {exc}")
        return

    for idx, dev in enumerate(devices, start=1):
        name = str(dev.get("name", f"device-{idx}")).strip()
        host = str(dev.get("host", "")).strip()
        port = int(dev.get("port", 22))
        username = str(dev.get("username", "")).strip()
        password = str(dev.get("password", ""))
        new_hostname = str(dev.get("new_hostname", "kali-lab")).strip()
        banner_text = str(dev.get("banner_text", "Authorized Access Only")).strip()

        print(f"\n[{idx}/{len(devices)}] Processing '{name}' ({host}:{port})...")
        if not host or not username:
            print("[-] SKIPPED: Missing host or username.")
            continue

        ok, result = inspect_or_apply_linux(
            host=host,
            port=port,
            username=username,
            password=password,
            new_hostname=new_hostname,
            banner_text=banner_text,
            apply_changes=apply_changes,
        )

        if ok:
            out_file = save_report(reports_dir, name, host, result)
            print(f"[+] SUCCESS -> Report saved to {out_file}")
        else:
            print(f"[-] FAILED  -> {result}")


if __name__ == "__main__":
    run_day_12()
