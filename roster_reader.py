# -*- coding: utf-8 -*-
"""Read the live BF1 (misaka v0.5.x) player roster from game memory.

The offline server keeps a JSON array of its *current* players in small
private heap regions:

    "players":[{"personaId":"...","displayName":"...","teamId":1,"bot":false},...]

During a server join, partially-built copies with fewer players (even
BF1Bot_01 style placeholders) are visible too.  The completed roster has
all bots renamed and is the one with the most real bot names.  Reading only
small private regions makes a scan much faster than walking every byte of
the process address space.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import hashlib
import json
import os
import re
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)


PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010
MEM_COMMIT = 0x1000
MEM_PRIVATE = 0x20000
PAGE_READWRITE = 0x04
PAGE_WRITECOPY = 0x08
PAGE_EXECUTE_READWRITE = 0x40
PAGE_EXECUTE_WRITECOPY = 0x80
READABLE_WRITABLE = (PAGE_READWRITE, PAGE_WRITECOPY, PAGE_EXECUTE_READWRITE, PAGE_EXECUTE_WRITECOPY)

# Roster builders observed on misaka v0.5.1 have regions from 0x41000 to
# 0xd8000 bytes.  Keep a margin; this subset is ~1.2 GB, while the whole
# process is ~6 GB and mostly large engine allocations.
MIN_REGION = 0x40000
MAX_REGION = 0x100000
MARKER = b'"players":['
OBJ_RE = re.compile(
    rb'\{\s*"personaId"\s*:\s*"(\d+)"\s*,\s*"displayName"\s*:\s*("(?:[^"\\]|\\.)*")\s*,'
    rb'\s*"teamId"\s*:\s*(\d+)\s*,\s*"bot"\s*:\s*(true|false)\s*\}'
)
PLACEHOLDER_RE = re.compile(r'^BF1Bot_(?:\d+)$', re.I)


class MBI(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wt.DWORD),
        ("PartitionId", wt.WORD),
        ("RegionSize", ctypes.c_size_t),
        ("State", wt.DWORD),
        ("Protect", wt.DWORD),
        ("Type", wt.DWORD),
    ]


_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
_k32.OpenProcess.restype = wt.HANDLE
_k32.CloseHandle.argtypes = [wt.HANDLE]
_k32.CloseHandle.restype = wt.BOOL
_k32.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
_k32.VirtualQueryEx.restype = ctypes.c_size_t
_k32.ReadProcessMemory.argtypes = [
    wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)
]
_k32.ReadProcessMemory.restype = wt.BOOL


def _read_region(h, base, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t()
    if not _k32.ReadProcessMemory(h, ctypes.c_void_p(base), buf, size, ctypes.byref(got)):
        return b""
    return buf.raw[:got.value]


def _iter_regions(h):
    """Yield (base, size) for small readable+writable private regions."""
    addr = 0
    m = MBI()
    while _k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(m), ctypes.sizeof(m)):
        base = int(m.BaseAddress or 0)
        size = int(m.RegionSize or 0)
        if (
            m.State == MEM_COMMIT
            and m.Type == MEM_PRIVATE
            and m.Protect in READABLE_WRITABLE
            and MIN_REGION <= size <= MAX_REGION
        ):
            yield base, size
        nxt = base + size
        if nxt <= addr or nxt >= 0x7FFFFFFFFFFF:
            break
        addr = nxt


def _parse_arrays(blob):
    """Return every complete roster array in this memory blob."""
    found = []
    pos = 0
    while True:
        i = blob.find(MARKER, pos)
        if i < 0:
            break
        p = i + len(MARKER)
        arr = []
        complete = False
        while True:
            m = OBJ_RE.match(blob, p)
            if not m:
                break
            raw_name = m.group(2).decode("ascii", "replace")
            try:
                name = json.loads(raw_name)
            except Exception:
                break
            name = str(name).strip()
            if not name or len(name) > 64 or any(ord(ch) < 32 for ch in name):
                break
            arr.append({
                "personaId": m.group(1).decode("ascii"),
                "displayName": name,
                "teamId": int(m.group(3)),
                "bot": m.group(4) == b"true",
            })
            p = m.end()
            if p < len(blob) and blob[p:p + 1] == b",":
                p += 1
                continue
            if p < len(blob) and blob[p:p + 1] == b"]":
                complete = True
            break
        if complete and len(arr) >= 2:
            # Real JSON arrays have unique persona identifiers and both
            # bots and the human account.
            ids = {p0["personaId"] for p0 in arr}
            if len(ids) == len(arr) and any(p0["bot"] for p0 in arr) and any(not p0["bot"] for p0 in arr):
                found.append((i, arr))
        pos = i + len(MARKER)
    return found


def _signature(arr):
    return tuple((p["personaId"], p["displayName"], p["teamId"], bool(p["bot"])) for p in arr)


def _score(arr):
    real_bots = sum(1 for p in arr if p["bot"] and not PLACEHOLDER_RE.match(p["displayName"]))
    placeholders = sum(1 for p in arr if p["bot"] and PLACEHOLDER_RE.match(p["displayName"]))
    return (real_bots, len(arr), -placeholders)


def _summarize(arr, extra=None):
    real_bots = [p for p in arr if p["bot"] and not PLACEHOLDER_RE.match(p["displayName"])]
    humans = [p for p in arr if not p["bot"]]
    by_team = {1: [], 2: []}
    for p in real_bots:
        by_team.setdefault(p["teamId"], []).append(p)
    sig = _signature(arr)
    out = {
        "players": arr,
        "playerCount": len(arr),
        "botCount": len(real_bots),
        "placeholderCount": sum(1 for p in arr if p["bot"] and PLACEHOLDER_RE.match(p["displayName"])),
        "human": humans[0] if humans else None,
        "human_team": humans[0]["teamId"] if humans else 0,
        "by_team": by_team,
        "signature": hashlib.sha1(repr(sig).encode("utf-8")).hexdigest()[:16],
        "ts": time.time(),
    }
    if extra:
        out.update(extra)
    return out


def scan(pid=None, include_all=False, hint_bases=None):
    """Scan a running BF1 process and return its best current roster.

    Returns a dict with players/by_team/botCount/signature (or None when
    no roster is present).  `include_all=True` adds a list of distinct
    candidate summaries useful for diagnostics.
    """
    if not pid:
        return None
    h = _k32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, int(pid))
    if not h:
        return None
    try:
        candidates = {}
        regions = []
        total_bytes = 0
        targets = []
        if hint_bases:
            # Re-read only the heap regions that held the roster last time.
            # This is a few milliseconds instead of a 2+ second full scan.
            m = MBI()
            for base in hint_bases:
                if _k32.VirtualQueryEx(h, ctypes.c_void_p(int(base)), ctypes.byref(m), ctypes.sizeof(m)):
                    size = int(m.RegionSize or 0)
                    if (
                        (int(m.BaseAddress or 0)) == int(base)
                        and m.State == MEM_COMMIT
                        and m.Type == MEM_PRIVATE
                        and m.Protect in READABLE_WRITABLE
                        and MIN_REGION <= size <= MAX_REGION
                    ):
                        targets.append((int(base), size))
        if not targets:
            targets = list(_iter_regions(h))
        for base, size in targets:
            blob = _read_region(h, base, size)
            total_bytes += len(blob)
            if not blob:
                continue
            arrs = _parse_arrays(blob)
            if arrs:
                regions.append((base, size))
            for offset, arr in arrs:
                sig = _signature(arr)
                if sig not in candidates:
                    candidates[sig] = {
                        "arr": arr,
                        "regions": set(),
                        "offset": offset,
                        "hits": 0,
                    }
                candidates[sig]["regions"].add(base)
                candidates[sig]["hits"] += 1
        if not candidates:
            return None
        ranked = sorted(candidates.items(), key=lambda kv: _score(kv[1]["arr"]), reverse=True)
        best_sig, best = ranked[0]
        result = _summarize(best["arr"], {
            "pid": int(pid),
            "regions": sorted(best["regions"]),
            "copies": best["hits"],
            "candidateCount": len(ranked),
        })
        if include_all:
            result["candidates"] = []
            for sig, item in ranked:
                summary = _summarize(item["arr"], {
                    "regions": sorted(item["regions"]),
                    "copies": item["hits"],
                    "score": _score(item["arr"]),
                })
                summary.pop("players", None)
                summary.pop("by_team", None)
                summary["playerCount"] = len(item["arr"])
                result["candidates"].append(summary)
        return result
    finally:
        try:
            _k32.CloseHandle(h)
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, default=0)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    pid = args.pid
    if not pid:
        try:
            import winproc
            pids = winproc.game_pids()
            pid = pids[0] if pids else 0
        except Exception as exc:
            print("game pid detection failed: %r" % (exc,))
            pid = 0
    t0 = time.time()
    got = scan(pid, include_all=args.all)
    elapsed = time.time() - t0
    if args.json:
        print(json.dumps(got, ensure_ascii=False))
        return
    if not got:
        print("no roster (pid=%s, %.2fs)" % (pid, elapsed))
        return
    print("pid=%s elapsed=%.2fs bots=%d humans=%d sig=%s copies=%d regions=%s candidates=%d" % (
        pid, elapsed, got["botCount"], len(got["players"]) - got["botCount"],
        got["signature"], got["copies"], [hex(x) for x in got["regions"]], got["candidateCount"]))
    for team in sorted(got["by_team"]):
        names = [p["displayName"] for p in got["by_team"][team]]
        print("team %s (%d): %s" % (team, len(names), ", ".join(names)))
    if args.all:
        for c in got.get("candidates", []):
            print("candidate bots=%d total=%d placeholders=%d copies=%d sig=%s" % (
                c["botCount"], c["playerCount"], c["placeholderCount"], c["copies"], c["signature"]))


if __name__ == "__main__":
    main()
