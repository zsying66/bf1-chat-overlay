# -*- coding: utf-8 -*-
"""模式识别：用「营地兵数/票数+旗点数」交叉确认征服/行动，避免误判"""
import time, os

PLUGIN = {'name': 'mode_detect'}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_last = {'t': 0.0}


def _log(msg):
    try:
        with open(os.path.join(ROOT, 'overlay.log'), 'a', encoding='utf-8') as f:
            f.write(time.strftime('[%H:%M:%S] ') + msg + '\n')
    except Exception:
        pass


def on_tick(ctx):
    now = time.time()
    if now - _last['t'] < 2:
        return
    _last['t'] = now
    b = ctx.cfg.get('_battalions')
    tk = ctx.cfg.get('_battalion_tickets')
    flags = ctx.cfg.get('_flags') or []
    mode = None
    src = None
    # 有「剩餘營數」→ 必定是行動模式
    if isinstance(b, int) and 0 <= b <= 5:
        mode, src = 'ops', 'battalions'
    # 无营数、有票数、且旗点 >= 3 → 征服
    elif isinstance(tk, int) and tk > 0 and len(flags) >= 3:
        mode, src = 'conquest', 'tickets+flags'
    if ctx.cfg.get('_mode_src') == 'stats_db' and now - float(ctx.cfg.get('_mode_ts') or 0) < 60:
        return
    if mode and ctx.cfg.get('_mode') != mode:
        old = ctx.cfg.get('_mode')
        ctx.cfg['_mode'] = mode
        ctx.cfg['_mode_src'] = src
        ctx.cfg['_mode_ts'] = now
        _log('mode_change: %s -> %s (%s)' % (old, mode, src))
