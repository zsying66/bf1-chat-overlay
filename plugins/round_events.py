# -*- coding: utf-8 -*-
"""回合事件 v4：
- 开局 CCB 每局只一次（按 bots json 的 level_generation 识别新局，门控闪烁不重触发）
- 快结束时（计时器 < 60 秒）大家发 gg/冲锋
"""
import json, os, time

PLUGIN = {'name': 'round_events'}
CHORUS_START = ['CCB', '衝了', 'C C B', '上啊', '走了', '出發', 'C C B！']
CHORUS_END = ['gg', 'GG', 'gg wp', 'GG WP', 'gg', '打得不錯']
LAST_MIN = ['最後一分鐘！', 'gg 快結束了', '衝最後一波', 'gg wp']
PUSH = ['全隊衝點！', '別守了，衝！', '壓上去', '拿點！', '推進去', '別停']
_state = {'gen': None, 't_gen': 0.0, 'ccb': True, 'gg': True, 'last_push': 0.0}

def _gen(ctx):
    try:
        fs = [os.path.join(ctx.reports, n) for n in os.listdir(ctx.reports) if n.startswith('bots_') and n.endswith('.json')]
        if not fs:
            return None
        p = max(fs, key=os.path.getmtime)
        if time.time() - os.path.getmtime(p) > 30:
            return None
        return json.load(open(p, encoding='utf-8')).get('level_generation')
    except Exception:
        return None

def _chorus(ctx, pool, count=6):
    ids = list(ctx.app.name_map.keys()) or [0]
    for _ in range(count):
        idx = ctx.rnd.choice(ids)
        ctx.say(ctx.name_of(idx), ctx.rnd.choice(pool), 'team')

def on_tick(ctx):
    if ctx.cfg.get('war_mode', True):
        return
    now = time.time()
    # 以"地图"作为一场的标识：行动模式换营不重开 CCB
    mp = ctx.cfg.get('_map')
    if mp and mp != _state.get('map'):
        _state['map'] = mp
        _state['ccb'] = False
        _state['gg'] = False
        _state['t_gen'] = now
    in_match = bool(ctx.cfg.get('_in_match', False))
    # 只在"从非对局进入对局"时重置 CCB，且开局 15 秒后、且计时器很小才算开局
    if in_match and not _state.get('was_in', False):
        _state['t_enter'] = now
        _state['t_gen'] = now
    if _state.get('was_in') and not in_match and not _state['gg'] and now - _state.get('t_enter', now) > 300:
        _state['gg'] = True
        ids = list(ctx.app.name_map.keys()) or [0]
        for _ in range(2):
            i = ctx.rnd.choice(ids)
            ctx.say(ctx.name_of(i), ctx.rnd.choice(['gg', 'GG', 'gg wp']), 'team')
    _state['was_in'] = in_match
    elapsed0 = ctx.cfg.get('_time_elapsed')
    if in_match and not _state['ccb'] and now - _state.get('t_enter', now) > 15:
        _state['ccb'] = True
        _chorus(ctx, CHORUS_START, 6)
    # 顶部计时器方向自适应：变大=已进行时间；变小=剩余时间
    tv = ctx.cfg.get('_time_elapsed')
    if isinstance(tv, (int, float)):
        prev = _state.get('prev_t')
        _state['prev_t'] = tv
        if prev is not None:
            if tv > prev + 3:
                _state['tmode'] = 'up'
            elif tv < prev - 3:
                _state['tmode'] = 'down'
        mode = _state.get('tmode')
        if in_match and not _state['gg'] and mode:
            # 已进行时间：15 分钟后算末段（不同模式时长不同，用保守阈值）
            if (mode == 'up' and tv >= 900) or (mode == 'down' and tv <= 240):
                _state['gg'] = True
                ids = list(ctx.app.name_map.keys()) or [0]
                i = ctx.rnd.choice(ids)
                ctx.say(ctx.name_of(i), ctx.rnd.choice(['快結束了', '這把要結束了', '再撐一下']), 'team')
    # 局内催冲锋
    tk = ctx.cfg.get('_battalion_tickets')
    tv2 = ctx.cfg.get('_time_elapsed')
    late = (isinstance(tv2, (int, float)) and tv2 >= 600) or (isinstance(tk, int) and 0 < tk <= 150)
    if in_match and late and now - _state['t_gen'] > 300 and now - _state['last_push'] > 240:
        _state['last_push'] = now
        ids = list(ctx.app.name_map.keys()) or [0]
        for _ in range(2):
            idx = ctx.rnd.choice(ids)
            ctx.say(ctx.name_of(idx), ctx.rnd.choice(PUSH), 'team')