# -*- coding: utf-8 -*-
"""Shared DPI-aware screen capture helpers for the BF1 chat overlay.

Battlefield 1 renders through Direct3D, so PrintWindow(..., PW_RENDERFULLCONTENT)
returns an all-black bitmap for the game window.  Capture from the desktop
instead (Pillow ImageGrab) and crop to the real, foreground game window.

The overlay process must call enable_dpi_awareness() before creating Tk.  On a
150% scaled display an unaware process sees a 2560x1600 game window as
1707x1067; all window coordinates and the text drawn on the overlay would then
be scaled twice.
"""
import ctypes
import ctypes.wintypes as wt
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

u32 = ctypes.WinDLL('user32', use_last_error=True)

u32.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
u32.FindWindowW.restype = wt.HWND
u32.IsWindowVisible.argtypes = [wt.HWND]
u32.IsWindowVisible.restype = wt.BOOL
u32.IsIconic.argtypes = [wt.HWND]
u32.IsIconic.restype = wt.BOOL
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
u32.GetWindowRect.restype = wt.BOOL
u32.GetForegroundWindow.restype = wt.HWND
u32.GetAncestor.argtypes = [wt.HWND, wt.UINT]
u32.GetAncestor.restype = wt.HWND
u32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
u32.GetWindowThreadProcessId.restype = wt.DWORD
u32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
u32.GetWindowTextW.restype = ctypes.c_int
u32.EnumWindows.restype = wt.BOOL

_DPI_TRIED = False
_DPI_RESULT = False


def enable_dpi_awareness():
    """Make this process per-monitor DPI aware (physical-pixel coordinates)."""
    global _DPI_TRIED, _DPI_RESULT
    if _DPI_TRIED:
        return _DPI_RESULT
    _DPI_TRIED = True
    try:
        fn = u32.SetProcessDpiAwarenessContext
        fn.argtypes = [ctypes.c_void_p]
        fn.restype = wt.BOOL
        if fn(ctypes.c_void_p(-4 & ((1 << (ctypes.sizeof(ctypes.c_void_p) * 8)) - 1))):
            _DPI_RESULT = True
            return True
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
        _DPI_RESULT = True
        return True
    except Exception:
        pass
    try:
        if u32.SetProcessDPIAware():
            _DPI_RESULT = True
            return True
    except Exception:
        pass
    return False


def dpi_awareness_state():
    """Return the Win10+ DPI awareness value (2 = per-monitor aware)."""
    try:
        shcore = ctypes.windll.shcore
        val = ctypes.c_int(-1)
        if shcore.GetProcessDpiAwareness(None, ctypes.byref(val)) == 0:
            return val.value
    except Exception:
        pass
    return -1


def game_pids():
    try:
        import winproc
        return list(winproc.game_pids())
    except Exception:
        return []


def _candidate_windows():
    """All visible top-level windows, scored by area, as (area, hwnd, title)."""
    out = []
    pids = set(game_pids())
    if not pids:
        return out
    CB = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def _cb(hwnd, _lp):
        try:
            if not u32.IsWindowVisible(hwnd) or u32.IsIconic(hwnd):
                return True
            pid = wt.DWORD(0)
            u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value not in pids:
                return True
            r = wt.RECT()
            if not u32.GetWindowRect(hwnd, ctypes.byref(r)):
                return True
            area = max(0, r.right - r.left) * max(0, r.bottom - r.top)
            if area < 800 * 400:
                return True
            buf = ctypes.create_unicode_buffer(260)
            u32.GetWindowTextW(hwnd, buf, 260)
            out.append((area, hwnd, buf.value))
        except Exception:
            pass
        return True

    try:
        u32.EnumWindows(CB(_cb), 0)
    except Exception:
        pass
    out.sort(reverse=True)
    return out


def find_game_hwnd():
    """Locate the BF1 main game window (title may be localized)."""
    enable_dpi_awareness()
    for title in ('Battlefield™ 1', 'Battlefield 1'):
        try:
            hwnd = u32.FindWindowW(None, title)
            if hwnd and u32.IsWindowVisible(hwnd):
                return hwnd
        except Exception:
            pass
    cands = _candidate_windows()
    return cands[0][1] if cands else None


def get_game_rect(hwnd=None):
    if hwnd is None:
        hwnd = find_game_hwnd()
    if not hwnd:
        return None
    r = wt.RECT()
    if not u32.GetWindowRect(hwnd, ctypes.byref(r)):
        return None
    if r.right - r.left < 800 or r.bottom - r.top < 400:
        return None
    return (r.left, r.top, r.right, r.bottom)


def game_is_foreground(hwnd=None):
    """True when the foreground window belongs to a BF1 game process."""
    if hwnd is None:
        hwnd = find_game_hwnd()
    if not hwnd:
        return False
    fg = u32.GetForegroundWindow()
    if not fg:
        return False
    if fg == hwnd or u32.GetAncestor(fg, 2) == hwnd:
        return True
    try:
        pid = wt.DWORD(0)
        u32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
        return pid.value in set(game_pids())
    except Exception:
        return False


def grab_game_image(require_foreground=True, hwnd=None):
    """Capture the game window from the desktop; return a PIL RGB image.

    Returns None when the game is absent/minimized/not foreground (when
    require_foreground is True), or when screen capture is unavailable.
    """
    enable_dpi_awareness()
    try:
        if hwnd is None:
            hwnd = find_game_hwnd()
        if not hwnd or u32.IsIconic(hwnd):
            return None
        if require_foreground and not game_is_foreground(hwnd):
            return None
        rect = get_game_rect(hwnd)
        if not rect:
            return None
        from PIL import ImageGrab
        img = ImageGrab.grab(bbox=rect, all_screens=True).convert('RGB')
        w = rect[2] - rect[0]
        h = rect[3] - rect[1]
        if img.size != (w, h):
            # A bbox clipped by the virtual desktop: keep only the available
            # pixels instead of silently stretching the wrong region.
            if img.width < 800 or img.height < 400:
                return None
            img = img.crop((0, 0, min(w, img.width), min(h, img.height)))
        return img
    except Exception:
        return None


def image_is_blank(img):
    """True for an all-black/all-white capture (OCR/capture failure)."""
    try:
        ex = img.convert('RGB').getextrema()
        return all(lo == hi for lo, hi in ex)
    except Exception:
        return True


if __name__ == '__main__':
    enable_dpi_awareness()
    print('dpi_state=%r' % (dpi_awareness_state(),))
    print('pids=%r' % (game_pids(),))
    print('hwnd=%r rect=%r' % (find_game_hwnd(), get_game_rect()))
