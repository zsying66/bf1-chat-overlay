# -*- coding: utf-8 -*-
"""读 bf1_ai_brain.dll 的 SharedState 计数器，产生"交火/安静"事件聊天"""
import ctypes, ctypes.wintypes as wt, json, os, time

PLUGIN = {'name': 'brain_state'}
_OFF = {'shots': 0xAC, 'ray_blocked': 0xB0, 'takeovers': 0x88, 'aggro_evt': 0x104, 'contact': 0xE8}
_HOT = ['交火沒停過', '對面壓上來了', '火力太猛了', '打不動，換邊', '掩護我！', '他們在衝']
_QUIET = ['怎麼突然安靜了', '人呢？', '對面退了？', '有點太安靜了']
_state = {'pid': 0, 't': 0.0, 'prev': None}

def _bots(reports):
    try:
        fs = [os.path.join(reports, n) for n in os.listdir(reports) if n.startswith('bots_') and n.endswith('.json')]
        if not fs: return None
        p = max(fs, key=os.path.getmtime)
        if time.time() - os.path.getmtime(p) > 30: return None
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return None

def _state_va(pid):
    for root in (r'D:\战地1离线\更智能\backups',):
        try:
            p = os.path.join(root, 'brain_state_%d.json' % pid)
            if os.path.exists(p):
                j = json.load(open(p, encoding='utf-8'))
                return int(j.get('shared_state_va', 0)), int(j.get('pid', 0))
        except Exception:
            pass
    return 0, 0

def on_tick(ctx):
    if ctx.cfg.get('war_mode', True):
        return
    if not ctx.cfg.get('_in_match', True):
        return
    now = time.time()
    if now - _state['t'] < 4.0:
        return
    _state['t'] = now
    j = _bots(ctx.reports)
    if not j:
        return
    pid = int(j.get('pid', 0))
    va, spid = _state_va(pid)
    if not va or spid != pid:
        return
    try:
        k32 = ctypes.WinDLL('kernel32', use_last_error=True)
        h = k32.OpenProcess(0x0410, False, pid)
        buf = ctypes.create_string_buffer(0x200); got = ctypes.c_size_t()
        if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, 0x200, ctypes.byref(got)):
            return
        d = buf.raw
        if d[0:4] != b'1NRB':
            return
        cur = {k: int.from_bytes(d[o:o+4], 'little') for k, o in _OFF.items()}
    except Exception:
        return
    prev = _state['prev']
    _state['prev'] = cur
    if prev is None:
        return
    shots = cur['shots'] - prev['shots']
    blocked = cur['ray_blocked'] - prev['ray_blocked']
    if shots > 120 and ctx.rnd.random() < 0.35:
        ids = list(ctx.app.name_map.keys()) or [0]
        for _ in range(ctx.rnd.choice([1, 2])):
            i = ctx.rnd.choice(ids)
            ctx.say(ctx.name_of(i), ctx.rnd.choice(_HOT), 'team')
    elif shots < 10 and blocked < 5 and ctx.rnd.random() < 0.08:
        i = ctx.rnd.choice(list(ctx.app.name_map.keys()) or [0])
        ctx.say(ctx.name_of(i), ctx.rnd.choice(_QUIET), 'team')