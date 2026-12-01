from datetime import datetime
import json
from pathlib import Path
import socket
import paramiko


def load_config(config_file: Path) -> dict:
    if not config_file.exists():
        raise FileNotFoundError(f"Config file not found: {config_file}")

    data = json.loads(config_file.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("interfaces.json must contain a JSON object.")

    target = data.get("target")
    if not isinstance(target, dict):
        raise ValueError("interfaces.json must contain a 'target' object.")

    return data


def parse_linux_interfaces(raw_output: str) -> dict[str, dict]:
    interfaces: dict[str, dict] = {}
    for line in raw_output.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        if_name = parts[0].split("@")[0].strip()
        state = parts[1].strip().upper()
        extra = " ".join(parts[2:]).strip()
        interfaces[if_name] = {
            "state": state,
            "details": extra,
        }
    return interfaces


def check_remote_interfaces(target: dict, expected_interfaces: list[str], timeout: int = 8) -> tuple[bool, str, dict]:
    host = str(target.get("host", "")).strip()
    port = int(target.get("port", 22))
    username = str(target.get("username", "")).strip()
    password = str(target.get("password", ""))

    if not host or not username:
        return False, "Missing 'host' or 'username' in target.", {}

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

        _, stdout, stderr = client.exec_command("ip -br addr", timeout=timeout)
        out = stdout.read().decode("utf-8", errors="replace").strip()
        err = stderr.read().decode("utf-8", errors="replace").strip()

        if err and not out:
            return False, f"Command error: {err}", {}

        parsed = parse_linux_interfaces(out)
        lines = [
            f"Target Host : {host}:{port}",
            f"User        : {username}",
            "",
            "Detected Interfaces:",
            "-" * 60,
        ]

        for name, info in parsed.items():
            lines.append(f"  {name:<12} | State: {info['state']:<8} | {info['details']}")

        expected_clean = [str(i).strip() for i in expected_interfaces if str(i).strip()]
        if expected_clean:
            lines.extend(["", "Expected Interface Check:", "-" * 60])
            for exp in expected_clean:
                if exp not in parsed:
                    lines.append(f"  [!] {exp:<10} -> MISSING")
                elif parsed[exp]["state"] != "UP":
                    lines.append(f"  [!] {exp:<10} -> {parsed[exp]['state']} (Expected UP)")
                else:
                    lines.append(f"  [+] {exp:<10} -> UP")

        summary = {
            "total_detected": len(parsed),
            "up_count": sum(1 for v in parsed.values() if v["state"] == "UP"),
            "down_count": sum(1 for v in parsed.values() if v["state"] != "UP"),
        }

        return True, "\n".join(lines), summary

    except paramiko.AuthenticationException:
        return False, "Authentication failed (invalid username or password).", {}
    except (socket.timeout, TimeoutError):
        return False, f"Connection timed out after {timeout}s.", {}
    except paramiko.SSHException as exc:
        return False, f"SSH error: {exc}", {}
    except OSError as exc:
        return False, f"Network/socket error: {exc}", {}
    finally:
        client.close()


def save_report(reports_dir: Path, device_name: str, content: str) -> Path:
    reports_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in device_name)
    path = reports_dir / f"interface_status_{safe_name}_{ts}.txt"
    header = (
        f"Timestamp : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Device    : {device_name}\n"
        + "=" * 60
        + "\n\n"
    )
    path.write_text(header + content + "\n", encoding="utf-8")
    return path


def run_day_14() -> None:
    base_dir = Path(__file__).resolve().parent
    config_file = base_dir / "interfaces.json"
    reports_dir = base_dir / "reports"

    print("=" * 60)
    print(" Day 14: Interface Status Checker (SSH)")
    print("=" * 60)

    try:
        config = load_config(config_file)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"[-] Config error: {exc}")
        return

    target = config["target"]
    device_name = str(target.get("name", "target-device")).strip() or "target-device"
    expected_interfaces = config.get("expected_interfaces", [])
    if not isinstance(expected_interfaces, list):
        expected_interfaces = []

    print(f"[*] Checking interfaces on '{device_name}'...")
    ok, report_body, summary = check_remote_interfaces(target, expected_interfaces)

    if not ok:
        print(f"[-] FAILED -> {report_body}")
        return

    print("\n" + report_body)
    print("\nSummary:")
    print(f"  Total Interfaces : {summary['total_detected']}")
    print(f"  UP               : {summary['up_count']}")
    print(f"  Not UP / Down    : {summary['down_count']}")

    saved_path = save_report(reports_dir, device_name, report_body)
    print(f"\n[+] Report saved to -> {saved_path}")


if __name__ == "__main__":
    run_day_14()
