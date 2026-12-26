# -*- coding: utf-8 -*-
"""手动注入 bot 名字钩子（自动注入失败时的兜底）。
用法：进入对局后运行  python inject_name_hook.py  （或双击 注入名字钩子.bat）"""
import ctypes, ctypes.wintypes as wt, os, shutil, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
GAME = r'D:\steam\steamapps\common\Battlefield 1'
EXPECT = bytes([0x4c, 0x89, 0x44, 0x24, 0x18, 0x4c, 0x89, 0x4c, 0x24, 0x20, 0x53, 0x55])

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.VirtualAllocEx.restype = wt.LPVOID
k32.VirtualAllocEx.argtypes = [wt.HANDLE, wt.LPVOID, ctypes.c_size_t, wt.DWORD, wt.DWORD]
k32.WriteProcessMemory.argtypes = [wt.HANDLE, wt.LPVOID, wt.LPCVOID, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.ReadProcessMemory.argtypes = [wt.HANDLE, wt.LPVOID, wt.LPVOID, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.CreateRemoteThread.restype = wt.HANDLE
k32.CreateRemoteThread.argtypes = [wt.HANDLE, wt.LPVOID, ctypes.c_size_t, wt.LPVOID, wt.LPVOID, wt.DWORD, wt.LPVOID]
k32.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
k32.GetModuleHandleW.restype = wt.HMODULE
k32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
k32.GetProcAddress.restype = wt.LPVOID
k32.GetProcAddress.argtypes = [wt.HMODULE, wt.LPCSTR]
k32.CloseHandle.argtypes = [wt.HANDLE]
psapi.EnumProcessModulesEx.argtypes = [wt.HANDLE, ctypes.POINTER(wt.HMODULE), wt.DWORD, ctypes.POINTER(wt.DWORD), wt.DWORD]
psapi.GetModuleBaseNameW.argtypes = [wt.HANDLE, wt.HMODULE, wt.LPWSTR, wt.DWORD]


def find_pid():
    import subprocess, re
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          "(Get-CimInstance Win32_Process | Where-Object {$_.Name -eq 'bf1_no_drm.exe'}).ProcessId"],
                         capture_output=True, text=True).stdout
    pids = [int(x) for x in re.findall(r'\d+', out)]
    return pids[0] if pids else 0


def loaded(pid, name):
    h = k32.OpenProcess(0x0410, False, pid)
    if not h:
        return False
    try:
        mods = (wt.HMODULE * 1024)()
        need = wt.DWORD()
        if not psapi.EnumProcessModulesEx(h, mods, ctypes.sizeof(mods), ctypes.byref(need), 0x03):
            return False
        for i in range(need.value // ctypes.sizeof(wt.HMODULE)):
            b = ctypes.create_unicode_buffer(260)
            psapi.GetModuleBaseNameW(h, mods[i], b, 260)
            if b.value.lower() == name.lower():
                return True
        return False
    finally:
        k32.CloseHandle(h)


def ready(pid):
    h = k32.OpenProcess(0x0410, False, pid)
    if not h:
        return False
    try:
        buf = ctypes.create_string_buffer(16)
        got = ctypes.c_size_t(0)
        if not k32.ReadProcessMemory(h, ctypes.c_void_p(0x180038510), buf, 12, ctypes.byref(got)):
            return False
        return got.value == 12 and buf.raw[:12] == EXPECT
    finally:
        k32.CloseHandle(h)


def main():
    src_names = os.path.join(ROOT, 'bot_names.txt')
    dst_names = os.path.join(GAME, 'bot_names.txt')
    if os.path.exists(src_names):
        shutil.copy2(src_names, dst_names)
        print('已同步名单到游戏目录')
    src_dll = os.path.join(ROOT, 'bf1_name_hook.dll')
    dst_dll = os.path.join(GAME, 'bf1_name_hook.dll')
    shutil.copy2(src_dll, dst_dll)
    pid = find_pid()
    if not pid:
        print('未找到游戏进程 bf1_no_drm.exe'); return
    if loaded(pid, 'bf1_name_hook.dll'):
        print('钩子已注入'); return
    if not ready(pid):
        print('目标函数还没就绪：请先进入对局（看到 HUD）再运行本脚本'); return
    h = k32.OpenProcess(0x1F0FFF, False, pid)
    b = (dst_dll + '\0').encode('utf-16-le')
    addr = k32.VirtualAllocEx(h, None, len(b), 0x3000, 0x04)
    w = ctypes.c_size_t(0)
    k32.WriteProcessMemory(h, addr, b, len(b), ctypes.byref(w))
    ll = k32.GetProcAddress(k32.GetModuleHandleW('kernel32.dll'), b'LoadLibraryW')
    th = k32.CreateRemoteThread(h, None, 0, ll, addr, 0, None)
    k32.WaitForSingleObject(th, 3000)
    k32.CloseHandle(th)
    k32.CloseHandle(h)
    print('注入完成，进入对局后用 !setbot 新增 bot 生效')


if __name__ == '__main__':
    main()
