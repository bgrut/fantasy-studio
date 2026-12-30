"""The few things that differ between Windows, macOS and Linux, in one place (2026-12-30).

The backend spelled these out for Windows wherever they were needed: Blender under
C:\\Program Files, an engine's Python at venv\\Scripts\\python.exe, Explorer to show an
exported file, wmic and taskkill to stop a generation. On Windows every function here
gives what the code gave before; on the other two it gives that system's answer.

Imports nothing from the app, so config.py can use it.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"


def venv_python(venv_dir: Path | str) -> Path:
    """The Python of a virtual environment: Scripts\\python.exe on Windows, bin/python elsewhere."""
    v = Path(venv_dir)
    return v / "Scripts" / "python.exe" if IS_WINDOWS else v / "bin" / "python"


def blender_candidates() -> list[Path]:
    """Where Blender is installed by default on this system, newest first."""
    out: list[Path] = []
    if IS_WINDOWS:
        for root in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                     os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
            base = Path(root) / "Blender Foundation"
            try:
                if base.is_dir():
                    out += sorted(base.glob("Blender*/blender.exe"), reverse=True)
            except OSError:
                pass
    elif IS_MAC:
        for apps in (Path("/Applications"), Path.home() / "Applications"):
            try:
                if apps.is_dir():
                    out += sorted(apps.glob("Blender*.app/Contents/MacOS/Blender"), reverse=True)
            except OSError:
                pass
    else:
        out += [Path("/usr/bin/blender"), Path("/usr/local/bin/blender"),
                Path("/snap/bin/blender"), Path("/var/lib/flatpak/exports/bin/org.blender.Blender")]
    return out


def find_blender() -> str | None:
    """An installed Blender, or None: the default places first, then anything on PATH."""
    for c in blender_candidates():
        try:
            if c.exists():
                return str(c)
        except OSError:
            pass
    return shutil.which("blender")


def reveal_in_file_manager(path: Path | str) -> None:
    """Open the system's file manager with this file selected (its folder, where the
    file manager cannot select)."""
    p = Path(path)
    if IS_WINDOWS:
        subprocess.Popen(["explorer", f"/select,{p}"])
    elif IS_MAC:
        subprocess.Popen(["open", "-R", str(p)])
    else:
        subprocess.Popen(["xdg-open", str(p.parent if p.is_file() else p)])


def _list_processes() -> list[tuple[int, str, str]]:
    """Every running process as (pid, program name, command line). psutil where it is
    installed; otherwise the system's own listing."""
    try:
        import psutil
        rows = []
        for p in psutil.process_iter(["pid", "name", "cmdline"]):
            rows.append((int(p.info["pid"]), p.info["name"] or "", " ".join(p.info["cmdline"] or [])))
        return rows
    except ImportError:
        pass
    rows = []
    if IS_WINDOWS:
        # (wmic, which this used to call, is no longer part of Windows 11)
        out = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command",
             "Get-CimInstance Win32_Process | ForEach-Object { \"$($_.ProcessId)`t$($_.Name)`t$($_.CommandLine)\" }"],
            capture_output=True, text=True, timeout=30).stdout
        for line in out.splitlines():
            pid_s, _, rest = line.partition("\t")
            name, _, cmd = rest.partition("\t")
            if pid_s.strip().isdigit():
                rows.append((int(pid_s), name, cmd))
    else:
        out = subprocess.run(["ps", "-axo", "pid=,command="],
                             capture_output=True, text=True, timeout=10).stdout
        for line in out.splitlines():
            pid_s, _, cmd = line.strip().partition(" ")
            if pid_s.isdigit():
                rows.append((int(pid_s), os.path.basename(cmd.split(" ", 1)[0]), cmd))
    return rows


def kill_processes_matching(pattern: str, name_like: str = "python") -> int:
    """Stop every process whose program name contains name_like and whose command line
    matches the regular expression (case ignored). Returns how many were stopped."""
    import re
    rx = re.compile(pattern, re.I)
    killed = 0
    me = os.getpid()
    for pid, name, cmd in _list_processes():
        if pid == me or name_like.lower() not in name.lower() or not rx.search(cmd):
            continue
        try:
            if IS_WINDOWS:
                if subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                                  capture_output=True, timeout=5).returncode == 0:
                    killed += 1
            else:
                import signal
                os.kill(pid, signal.SIGKILL)
                killed += 1
        except (OSError, subprocess.SubprocessError):
            pass
    return killed
