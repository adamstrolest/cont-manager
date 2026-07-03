import subprocess
import re
import os
import time


def _run(args, timeout=10):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, r.stdout.strip(), r.stderr.strip()
    except subprocess.TimeoutExpired:
        return False, "", "Command timed out"
    except FileNotFoundError:
        return False, "", f"Command not found: {args[0]}"


_IS_ROOT = os.geteuid() == 0


def _run_escalated(args, timeout=10):
    if _IS_ROOT:
        ok, out, _ = _run(args, timeout=timeout)
        return out if ok else None

    askpass = None
    for prog in ["ksshaskpass", "ssh-askpass"]:
        path = subprocess.run(["which", prog], capture_output=True, text=True).stdout.strip()
        if path:
            askpass = path
            break

    # 1) Try sudo -n (non-interactive, uses cached credentials if available)
    try:
        r = subprocess.run(
            ["sudo", "-n"] + args, capture_output=True, text=True, timeout=timeout
        )
        if r.returncode == 0:
            return r.stdout.strip()
        if "a password is required" not in r.stderr.lower():
            return None
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass

    # 2) Try sudo -A with graphical askpass (if one is available)
    if askpass:
        try:
            r = subprocess.run(
                ["sudo", "-A"] + args,
                capture_output=True, text=True, timeout=timeout,
                env={**os.environ, "SUDO_ASKPASS": askpass},
            )
            if r.returncode == 0:
                return r.stdout.strip()
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

    # 3) Try pkexec (shows polkit auth dialog if agent is running)
    try:
        r = subprocess.run(
            ["pkexec"] + args, capture_output=True, text=True, timeout=timeout
        )
        if r.returncode == 0:
            return r.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass

    return None


def _run_root(args, timeout=15):
    if _IS_ROOT:
        ok, out, err = _run(args, timeout=timeout)
        return ok, out, err
    out = _run_escalated(args, timeout=timeout)
    if out is not None:
        return True, out, ""
    return False, "", "Root command failed (all escalation methods failed/timed out)"


def list_containers():
    ok, out, err = _run(["lxc-ls", "-1"], timeout=5)
    if not ok:
        out = _run_escalated(["lxc-ls", "-1"], timeout=5)
        if out is None:
            return []
    names = [n.strip() for n in out.splitlines() if n.strip()]
    containers = []
    for name in names:
        info = _container_info(name)
        containers.append(info)
    return containers


def _container_info(name):
    ok, out, err = _run(["lxc-info", "-n", name], timeout=5)
    if ok:
        return _parse_info(out, name)
    if "doesn't exist" in err.lower() or "not found" in err.lower():
        return {"name": name, "status": "Unknown", "ipv4": "", "distro": ""}
    out = _run_escalated(["lxc-info", "-n", name], timeout=5)
    if out is not None:
        return _parse_info(out, name)
    return {"name": name, "status": "Unknown", "ipv4": "", "distro": ""}


def _parse_info(out, name):
    state = "Unknown"
    ip = ""
    raw_distro = ""
    for line in out.splitlines():
        if ":" in line:
            key, val = line.split(":", 1)
            k = key.strip().lower()
            v = val.strip()
            if k == "state":
                state = v.upper()
            elif k == "ip":
                ip = v
            elif k == "distribution":
                raw_distro = v
    return {"name": name, "status": state, "ipv4": ip, "distro": _distro_key(raw_distro)}


def _distro_key(raw):
    raw = raw.lower().strip()
    if "alma" in raw: return "almalinux"
    if "alpine" in raw: return "alpine"
    if "alt" in raw: return "altlinux"
    if "arch" in raw: return "archlinux"
    if "centos" in raw: return "centos"
    if "debian" in raw: return "debian"
    if "devuan" in raw: return "devuan"
    if "fedora" in raw: return "fedora"
    if "gentoo" in raw: return "gentoo"
    if "kali" in raw: return "kali"
    if "opensuse" in raw or "suse" in raw: return "opensuse"
    if "openmandriva" in raw or "mandriva" in raw: return "openmandriva"
    if "oracle" in raw: return "oracle"
    if "rocky" in raw: return "rockylinux"
    if "slackware" in raw: return "slackware"
    if "ubuntu" in raw: return "ubuntu"
    if "void" in raw: return "voidlinux"
    return raw.replace("linux", "").replace("gnu", "").strip()


def _parse_image(image_str):
    parts = image_str.split(":")
    distro = parts[0] if parts else "ubuntu"
    release = parts[1] if len(parts) > 1 else ""
    return distro, release


def create_container(name, image, config=None):
    distro, release = _parse_image(image)
    arch = (config or {}).get("arch", "amd64")
    cmd = ["lxc-create", "-n", name, "-t", "download", "--",
           "-d", distro, "-a", arch]
    if release:
        cmd.extend(["-r", release])
    ok, out, err = _run_root(cmd, timeout=120)
    if not ok:
        return False, out or err

    if config:
        try:
            _apply_config(name, config)
        except Exception as e:
            return False, f"Config failed: {e}"

    return True, f"Container '{name}' created"


def _apply_config(name, config):
    config_file = f"/var/lib/lxc/{name}/config"
    mem_map = {"limits.memory": "lxc.cgroup.memory.limit_in_bytes"}
    cpu_map = {"limits.cpu": "lxc.cgroup.cpuset.cpus"}
    lines = []
    for k, v in config.items():
        lxc_key = mem_map.get(k) or cpu_map.get(k)
        if lxc_key:
            val = v.replace("MB", "M") if "memory" in k else v
            lines.append(f"{lxc_key} = {val}")
    if not lines:
        return
    body = "\n".join(lines)
    cmd = f"printf '# Container Manager config\\n{body}\\n' >> '{config_file}'"
    if _IS_ROOT:
        subprocess.run(["sh", "-c", cmd], timeout=30)
    else:
        subprocess.run(
            ["pkexec", "sh", "-c", cmd], timeout=30,
        )


def delete_container(name):
    ok, out, err = _run_root(["lxc-destroy", "-n", name, "-f"])
    return ok, out or err


def start_container(name):
    ok, out, err = _run_root(["lxc-start", "-n", name, "-d"])
    return ok, out or err


def stop_container(name):
    ok, out, err = _run_root(["lxc-stop", "-n", name])
    return ok, out or err


def container_shell(name):
    return ["lxc-attach", "-n", name, "--", "/bin/bash"]
