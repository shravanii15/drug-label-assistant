"""Preflight guard: refuse to start a heavy job when the machine is tight.

Why it exists: this project runs on an everyday laptop with about 7 GB of RAM.
Heavy steps (local models, Spark, Docker) call require_headroom() first, so a
job stops with a clear message instead of freezing the computer.

It only reads system numbers. It changes nothing.
"""
from __future__ import annotations

import ctypes
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

GB = 1024**3

# Defaults for a heavy job (a 3B model needs about 2.5 GB on its own).
MIN_AVAILABLE_RAM_GB = 2.5
MIN_FREE_DISK_GB = 5.0


@dataclass(frozen=True)
class Headroom:
    available_ram_gb: float
    free_disk_gb: float


class NotEnoughHeadroom(RuntimeError):
    """Raised when RAM or disk is below the allowed minimum."""


def available_ram_gb() -> float:
    """RAM the OS can hand out now (includes cache it can reclaim)."""
    if sys.platform == "win32":
        class MemStatus(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = MemStatus()
        status.dwLength = ctypes.sizeof(MemStatus)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        return status.ullAvailPhys / GB
    # Linux (CI): MemAvailable is reported in kB.
    with open("/proc/meminfo", encoding="ascii") as handle:
        for line in handle:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024 / GB
    raise RuntimeError("Could not read available memory on this platform")


def read_headroom(path: str | Path = ".") -> Headroom:
    return Headroom(
        available_ram_gb=available_ram_gb(),
        free_disk_gb=shutil.disk_usage(Path(path)).free / GB,
    )


def check(
    headroom: Headroom,
    min_ram_gb: float = MIN_AVAILABLE_RAM_GB,
    min_disk_gb: float = MIN_FREE_DISK_GB,
) -> list[str]:
    """Return a list of problems. An empty list means it is safe to start."""
    problems = []
    if headroom.available_ram_gb < min_ram_gb:
        problems.append(
            f"Only {headroom.available_ram_gb:.1f} GB RAM available, "
            f"need {min_ram_gb:.1f} GB. Close Chrome and other apps first."
        )
    if headroom.free_disk_gb < min_disk_gb:
        problems.append(
            f"Only {headroom.free_disk_gb:.1f} GB disk free, need {min_disk_gb:.1f} GB."
        )
    return problems


def require_headroom(
    path: str | Path = ".",
    min_ram_gb: float = MIN_AVAILABLE_RAM_GB,
    min_disk_gb: float = MIN_FREE_DISK_GB,
) -> Headroom:
    headroom = read_headroom(path)
    problems = check(headroom, min_ram_gb, min_disk_gb)
    if problems:
        raise NotEnoughHeadroom(" ".join(problems))
    return headroom


if __name__ == "__main__":
    h = read_headroom(".")
    print(f"available RAM: {h.available_ram_gb:.2f} GB | free disk: {h.free_disk_gb:.1f} GB")
    issues = check(h)
    for issue in issues:
        print("STOP:", issue)
    sys.exit(1 if issues else 0)
