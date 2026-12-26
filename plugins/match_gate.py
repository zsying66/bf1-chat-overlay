# -*- coding: utf-8 -*-
"""对局门控 v3：进程存在即允许聊天；HUD OCR 只作为额外证据记录。

旧版用 PrintWindow 抓 Direct3D 画面得到全黑图，又要求“12 秒内 OCR 成功”
才算在对局，导致进游戏后所有主动聊天插件永久静默。现在以 BF1 游戏进程
作为可靠的主信号（BF1ChatOverlay 只在游戏运行时显示），同时保留 OCR 时间
戳供统计/诊断；force_match=False 仍可强制关闭聊天。
"""
import os
import time

PLUGIN = {'name': 'match_gate'}
_state = {'t': 0.0, 'in_match': None}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _log(msg):
    try:
        with open(os.path.join(ROOT, 'overlay.log'), 'a', encoding='utf-8') as f:
            f.write(time.strftime('[%H:%M:%S] ') + msg + '\n')
    except Exception:
        pass


def on_tick(ctx):
    now = time.time()
    if now - _state['t'] < 2.0:
        return
    _state['t'] = now
    force = ctx.cfg.get('force_match')
    running = False
    pids = []
    try:
        import winproc
        pids = winproc.game_pids() if hasattr(winproc, 'game_pids') else winproc.find_pids('bf1_no_drm.exe')
        running = bool(pids)
    except Exception as e:
        # 进程枚举失败时不允许把聊天永久关掉
        running = True
        _log('match_gate process check error: %r' % (e,))
    now2 = time.time()
    ts1 = ctx.cfg.get('_tickets_ts')
    ts2 = ctx.cfg.get('_timer_ts')
    tickets_fresh = isinstance(ts1, (int, float)) and now2 - ts1 < 12
    timer_fresh = isinstance(ts2, (int, float)) and now2 - ts2 < 12
    if force is not None:
        in_match = bool(force)
        source = 'force_match'
    elif not running:
        in_match = False
        source = 'not_running'
    else:
        # 主信号：游戏进程存在。OCR 可用时只作诊断信息，不参与阻断。
        in_match = True
        source = 'hud_ocr' if (tickets_fresh or timer_fresh) else 'process_fallback'
    prev = _state['in_match']
    _state['in_match'] = in_match
    ctx.cfg['_in_match'] = in_match
    ctx.cfg['_match_source'] = source
    if prev is None or prev != in_match:
        _log('match_gate in_match=%s running=%s pids=%r tickets_fresh=%s timer_fresh=%s source=%s'
             % (in_match, running, pids, tickets_fresh, timer_fresh, source))
