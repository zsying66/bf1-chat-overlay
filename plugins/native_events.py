# -*- coding: utf-8 -*-
"""原生事件：读 hook DLL 写的 events4.log，把伤害事件变成聊天"""
import json, os, time

PLUGIN = {'name': 'native_events'}
LOG = r'D:\work\hook\events4.log'
_state = {'pos': 0, 'last': 0.0, 'last_line': 0.0}

VICTIM_LINES = ['{v} 你怎麼被打成這樣', '{v} 又送一個', '{v} 在幹嘛', '{v} 撐住', '{v} 倒了']
KILL_LINES = ['{a} 打得不錯', '{a} 收人頭', '{v} 被 {a} 打掉了', '{a} 這發準']
ENV_LINES = ['{v} 被炸飛了', '{v} 踩到什麼了', '{v} 死於環境']

def on_start(ctx):
    try:
        _state['pos'] = os.path.getsize(LOG)
    except Exception:
        _state['pos'] = 0

def on_tick(ctx):
    if ctx.cfg.get('war_mode', True):
        return
    if not ctx.cfg.get('_in_match', True):
        return
    now = time.time()
    if now - _state['last'] < 1.0:
        return
    _state['last'] = now
    try:
        size = os.path.getsize(LOG)
        if size <= _state['pos']:
            if size < _state['pos']:
                _state['pos'] = size
            return
        with open(LOG, 'r', encoding='utf-8', errors='replace') as f:
            f.seek(_state['pos'])
            for line in f:
                _state['pos'] += len(line.encode('utf-8', 'replace'))
                line = line.strip()
                if not line or '"damage"' not in line:
                    continue
                try:
                    ev = json.loads(line)
                except Exception:
                    continue
                if now - _state['last_line'] < 20.0 or ctx.rnd.random() > 0.05:
                    continue
                idx = int(ev.get('idx', -1))
                a1 = int(ev.get('a1', -1))
                if idx < 0 or idx > 120:
                    continue
                victim = ctx.name_of(idx)
                if a1 in (-1, 0xFFFFFFFF):
                    text = ctx.rnd.choice(['誰丟的雷', '這都能炸到我', '又沒了'])
                else:
                    attacker = ctx.name_of(a1)
                    if a1 == idx:
                        text = ctx.rnd.choice(['我又沒了', '別打了'])
                    else:
                        text = ctx.rnd.choice([
                            '被打殘了', '這槍法離譜', '差點就沒了', '誰在打我',
                            '{a} 你等著', '又栽在 {a} 手裡',
                        ])
                        text = text.format(a=attacker)
                ctx.say(victim, text, 'team')
                _state['last_line'] = now
    except Exception:
        pass