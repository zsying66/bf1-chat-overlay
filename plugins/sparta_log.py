# -*- coding: utf-8 -*-
"""从 runtime 日志读 sparta.activated：地图与模式（无需前台/截图）"""
import os, time, json, re

PLUGIN = {'name': 'sparta_log'}
_state = {'pos': 0, 'file': None}

LEVEL_MAP = [
 ('Amiens', '亞眠'), ('Argonne', '阿爾貢森林'), ('Forest', '阿爾貢森林'), ('Chateau', '舞廳'),
 ('Scar', '聖康坦疤痕'), ('FaoFortress', '法奧堡壘'), ('Fao', '法奧堡壘'),
 ('MountainFort', '蒙特格拉帕'), ('Grappa', '蒙特格拉帕'), ('Verdun', '凡爾登高地'),
 ('Fields', '蘇瓦松'), ('Soissons', '蘇瓦松'), ('Valley', '加利西亞'), ('Galicia', '加利西亞'),
 ('Ravines', '溝壑'), ('Volga', '沃爾加河畔'), ('Beachhead', '阿奇貝'), ('CapeHelles', '阿奇貝'),
 ('Desert', '西奈沙漠'), ('Sinai', '西奈沙漠'), ('Suez', '蘇伊士'), ('Alps', '阿爾卑斯'),
 ('Tsaritsyn', '察里津'), ('Albion', '阿爾比恩'), ('Heligoland', '赫爾戈蘭灣'),
 ('Somme', '索姆河'), ('Passchendaele', '帕斯尚爾'), ('Caporetto', '卡波雷托'),
 ('Rupture', '斷裂'), ('Ruins', '廢墟'), ('Frontend', ''),
]

def _newest():
    rep = r'D:\Steam\steamapps\common\Battlefield 1\reports'
    try:
        fs = [os.path.join(rep, n) for n in os.listdir(rep) if n.startswith('runtime_') and n.endswith('.log')]
        if not fs:
            return None
        return max(fs, key=os.path.getmtime)
    except Exception:
        return None

def on_start(ctx):
    f = _newest()
    if not f:
        return
    _state['file'] = f
    _state['pos'] = os.path.getsize(f)
    # 回溯最后 400KB，找最近一次非 Frontend 的 sparta.activated
    try:
        size = _state['pos']
        start = max(0, size - 400 * 1024)
        with open(f, 'r', encoding='utf-8', errors='replace') as fh:
            fh.seek(start)
            data = fh.read()
        import re as _re
        for m in _re.finditer(r'sparta\.activated.*?(\{.*?\})', data):
            pass
        for line in data.splitlines()[::-1]:
            if 'sparta.activated' not in line:
                continue
            m1 = re.search(r'"levelName"\s*:\s*"([^"]+)"', line)
            if not m1:
                continue
            lvl = m1.group(1)
            if 'Frontend' in lvl:
                continue
            for key, name in LEVEL_MAP:
                if key.lower() in lvl.lower() and name:
                    ctx.cfg['_map'] = name
                    break
            break
    except Exception:
        pass

def on_tick(ctx):
    now = time.time()
    f = _newest()
    if not f:
        return
    if f != _state['file']:
        _state['file'] = f
        _state['pos'] = 0
    try:
        size = os.path.getsize(f)
        if size <= _state['pos']:
            return
        with open(f, 'r', encoding='utf-8', errors='replace') as fh:
            fh.seek(_state['pos'])
            for line in fh:
                _state['pos'] += len(line.encode('utf-8', 'replace'))
                if 'sparta.activated' not in line:
                    continue
                m1 = re.search(r'"levelName"\s*:\s*"([^"]+)"', line)
                m2 = re.search(r'"gameMode"\s*:\s*"([^"]+)"', line)
                if not m1:
                    continue
                lvl = m1.group(1)
                mode = m2.group(1) if m2 else ''
                if mode:
                    ctx.cfg['_mode'] = 'ops' if ('Operations' in mode or 'Breakthrough' in mode) else 'conquest'
                if not lvl:
                    continue
                for key, name in LEVEL_MAP:
                    if key.lower() in lvl.lower():
                        if not name:
                            break
                        if ctx.cfg.get('force_map'):
                            break
                        if ctx.cfg.get('_map') != name:
                            ctx.cfg['_map'] = name
                            ctx.cfg['_new_match_ts'] = now
                            try:
                                root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                                with open(os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as fh2:
                                    fh2.write(time.strftime('[%H:%M:%S] ') + 'sparta_log: %s (%s)\n' % (name, lvl))
                            except Exception:
                                pass
                        break
    except Exception:
        pass