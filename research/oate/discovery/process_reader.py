"""Minimal Windows read-only process access for OATE G01.

This module deliberately contains no WriteProcessMemory, injection or DLL APIs.
It is importable on non-Windows hosts so tests can exercise safety validation.
"""

from __future__ import annotations

import ctypes
import math
import os
import struct
from dataclasses import dataclass
from typing import Any

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_VM_READ = 0x0010
MEM_COMMIT = 0x1000
PAGE_NOACCESS = 0x01
PAGE_GUARD = 0x100
TH32CS_SNAPPROCESS = 0x00000002
TH32CS_SNAPMODULE = 0x00000008
TH32CS_SNAPMODULE32 = 0x00000010
MAX_READ = 4096
MAX_ADDRESS_32 = 0x100000000


@dataclass(frozen=True)
class ProcessInfo:
    pid: int
    name: str
    path: str | None


class ReadOnlyProcess:
    """A bounded read-only process handle with explicit cleanup."""

    def __init__(self, pid: int, handle: int, path: str | None):
        self.pid = pid
        self._handle = handle
        self.path = path

    @classmethod
    def open(cls, pid: int) -> "ReadOnlyProcess":
        if os.name != "nt":
            raise OSError("OATE process access requires Windows")
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle = kernel.OpenProcess(
            PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, False, pid
        )
        if not handle:
            raise OSError(ctypes.get_last_error(), "OpenProcess failed")
        path = query_path(handle)
        return cls(pid, handle, path)

    def close(self) -> None:
        if self._handle:
            ctypes.windll.kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            ctypes.windll.kernel32.CloseHandle.restype = ctypes.c_int
            ctypes.windll.kernel32.CloseHandle(self._handle)
            self._handle = 0

    def __enter__(self) -> "ReadOnlyProcess":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def read(self, address: int, size: int) -> bytes:
        if not self._handle:
            raise RuntimeError("process handle is closed")
        if address < 0 or size < 1 or size > MAX_READ:
            raise ValueError("bounded reads require 1..4096 bytes")
        if not readable_region(self._handle, address, size):
            raise OSError("requested range is not a committed readable region")
        out = ctypes.create_string_buffer(size)
        copied = ctypes.c_size_t()
        ctypes.windll.kernel32.ReadProcessMemory.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_size_t,
            ctypes.POINTER(ctypes.c_size_t),
        ]
        ctypes.windll.kernel32.ReadProcessMemory.restype = ctypes.c_int
        ok = ctypes.windll.kernel32.ReadProcessMemory(
            self._handle, ctypes.c_void_p(address), out, size, ctypes.byref(copied)
        )
        if not ok or copied.value != size:
            raise OSError(ctypes.get_last_error(), "ReadProcessMemory failed")
        return out.raw

    def read_float32(self, address: int) -> float:
        value = struct.unpack("<f", self.read(address, 4))[0]
        if not math.isfinite(value):
            raise ValueError("non-finite float")
        return value

    def readable_regions(self, limit: int = MAX_ADDRESS_32):
        """Yield committed readable ranges without reading their contents."""
        if not self._handle:
            raise RuntimeError("process handle is closed")

        class MBI(ctypes.Structure):
            _fields_ = [
                ("base", ctypes.c_void_p),
                ("allocation", ctypes.c_void_p),
                ("protect", ctypes.c_ulong),
                ("size", ctypes.c_size_t),
                ("state", ctypes.c_ulong),
                ("protect2", ctypes.c_ulong),
                ("type", ctypes.c_ulong),
            ]

        address = 0x10000
        while address < limit:
            info = MBI()
            got = ctypes.windll.kernel32.VirtualQueryEx(
                self._handle,
                ctypes.c_void_p(address),
                ctypes.byref(info),
                ctypes.sizeof(info),
            )
            if not got or not info.size or not info.base:
                break
            base = int(info.base)
            size = int(info.size)
            protection = info.protect & 0xFF
            if (
                info.state == MEM_COMMIT
                and protection not in (PAGE_NOACCESS, PAGE_GUARD)
                and base + size > base
            ):
                yield base, size
            address = max(address + 0x1000, base + size)


def query_path(handle: int) -> str | None:
    if os.name != "nt":
        return None
    size = ctypes.c_ulong(32768)
    buf = ctypes.create_unicode_buffer(size.value)
    if ctypes.windll.kernel32.QueryFullProcessImageNameW(
        handle, 0, buf, ctypes.byref(size)
    ):
        return buf.value
    return None


def readable_region(handle: int, address: int, size: int) -> bool:
    if os.name != "nt":
        return False

    class MBI(ctypes.Structure):
        _fields_ = [
            ("base", ctypes.c_void_p),
            ("allocation", ctypes.c_void_p),
            ("protect", ctypes.c_ulong),
            ("size", ctypes.c_size_t),
            ("state", ctypes.c_ulong),
            ("protect2", ctypes.c_ulong),
            ("type", ctypes.c_ulong),
        ]

    info = MBI()
    got = ctypes.windll.kernel32.VirtualQueryEx(
        handle, ctypes.c_void_p(address), ctypes.byref(info), ctypes.sizeof(info)
    )
    if not got or info.state != MEM_COMMIT:
        return False
    protection = info.protect & 0xFF
    if protection in (PAGE_NOACCESS, PAGE_GUARD):
        return False
    base = int(info.base)
    return address >= base and address + size <= base + int(info.size)


def process_by_name(name: str = "Oblivion.exe") -> list[ProcessInfo]:
    """Enumerate matching processes without opening them for writing."""
    if os.name != "nt":
        return []

    class Entry(ctypes.Structure):
        _fields_ = [
            ("size", ctypes.c_ulong),
            ("usage", ctypes.c_ulong),
            ("pid", ctypes.c_ulong),
            ("heap", ctypes.c_void_p),
            ("modules", ctypes.c_ulong),
            ("threads", ctypes.c_ulong),
            ("parent", ctypes.c_ulong),
            ("priority", ctypes.c_long),
            ("flags", ctypes.c_ulong),
            ("exe", ctypes.c_wchar * 260),
        ]

    kernel = ctypes.windll.kernel32
    snapshot = kernel.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snapshot in (0, -1):
        return []
    entry = Entry()
    entry.size = ctypes.sizeof(Entry)
    found: list[ProcessInfo] = []
    try:
        ok = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
        while ok:
            if entry.exe.casefold() == name.casefold():
                path = None
                try:
                    with ReadOnlyProcess.open(entry.pid) as proc:
                        path = proc.path
                except OSError:
                    pass
                found.append(ProcessInfo(entry.pid, entry.exe, path))
            ok = kernel.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel.CloseHandle(snapshot)
    return found


def module_base(pid: int, name: str = "Oblivion.exe") -> int | None:
    """Return a matching module base from a Toolhelp snapshot."""
    if os.name != "nt":
        return None

    class Module(ctypes.Structure):
        _fields_ = [
            ("size", ctypes.c_ulong),
            ("module", ctypes.c_ulong),
            ("pid", ctypes.c_ulong),
            ("global_usage", ctypes.c_ulong),
            ("process_usage", ctypes.c_ulong),
            ("base", ctypes.c_void_p),
            ("base_size", ctypes.c_ulong),
            ("handle", ctypes.c_void_p),
            ("name", ctypes.c_wchar * 256),
            ("path", ctypes.c_wchar * 260),
        ]

    kernel = ctypes.windll.kernel32
    snapshot = kernel.CreateToolhelp32Snapshot(
        TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid
    )
    if snapshot in (0, -1):
        return None
    entry = Module()
    entry.size = ctypes.sizeof(Module)
    try:
        ok = kernel.Module32FirstW(snapshot, ctypes.byref(entry))
        while ok:
            if entry.name.casefold() == name.casefold():
                return int(entry.base)
            ok = kernel.Module32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel.CloseHandle(snapshot)
    return None
