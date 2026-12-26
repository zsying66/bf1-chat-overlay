# -*- coding: utf-8 -*-
"""通用事件嗅探：跟踪最新 runtime_*.log，识别事件名，写入 runtime_events.txt 供适配。
目前能直接利用的事件（有则触发，没有就跳过）：
- 击杀 / 交战：native_kill、kill、damage
- 聊天：chat、chat_message、say
- 无线电请求：radio、request、ammo、medic、supply
- 标记：spot、mark、qmark
- 军衔/奖励：rank、promotion、award、unlock
- 战局：tickets、flag、battalion、behemoth、round
"""
import json, os, re, time

PLUGIN = {'name': 'log_events'}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNTIME = os.path.join(ROOT, 'runtime_events.txt')
_state = {'path': '', 'pos': 0, 'names': set(), 'last_scan': 0.0, 'rt_t': 0.0}
EV = re.compile(r'^\s*ms=(\d+)\s+thread=(\d+)\s+([A-Za-z0-9_]+)\s*(.*)$')


def _reports_dir(ctx):
    gd = ctx.cfg.get('game_dir')
    if not gd:
        try:
            import winproc
            for pid in (winproc.game_pids() if hasattr(winproc, 'game_pids') else winproc.find_pids('BF1OFFLINE.exe')):
                exe = winproc.exe_path(pid)
                if exe:
                    gd = os.path.dirname(exe)
                    break
        except Exception:
            pass
    cands = [os.path.join(gd, 'reports')] if gd else []
    cands += [r'D:\steam\steamapps\common\Battlefield 1\reports',
              r'D:\Steam\steamapps\common\Battlefield 1\reports',
              r'D:\战地1离线\reports']
    for c in cands:
        if c and os.path.isdir(c):
            return c
    return ''


def _newest_log(rep):
    best, best_t = '', 0
    try:
        for f in os.listdir(rep):
            if f.startswith('runtime_') and f.endswith('.log'):
                p = os.path.join(rep, f)
                t = os.path.getmtime(p)
                if t > best_t:
                    best, best_t = p, t
    except Exception:
        pass
    return best


def _discover(name, raw):
    if name in _state['names']:
        return
    _state['names'].add(name)
    try:
        with open(RUNTIME, 'a', encoding='utf-8') as f:
            f.write('%s | %s\n' % (name, raw[:160]))
    except Exception:
        pass


def _dispatch(ctx, name, rest):
    low = name.lower()
    try:
        q = ctx.cfg.setdefault('_log_events', [])
        q.append((time.time(), name, rest[:200]))
        if len(q) > 80:
            del q[:40]
        # 聊天
        if 'chat' in low and ('"' in rest or 'text=' in rest):
            m = re.search(r'"([^"\\]{2,120})"', rest) or re.search(r'text=([^\s]+)', rest)
            if m:
                chat = ctx.cfg.setdefault('_game_chat', [])
                chat.append((time.time(), name, m.group(1)))
                if len(chat) > 40:
                    del chat[:20]
        # 无线电请求
        if any(k in low for k in ('radio', 'request')) or ('ammo' in rest.lower() or 'medic' in rest.lower()):
            ctx.cfg['_last_request'] = (time.time(), name, rest[:120])
    except Exception:
        pass


def on_start(ctx):
    rep = _reports_dir(ctx)
    _state['path'] = _newest_log(rep)
    try:
        _state['pos'] = os.path.getsize(_state['path']) if _state['path'] else 0
    except Exception:
        _state['pos'] = 0
    try:
        with open(RUNTIME, 'a', encoding='utf-8') as f:
            f.write('\n==== %s start, reports=%s, log=%s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), rep, _state['path']))
    except Exception:
        pass


def on_tick(ctx):
    now = time.time()
    if now - _state['last_scan'] < 1.0:
        return
    _state['last_scan'] = now
    # 每 15 秒重新找最新日志（换局会新建文件）
    if now - _state['rt_t'] > 15:
        _state['rt_t'] = now
        rep = _reports_dir(ctx)
        if rep:
            ctx.cfg.setdefault('game_dir', ctx.cfg.get('game_dir'))
        newp = _newest_log(rep) if rep else ''
        if newp and newp != _state['path']:
            _state['path'] = newp
            _state['pos'] = 0
    p = _state['path']
    if not p:
        return
    try:
        size = os.path.getsize(p)
        if size < _state['pos']:
            _state['pos'] = 0
        if size == _state['pos']:
            return
        with open(p, 'r', encoding='utf-8', errors='replace') as f:
            f.seek(_state['pos'])
            chunk = f.read(200000)
            _state['pos'] = f.tell()
    except Exception:
        return
    for line in chunk.splitlines():
        m = EV.match(line)
        if not m:
            continue
        _discover(m.group(3), line)
        if any(k in m.group(3).lower() for k in ('chat', 'kill', 'radio', 'request', 'spot', 'rank', 'award', 'ticket', 'flag', 'battalion', 'behemoth')):
            _dispatch(ctx, m.group(3), m.group(4))
