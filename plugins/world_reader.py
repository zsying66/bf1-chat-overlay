# -*- coding: utf-8 -*-
"""世界读取器：把当前能读到的局内状态汇总输出（旗点/兵力/计时/地图/阵营/玩家/双脑计数器）"""
import ctypes, ctypes.wintypes as wt, json, os, glob, time

PLUGIN = {'name': 'world_reader'}
_state = {'t': 0.0}
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.ReadProcessMemory.argtypes=[wt.HANDLE,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_size_t)]

def _read(pid, va, n):
    h = k32.OpenProcess(0x0410, False, pid)
    if not h:
        return None
    b = ctypes.create_string_buffer(n); g = ctypes.c_size_t()
    ok = k32.ReadProcessMemory(h, ctypes.c_void_p(va), b, n, ctypes.byref(g))
    ctypes.windll.kernel32.CloseHandle(h)
    return b.raw[:g.value] if ok else None

def on_tick(ctx):
    now = time.time()
    if now - _state['t'] < 20.0:
        return
    _state['t'] = now
    try:
        import sys
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if root not in sys.path:
            sys.path.insert(0, root)
        import winproc
        ps = winproc.game_pids() if hasattr(winproc, 'game_pids') else winproc.find_pids('BF1OFFLINE.exe')
        pid = ps[0] if ps else 0
    except Exception:
        pid = 0
    parts = ['map=%r' % ctx.cfg.get('_map'), 'side=%r' % ctx.cfg.get('_side'),
             'flags=%r' % ctx.cfg.get('_flags'), 'tickets=%r' % ctx.cfg.get('_battalion_tickets'),
             'elapsed=%r' % ctx.cfg.get('_time_elapsed'), 'battalions=%r' % ctx.cfg.get('_battalions')]
    if pid:
        try:
            fs = glob.glob(r'D:\战地1离线\更智能\backups\vehicle_state_%d.json' % pid)
            if fs:
                j = json.load(open(fs[0], encoding='utf-8'))
                va = int(j['shared_va'], 16)
                d = _read(pid, va, 0x60)
                if d and len(d) >= 0x60:
                    vals = [int.from_bytes(d[i:i+4], 'little') for i in range(0, 0x60, 4)]
                    parts.append('veh=%r' % vals[:20])
        except Exception:
            pass
        try:
            fs = glob.glob(r'D:\战地1离线\更智能\backups\brain_state_%d.json' % pid)
            if fs:
                j = json.load(open(fs[0], encoding='utf-8'))
                va = int(j['shared_state_va'])
                d = _read(pid, va, 0x40)
                if d and len(d) >= 0x40:
                    vals = [int.from_bytes(d[i:i+4], 'little') for i in range(0x30, 0x40, 4)]
                    parts.append('brain=%r' % vals)
        except Exception:
            pass
    try:
        with open(os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as f:
            f.write(time.strftime('[%H:%M:%S] ') + 'world: ' + ' | '.join(parts) + '\n')
    except Exception:
        pass
