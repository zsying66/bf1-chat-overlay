# -*- coding: utf-8 -*-
"""从 bf1stats.bin（SQLite）读取：当前地图、模式、我方队伍、玩家战绩。
v0.4 不再写 runtime/bots 日志，但这个库一直在更新，可以作为权威数据源。"""
import os, sqlite3, time

PLUGIN = {'name': 'stats_db'}
_state = {'t': 0.0, 'path': ''}

MAP_ATTACK = {
 '蒙特格拉帕': '義軍', '凡爾登高地': '德軍', '阿爾貢森林': '美軍', '亞眠': '英軍',
 '法歐堡': '英軍', '西奈沙漠': '鄂圖曼', '蘇伊士': '英軍', '阿奇貝': '英軍',
 '卡波雷托': '奧匈', '察里津': '紅軍', '加利西亞': '俄軍', '蘇瓦松': '法軍',
 '帕斯尚爾': '英軍', '索姆河': '英軍', '聖康坦疤痕': '德軍', '舞廳': '美軍',
 '阿爾比恩': '德軍', '赫爾戈蘭灣': '英軍', '沃爾加河畔': '紅軍', '布魯姆': '英軍',
 '尼維爾之夜': '法軍',
}

MAP_HINTS = [
    ('Forest', '阿爾貢森林'), ('Ballroom', '舞廳'), ('Chateau', '舞廳'),
    ('MountainFort', '蒙特格拉帕'), ('Argonne', '阿爾貢森林'), ('Somme', '索姆河'),
    ('Amiens', '亞眠'), ('Chateau', '舞廳'), ('Sinai', '西奈沙漠'), ('Desert', '西奈沙漠'),
    ('Suez', '蘇伊士'), ('FaoFort', '法歐堡'), ('Fao', '法歐堡'), ('Verdun', '凡爾登高地'),
    ('StQuentin', '聖康坦疤痕'), ('Ballroom', '舞廳'), ('Albion', '阿爾比恩'),
    ('Heligoland', '赫爾戈蘭灣'), ('Caporetto', '卡波雷托'), ('Tsaritsyn', '察里津'),
    ('Volga', '沃爾加河畔'), ('Galicia', '加利西亞'), ('Passchendaele', '帕斯尚爾'),
    ('Nivelle', '尼維爾之夜'), ('Brusilov', '布魯西洛夫'), ('River', '河口'),
    ('Rupture', '斷裂'), ('Lupkow', '盧普科夫'), ('MonteGrappa', '蒙特格拉帕'),
]


def _game_dir(ctx):
    g = ctx.cfg.get('game_dir')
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


def _map_name(level):
    if not level:
        return None
    for k, v in MAP_HINTS:
        if k.lower() in level.lower():
            return v
    return None


def on_tick(ctx):
    now = time.time()
    if now - _state['t'] < 6:
        return
    _state['t'] = now
    g = _game_dir(ctx)
    if not g:
        return
    p = os.path.join(g, 'bf1stats.bin')
    if not os.path.exists(p):
        return
    try:
        con = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=2)
        cur = con.cursor()
        row = cur.execute('select level, mode, team, kills, deaths, score from rounds where completed=0 order by rowid desc limit 1').fetchone()
        if not row:
            row = cur.execute('select level, mode, team, kills, deaths, score from rounds order by rowid desc limit 1').fetchone()
        con.close()
    except Exception:
        return
    if not row:
        return
    level, mode, team, kills, deaths, score = row
    ctx.cfg['_db_level'] = level or ''
    ctx.cfg['_db_team'] = team
    ctx.cfg['_db_score'] = score
    m = _map_name(level)
    if m and ctx.cfg.get('_map') != m:
        ctx.cfg['_map'] = m
        ctx.cfg['_map_ts'] = now
    if mode:
        md = 'ops' if ('Breakthrough' in mode or 'Operations' in mode or 'Rush' in mode) else 'conquest'
        if ctx.cfg.get('_mode') != md:
            ctx.cfg['_mode'] = md
            ctx.cfg['_mode_src'] = 'stats_db'
            ctx.cfg['_mode_ts'] = now
    # 攻防兜底：用「地图历史进攻方 + 我方阵营」推断（没有别的证据时）
    try:
        cur_fac = ctx.cfg.get('_faction')
        if cur_fac:
            ctx.cfg['_faction_last'] = cur_fac
        fac = cur_fac or ctx.cfg.get('_faction_last') or ''
        m2 = ctx.cfg.get('_map') or ''
        atk = MAP_ATTACK.get(m2)
        recent_side = now - float(ctx.cfg.get('_side_ts') or 0) < 120
        if fac and m2 and atk and not recent_side:
            sd = 'atk' if fac == atk else 'def'
            if ctx.cfg.get('_side') != sd:
                ctx.cfg['_side'] = sd
                ctx.cfg['_side_src'] = 'map+fac'
                ctx.cfg['_side_ts'] = now
    except Exception:
        pass
