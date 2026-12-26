# -*- coding: utf-8 -*-
"""上下文插件：从日志解析 地图 / 回合阶段 / 战斗强度，供其它插件使用

写入 ctx.cfg 的共享键：
  _map      当前地图中文名（未知则 None）
  _phase    回合阶段（0 热身 / 2 进行中 / 3 结束）
  _intensity 最近 30 秒击杀数（用于调节闲聊频率）
"""
import re, time

PLUGIN = {'name': 'context'}
LEVEL_MAP = {
    'MP_MountainFort': '蒙特格拉帕', 'MP_FaoFortress': '法奧堡壘', 'MP_Chateau': '城堡',
    'MP_Scar': '索姆河', 'MP_Fields': '帕斯尚爾', 'MP_Amiens': '亞眠',
    'MP_ArgonneForest': '阿貢森林', 'MP_Soissons': '蘇瓦松', 'MP_BallroomBlitz': '舞廳',
    'MP_Suez': '蘇伊士', 'MP_SinaiDesert': '西奈沙漠', 'MP_StQuentinScar': '聖康坦',
    'MP_MonteGrappa': '蒙特格拉帕', 'MP_NivelleNights': '尼維爾之夜', 'MP_Rupture': '突破',
    'MP_Tsardom': '沙皇', 'MP_Albion': '阿爾比恩', 'MP_VolgaRiver': '伏爾加河',
}
_state = {'phase': None, 'kills': []}

def on_tick(ctx):
    now = time.time()
    for line in ctx.log_lines():
        if 'sparta.activated' in line and 'levelName' in line:
            m = re.search(r'"levelName":"([^"]+)"', line)
            if m:
                key = m.group(1).split('/')[-1]
                name = LEVEL_MAP.get(key)
                if name:
                    ctx.cfg['_map'] = name
        elif 'native_round_phase' in line:
            m = re.search(r'phase=(\d+)', line)
            if m:
                phase = int(m.group(1))
                prev = _state['phase']
                _state['phase'] = phase
                if prev != phase:
                    if phase == 0:
                        ctx.say(ctx.rnd.choice(ctx.names), '開局了，走了', 'team')
                    elif phase == 3:
                        ctx.say(ctx.rnd.choice(ctx.names), '這局結束了', 'team')
        elif 'native_kill' in line:
            _state['kills'].append(now)
    _state['kills'] = [t for t in _state['kills'] if now - t <= 30]
    ctx.cfg['_intensity'] = len(_state['kills'])