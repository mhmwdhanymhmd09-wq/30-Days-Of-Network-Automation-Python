from datetime import datetime
import json
from pathlib import Path
import socket
import paramiko


def load_vlan_config(config_file: Path) -> dict:
    if not config_file.exists():
        raise FileNotFoundError(f"Config file not found: {config_file}")

    data = json.loads(config_file.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("vlans.json must contain a JSON object.")

    vlans = data.get("vlans")
    if not isinstance(vlans, list) or not vlans:
        raise ValueError("vlans.json must contain a non-empty 'vlans' list.")

    return data


def validate_vlans(vlans: list[dict]) -> tuple[list[dict], list[str]]:
    valid = []
    errors = []

    for idx, item in enumerate(vlans, start=1):
        vlan_id = item.get("id")
        vlan_name = str(item.get("name", "")).strip()

        if not isinstance(vlan_id, int) or isinstance(vlan_id, bool) or not (1 <= vlan_id <= 4094):
            errors.append(f"Item #{idx}: Invalid VLAN ID '{vlan_id}' (must be integer 1..4094).")
            continue

        if not vlan_name:
            errors.append(f"Item #{idx} (VLAN {vlan_id}): Missing VLAN name.")
            continue

        safe_name = "_".join(vlan_name.split())
        valid.append({"id": vlan_id, "name": safe_name})

    return valid, errors


def build_ios_vlan_commands(vlans: list[dict]) -> list[str]:
    cmds = ["configure terminal"]
    for v in vlans:
        cmds.append(f"vlan {v['id']}")
        cmds.append(f"name {v['name']}")
        cmds.append("exit")
    cmds.append("end")
    return cmds


def apply_via_ssh_linux_lab(
    target: dict,
    vlans: list[dict],
    timeout: int = 8,
) -> tuple[bool, str]:
    host = str(target.get("host", "")).strip()
    port = int(target.get("port", 22))
    username = str(target.get("username", "")).strip()
    password = str(target.get("password", ""))

    if not host or not username:
        return False, "Missing 'host' or 'username' in target."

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

        vlan_summary = ", ".join(f"{v['id']}:{v['name']}" for v in vlans)
        remote_cmd = f"echo 'Applied VLANs -> {vlan_summary}'"

        _, stdout, stderr = client.exec_command(remote_cmd, timeout=timeout)
        out = stdout.read().decode("utf-8", errors="replace").strip()
        err = stderr.read().decode("utf-8", errors="replace").strip()

        if err and not out:
            return False, f"Remote command error: {err}"

        return True, out or "VLAN provisioning simulated on remote host."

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


def save_report(reports_dir: Path, mode_label: str, content: str) -> Path:
    reports_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    path = reports_dir / f"vlan_report_{mode_label}_{ts}.txt"
    header = (
        f"Timestamp : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Mode      : {mode_label}\n"
        + "=" * 60
        + "\n\n"
    )
    path.write_text(header + content + "\n", encoding="utf-8")
    return path


def run_day_13() -> None:
    base_dir = Path(__file__).resolve().parent
    config_file = base_dir / "vlans.json"
    reports_dir = base_dir / "reports"

    print("=" * 60)
    print(" Day 13: VLAN Creation Automation")
    print("=" * 60)

    try:
        config = load_vlan_config(config_file)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"[-] Config error: {exc}")
        return

    valid_vlans, validation_errors = validate_vlans(config["vlans"])
    for err in validation_errors:
        print(f"[!] Validation warning: {err}")

    if not valid_vlans:
        print("[-] No valid VLAN entries found. Exiting.")
        return

    ios_commands = build_ios_vlan_commands(valid_vlans)
    print("\nGenerated Switch VLAN Commands:")
    print("-" * 40)
    for line in ios_commands:
        print(line)
    print("-" * 40)

    choice = input("\nPush via SSH? Type 'yes' to apply, or [Enter] for dry-run report only: ").strip().lower()
    apply_ssh = choice == "yes"

    report_sections = [
        "Generated VLAN CLI Commands:\n" + "\n".join(ios_commands),
    ]

    if validation_errors:
        report_sections.append("Validation Warnings:\n" + "\n".join(validation_errors))

    if apply_ssh:
        target = config.get("target", {})
        ok, msg = apply_via_ssh_linux_lab(target, valid_vlans)
        status_line = f"[+] SSH Execution: {msg}" if ok else f"[-] SSH Execution Failed: {msg}"
        print(status_line)
        report_sections.append("SSH Execution Result:\n" + status_line)
        saved = save_report(reports_dir, "apply", "\n\n".join(report_sections))
    else:
        print("[*] Dry-run complete. No changes pushed.")
        saved = save_report(reports_dir, "dry_run", "\n\n".join(report_sections))

    print(f"[+] Report saved to -> {saved}")


if __name__ == "__main__":
    run_day_13()
