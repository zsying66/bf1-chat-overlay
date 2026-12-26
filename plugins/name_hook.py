# -*- coding: utf-8 -*-
"""自动注入 bot 名字钩子 DLL（v0.4 局内 bot 名 = 名单里的名字）。
- 同步插件目录的 bot_names.txt 到游戏目录；
- 把 bf1_name_hook.dll 复制到游戏目录并注入游戏进程；
- 只在游戏启动后做一次，游戏退出后重新等待。"""
import ctypes, ctypes.wintypes as wt, os, re, shutil, time

PLUGIN = {'name': 'name_hook'}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_state = {'t': 0.0, 'last_pid': 0, 'done_pid': 0, 'logged': set()}

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.VirtualAllocEx.restype = wt.LPVOID
k32.VirtualAllocEx.argtypes = [wt.HANDLE, wt.LPVOID, ctypes.c_size_t, wt.DWORD, wt.DWORD]
k32.WriteProcessMemory.argtypes = [wt.HANDLE, wt.LPVOID, wt.LPCVOID, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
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


def _log(msg):
    try:
        with open(os.path.join(ROOT, 'overlay.log'), 'a', encoding='utf-8') as f:
            f.write(time.strftime('[%H:%M:%S] ') + msg + '\n')
    except Exception:
        pass


def _game_dir(ctx):
    g = ctx.cfg.get('game_dir') or ''
    if g and os.path.isdir(g):
        return g
    try:
        import winproc
        for pid in (winproc.game_pids() if hasattr(winproc, 'game_pids') else []):
            exe = winproc.exe_path(pid)
            if exe:
                return os.path.dirname(exe)
    except Exception:
        pass
    for c in (r'D:\steam\steamapps\common\Battlefield 1',
              r'D:\Steam\steamapps\common\Battlefield 1'):
        if os.path.isdir(c):
            return c
    return ''


def _pid(ctx):
    try:
        import winproc
        pids = winproc.game_pids() if hasattr(winproc, 'game_pids') else []
        return pids[0] if pids else 0
    except Exception:
        return 0



_EXPECT = bytes([0x4c,0x89,0x44,0x24,0x18,0x4c,0x89,0x4c,0x24,0x20,0x53,0x55])


def _hook_ready(pid):
    """游戏模块解包完成（目标函数 0x180038510 处已是预期序言）才允许注入。"""
    try:
        k32.ReadProcessMemory.argtypes = [wt.HANDLE, wt.LPVOID, wt.LPVOID, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        h = k32.OpenProcess(0x0410, False, pid)
        if not h:
            return False
        try:
            buf = ctypes.create_string_buffer(16)
            got = ctypes.c_size_t(0)
            if not k32.ReadProcessMemory(h, ctypes.c_void_p(0x180038510), buf, 12, ctypes.byref(got)):
                return False
            return got.value == 12 and buf.raw[:12] == _EXPECT
        finally:
            k32.CloseHandle(h)
    except Exception:
        return False


def _module_loaded(pid, name):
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


def _inject(pid, dll_path):
    h = k32.OpenProcess(0x1F0FFF, False, pid)
    if not h:
        return False
    try:
        b = (dll_path + '\0').encode('utf-16-le')
        addr = k32.VirtualAllocEx(h, None, len(b), 0x3000, 0x04)
        if not addr:
            return False
        w = ctypes.c_size_t(0)
        if not k32.WriteProcessMemory(h, addr, b, len(b), ctypes.byref(w)):
            return False
        ll = k32.GetProcAddress(k32.GetModuleHandleW('kernel32.dll'), b'LoadLibraryW')
        th = k32.CreateRemoteThread(h, None, 0, ll, addr, 0, None)
        if th:
            k32.WaitForSingleObject(th, 3000)
            k32.CloseHandle(th)
        return True
    finally:
        k32.CloseHandle(h)


def on_start(ctx):
    pass


def on_tick(ctx):
    now = time.time()
    if now - _state['t'] < 6:
        return
    _state['t'] = now
    pid = _pid(ctx)
    if not pid:
        _state['done_pid'] = 0
        return
    g = _game_dir(ctx)
    if not g:
        return
    # 1) 同步名字文件
    src_names = os.path.join(ROOT, 'bot_names.txt')
    dst_names = os.path.join(g, 'bot_names.txt')
    try:
        if os.path.exists(src_names):
            data = open(src_names, 'rb').read()
            old = open(dst_names, 'rb').read() if os.path.exists(dst_names) else b''
            if data != old:
                open(dst_names, 'wb').write(data)
                _log('name_hook: synced bot_names.txt to game dir (%d bytes)' % len(data))
    except Exception as e:
        _log('name_hook: sync names error %r' % (e,))
    # 2) 复制 DLL 到游戏目录并注入
    src_dll = os.path.join(ROOT, 'bf1_name_hook.dll')
    if not os.path.exists(src_dll):
        _log('name_hook: hook dll missing: %s' % src_dll)
        return
    dst_dll = os.path.join(g, 'bf1_name_hook.dll')
    try:
        if not os.path.exists(dst_dll) or open(dst_dll, 'rb').read() != open(src_dll, 'rb').read():
            shutil.copy2(src_dll, dst_dll)
    except Exception as e:
        _log('name_hook: copy dll error %r' % (e,))
        return
    if _module_loaded(pid, 'bf1_name_hook.dll'):
        if _state['done_pid'] != pid:
            _state['done_pid'] = pid
            _log('name_hook: already loaded in pid %d' % pid)
        return
    if not ctx.cfg.get('_in_match'):
        return  # 必须已真正进入对局（match_gate 确认），否则绝不注入
    if not _hook_ready(pid):
        return
    ok = _inject(pid, dst_dll)
    if ok:
        _state['done_pid'] = pid
        _log('name_hook: injected into pid %d' % pid)
    else:
        if pid not in _state['logged']:
            _state['logged'].add(pid)
            _log('name_hook: inject failed pid %d' % pid)
