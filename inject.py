# -*- coding: utf-8 -*-
"""注入 DLL 到 BF1OFFLINE.exe"""
import ctypes, ctypes.wintypes as wt, sys, os, time
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.CreateRemoteThread.restype = wt.HANDLE
k32.GetModuleHandleW.restype = ctypes.c_void_p
k32.GetProcAddress.restype = ctypes.c_void_p

def pid_of():
    sys.path.insert(0, r'D:\战地1离线\BF1BOT-AI-Patch-v0.5.0-beta.1-win-x64\我的工具\聊天覆盖层-插件版')
    import winproc
    ps = winproc.find_pids('BF1OFFLINE.exe')
    return ps[0] if ps else 0

def main(dll_path):
    pid = pid_of()
    if not pid:
        print('game not running'); return 1
    h = k32.OpenProcess(0x1F0FFF, False, pid)
    if not h:
        print('OpenProcess failed', ctypes.get_last_error()); return 1
    k32.GetModuleHandleW.restype = ctypes.c_void_p
    k32.GetProcAddress.restype = ctypes.c_void_p
    k32.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    k32.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
    k32.GetModuleHandleW.restype = ctypes.c_void_p
    llama = k32.GetProcAddress(k32.GetModuleHandleW('kernel32.dll'), b'LoadLibraryW')
    if not llama:
        print('LoadLibraryW addr fail'); return 1
    buf = (dll_path.encode('utf-16-le') + b'\x00\x00')
    mem = k32.VirtualAllocEx(h, None, len(buf), 0x3000, 0x04)
    if not mem:
        print('VirtualAllocEx failed'); return 1
    written = ctypes.c_size_t()
    k32.WriteProcessMemory(h, ctypes.c_void_p(mem), buf, len(buf), ctypes.byref(written))
    tid = wt.DWORD()
    th = k32.CreateRemoteThread(h, None, 0, ctypes.c_void_p(llama), ctypes.c_void_p(mem), 0, ctypes.byref(tid))
    if not th:
        print('CreateRemoteThread failed', ctypes.get_last_error()); return 1
    k32.WaitForSingleObject(th, 5000)
    print('injected ok pid', pid, 'tid', tid.value)
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else r'D:\work\hook\hook_probe.dll'))