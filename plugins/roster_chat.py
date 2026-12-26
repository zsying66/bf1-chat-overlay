# -*- coding: utf-8 -*-
"""真实名册聊天插件。

与旧版随机人机名/全局乱喷插件不同：
  * 说话者只从游戏内存里当前真实的 AI 玩家名册中选择；
  * 每句话先确定说话 AI 的 teamId，再按「攻方 / 守方」生成对应语义的台词；
  * 显示 ［攻方］ / ［守方］ 频道标签，名字保持游戏内原名；
  * 名册完成且稳定、攻守识别成功之后才开始说话。
"""
import ctypes
import json
import os
import random
import re
import sys
import threading
import time

PLUGIN = {'name': 'roster_chat', 'version': 3}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
if PLUGIN_DIR not in sys.path:
    sys.path.insert(0, PLUGIN_DIR)

import roster_content
import roster_stats
import roster_mood
import roster_live
import roster_deck

STATUS_FILE = os.path.join(ROOT, 'roster_status.json')
PLACEHOLDER_RE = re.compile(r'^BF1Bot_(?:\d+)$', re.I)


# ---------------- 台词：只写符合该阵营当前战场职责的内容 ----------------
ATK_SOLO = [
    "兄弟们，别蹲了，跟我压上去！",
    "这个点快拿下了，继续冲，别给他们喘气的机会！",
    "我从侧翼绕过去，你们正面吸引火力！",
    "手榴弹准备，清完掩体就往前推！",
    "他们防线快散了，压进战壕！",
    "别怕火力，冲进掩体就是我们的了！",
    "炮击马上到，炸完一起冲点！",
    "狙击手在二楼，先压住他我们再上！",
    "支援兵给点弹药，我要冲进去了！",
    "别在出生点待着，都往目标点压！",
    "坦克开路了，步兵跟着上！",
    "他们只剩一点兵力了，别停，冲进去！",
    "刚才那波没冲下来，补好状态再来一次！",
    "谁去把侧门炸开？我们从后面打进去！",
    "医疗兵跟我走，边冲边救人！",
    "这波必须拿下，所有人往前顶！",
    "别让他们修工事，趁现在压上去！",
    "敌军火力点在那里，先敲掉它！",
    "我扔烟雾了，趁现在冲过空档！",
    "跟我一起喊：冲！冲！冲！",
    "前面缺口打开了，所有人涌进去！",
    "别退，退一步就更难打了，继续上！",
    "敌人换弹了，现在冲出去！",
    "把集束手雷扔进去，门口就通了！",
    "我们已经踩进点了，围住它把它占下来！",
    "对面在修防线，别让他们得逞，压进去！",
    "左边有敌人，先清掉再继续推进！",
    "别管后面，目标点就在前面，冲！",
]

DEF_SOLO = [
    "守住这个点，谁也别退！",
    "敌人从侧翼摸过来了，快回防！",
    "别追出去，先站住点位！",
    "把门口封死，不让他们进来！",
    "补给兵给点弹药，我们还得顶一阵！",
    "他们压上来了，架好机枪！",
    "注意左翼，敌人在包抄！",
    "工事修好了，大家进掩体！",
    "别急着反攻，先把眼前的点守稳！",
    "他们坦克快到了，反坦克炮准备好！",
    "医疗兵拉我一下，我还能守！",
    "敌人进点了，快把他们清出去！",
    "手榴弹扔门口，别让人冲进来！",
    "我们还有兵力，死顶也别放点！",
    "支援马上到，再守住十秒！",
    "狙击手盯住那条巷子，别让他们探头！",
    "谁去把侧门的豁口堵上？",
    "他们冲了一波，打完这波还会来，别松懈！",
    "敌人占了上风也别慌，守住等增援！",
    "机枪换弹，掩护我一下！",
    "别站成一排，散开守各个入口！",
    "他们快没兵力了，再守住这一波就赢！",
    "敌人放烟了，注意步坦协同，别让他们摸进来！",
    "回点回点！敌人绕到我们后面了！",
    "把伤员拉起来，我们还得守到这一轮结束！",
    "前面压力大也绝不能退，这里丢了就完了！",
    "他们退了，别追！回来把防线补好！",
    "所有人回防，目标点里还有敌人！",
    "稳住，别让这一波冲垮防线！",
    "我在门口架枪，你们补好位置！",
]

# 同阵营协作对话：[(角色, 台词), ...]
ATK_DIALOGS = [
    [
        ("atk", "前面这个点火力太猛了，谁从侧翼绕一下？"),
        ("atk", "我去绕，你们正面帮我吸引火力。"),
        ("atk", "好，烟幕一扔大家就跟我上！"),
    ],
    [
        ("atk", "我倒在前面的弹坑里了，医疗兵能看到我吗？"),
        ("atk", "看到了，坚持一下，我贴着掩体过去。"),
        ("atk", "拉起来了，谢了兄弟，我继续冲！"),
    ],
    [
        ("atk", "弹药快打光了，谁身上还有多的？"),
        ("atk", "我这儿有，过来拿。"),
        ("atk", "好，拿完一起冲点！"),
    ],
    [
        ("atk", "他们机枪点还没清掉，这么冲太吃亏了。"),
        ("atk", "我先用手雷炸掉它。"),
        ("atk", "炸完我数三下，大家一起上！"),
    ],
    [
        ("atk", "他们防线在往后退，别让他们重新站住！"),
        ("atk", "我这边快没子弹了，谁补一下？"),
        ("atk", "最后一波，冲进去把点占完！"),
    ],
]

DEF_DIALOGS = [
    [
        ("def", "门口快撑不住了，谁还能回防？"),
        ("def", "我回来了，从右边楼梯上去。"),
        ("def", "好，一起把手雷扔出去！"),
    ],
    [
        ("def", "弹药不够了，补给兵在哪？"),
        ("def", "来了，弹匣和手雷都有。"),
        ("def", "先给机枪手补满，他得一直压着门口。"),
    ],
    [
        ("def", "左边围墙被炸开了！"),
        ("def", "我过去补位，你们盯住正面。"),
        ("def", "别让敌人从缺口进来！"),
    ],
    [
        ("def", "我受伤了，医疗兵！"),
        ("def", "到了，先进掩体别露头。"),
        ("def", "扶我起来，我还能守这个窗口。"),
    ],
    [
        ("def", "他们退了，要不要追？"),
        ("def", "别追，回来把工事补好！"),
        ("def", "下一波肯定还会来，守住这个点！"),
    ],
]

# 攻守对话：同一段对话中双方都会出现，但每句只由对应职责的真实AI发言。
MIXED_DIALOGS = [
    [
        ("atk", "对面的，这个点我们拿定了！"),
        ("def", "想拿点？先问过我们手里的枪！"),
        ("atk", "嘴硬没用，弟兄们已经压上来了！"),
        ("def", "来多少我们守多少，放马过来！"),
    ],
    [
        ("atk", "我们炮火已经覆盖目标点了，准备冲！"),
        ("def", "炮停了就给我回位，别让烟后面的敌人钻进来！"),
        ("atk", "烟还没散，我们已经摸到门口了！"),
        ("def", "门口有人，手榴弹准备！"),
    ],
    [
        ("atk", "侧翼小队已经到他们背后了，正面一起压！"),
        ("def", "后门有敌人！二队回防，快！"),
        ("atk", "他们乱了，趁现在冲进去！"),
        ("def", "回点回点！守住别退！"),
    ],
    [
        ("atk", "这波我们损失不小，还上不上？"),
        ("def", "他们快退了，再顶一分钟！"),
        ("atk", "不撤，等医疗兵救起来继续冲！"),
        ("def", "守住！别给他们重新集结的机会！"),
    ],
    [
        ("atk", "听说你们守得很稳？"),
        ("def", "稳不稳，你过来试试就知道。"),
        ("atk", "好啊，我们马上就到。"),
        ("def", "来吧，子弹管够。"),
    ],
]

# 更口语、带火气的攻防台词。仍然一句只属于攻方或守方，不把守方的话安到攻方头上。
ATK_SOLO += [
    "需要弹药！谁给我补一匣？",
    "需要救援！医疗兵能不能看看我？",
    "谁有医疗包？我扛不住了。",
]

DEF_SOLO += [
    "需要弹药！我这儿快空了！",
    "需要救援！我倒门口了！",
    "需要医疗包！谁顺手丢一个？",
]

ATK_HOT_SOLO = [
    "都别蹲了行不行？这个点还想不想拿？",
    "又没人进点？你们是来观光的吗？",
    "支援兵呢？弹药呢？我都快空枪了！",
    "说了绕侧翼，怎么全挤在正面？",
    "这都冲不下来？对面是有多难打？",
    "就差一口气了，能不能别这时候退？",
    "谁又在后面架狙？点里根本没人！",
    "每次复活都在这磨蹭，我真是服了。",
    "对面都踩脸上了，还在等什么？",
    "烟都扔了，怎么没人跟？",
    "算了，我自己进去，你们继续看戏。",
    "别抢人头了行不行？先把点拿下来！",
    "医疗兵是看不见我还是怎么的？",
    "刚才那波明明能下，谁又掉头跑了？",
    "赶紧补状态上来，别让我一个人挨打！",
    "这种局也能打成这样，真有点上火。",
]

DEF_HOT_SOLO = [
    "回防啊！点都快没了还在外面晃？",
    "说了别追别追，非追出去，现在好了吧？",
    "弹药呢？我这儿一梭子都打光了！",
    "医疗兵能不能看我一眼？我倒多久了？",
    "侧翼又空了！到底谁在看那条路？",
    "都挤一个口子干嘛？别的入口不要了？",
    "别只顾着打枪，进去踩点行不行？",
    "这都守不住？对面才几个人啊。",
    "谁又把门口让开了？我刚补好的位置！",
    "稳住行不行，别一被炸就往后退。",
    "我都倒三回了，你们还在那瞄？",
    "刚才明明能清掉，谁在那里等什么？",
    "再退就没地方退了，都给我顶住！",
    "别喊了，喊有用吗？赶紧回点里来！",
    "真服了，手雷都扔脚下了还没人散开。",
    "不是我急，这波再丢就真没得打了。",
]

ATK_HOT_DIALOGS = [
    [
        ("atk", "都说了从我这边过，你们怎么还挤在正面？"),
        ("atk", "前面机枪封死了，想送是不是？"),
        ("atk", "行行行，我从左边再绕一次，掩护一下啊！"),
    ],
    [
        ("atk", "支援兵呢？我子弹都快打光了！"),
        ("atk", "喊什么喊，我这不正在跑过来吗？"),
        ("atk", "快点，再晚一步我就得用枪托了。"),
    ],
    [
        ("atk", "你刚才怎么不进点？"),
        ("atk", "我进去就倒了，谁给我补一枪？"),
        ("atk", "得，下一波我先上，你们看清楚点行不行。"),
    ],
    [
        ("atk", "这都第三个烟了，怎么还在原地？"),
        ("atk", "前面火力这么猛，硬冲啊？"),
        ("atk", "那不然呢？再磨蹭点都让他们修好了！"),
    ],
    [
        ("atk", "医疗兵就在后面，怎么不救我？"),
        ("atk", "我哪知道你在弹坑里？"),
        ("atk", "这么大声喊你是听不见吗？"),
    ],
]

DEF_HOT_DIALOGS = [
    [
        ("def", "谁守的左边？怎么又让人摸进来了？"),
        ("def", "我守了，是有人没看后面。"),
        ("def", "别互相甩锅了，先把门口堵上！"),
    ],
    [
        ("def", "医疗兵！我倒了！"),
        ("def", "知道了知道了，这就来。"),
        ("def", "这话你刚才就说过了，快点行不行？"),
    ],
    [
        ("def", "别追了行不行？说了多少遍别追！"),
        ("def", "我追出去不是为了把炮拆了嘛。"),
        ("def", "炮没拆掉还把点放空，真上头。"),
    ],
    [
        ("def", "左边弹药谁给补一下，我又空了！"),
        ("def", "来拿，我丢地上了。"),
        ("def", "谢了，刚才没子弹只能干瞪眼。"),
    ],
    [
        ("def", "刚才那颗雷怎么没人喊？"),
        ("def", "我喊了，你耳背。"),
        ("def", "我耳背？那你倒是再喊大声点啊。"),
    ],
]

MIXED_HOT_DIALOGS = [
    [
        ("atk", "对面这群人怎么这么难缠？"),
        ("def", "难缠？那是你们太急。"),
        ("atk", "急？再来一波你们就笑不出来了。"),
        ("def", "来呗，看谁先没子弹。"),
    ],
    [
        ("def", "他们又压上来了，手雷还有人吗？"),
        ("atk", "别丢了别丢了，刚站稳又被你们炸回去！"),
        ("def", "那你们倒是别再回来啊。"),
        ("atk", "嘴别那么碎，看我绕不绕死你。"),
    ],
    [
        ("atk", "你们守这么半天不累吗？"),
        ("def", "累啊，可你们也没多争气。"),
        ("atk", "行，嘴挺硬，等下别喊支援。"),
        ("def", "随便，先把你们那辆坦克解决了再说。"),
    ],
    [
        ("def", "对面那个狙，有本事露头。"),
        ("atk", "有本事你别动。"),
        ("def", "我动没动关你什么事？"),
        ("atk", "先动手还嫌别人瞄得准。"),
    ],
]


def _load_cfg(ctx, key, default):
    try:
        return ctx.cfg.get(key, default)
    except Exception:
        return default


def _write_status(obj):
    try:
        tmp = STATUS_FILE + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
        os.replace(tmp, STATUS_FILE)
    except Exception:
        pass


def _log(ctx, msg):
    try:
        ctx.app._log('roster: ' + msg)
    except Exception:
        pass


_state = {
    'snap': None,
    'pid': 0,
    'sig': None,
    'since': 0.0,
    'active': False,
    'side': None,
    'roles': {},
    'queue': [],
    'next_talk': 0.0,
    'recent_ids': [],
    'recent_texts': [],
    'last_line': None,
    'batches': 0,
    'greeted': False,
    'stop': True,
    'last_error': '',
    'team_to_channel': {},
    'mode': None,
    'round_id': None,
    'tracker': None,
    'lang_by_pid': {},
    'idx_by_pid': {},
    'event_counts': {'hype': 0, 'noob': 0},
    'last_theme': None,
    'last_pause_log': '',
    'hud': {'ts': 0.0, 'obs': None, 'raw_text': '', 'error': ''},
    'mood': None,
    'mood_events': [],
}
_lock = threading.Lock()
_thread = None
_mood_reader = None


def _roles_for_mode(snap, side, mode_kind):
    """Map script tokens to real teamIds and teamIds to visible channels."""
    human = int(snap.get('human_team') or 0)
    if human not in (1, 2):
        return {}, {}
    other = 2 if human == 1 else 1
    if mode_kind == 'ad':
        if side not in ('atk', 'def'):
            return {}, {}
        if side == 'atk':
            team_to_channel = {human: 'atk', other: 'def'}
        else:
            team_to_channel = {human: 'def', other: 'atk'}
        roles = {role: team for team, role in team_to_channel.items()}
        roles['ally'] = human
        roles['enemy'] = other
        return roles, team_to_channel
    # TDM / Conquest / 其它无固定攻守阵营的模式：只说己方/敌方。
    return {'ally': human, 'enemy': other}, {human: 'ally', other: 'enemy'}


def _roles_for(snap, side):
    """Backward-compatible helper for old callers / tests."""
    return _roles_for_mode(snap, side, 'ad')


def _add_actor_languages(ctx, snap):
    """Cache each real bot's fixed language/index from the overlay Ctx."""
    lang_by_pid = {}
    idx_by_pid = {}
    try:
        real = [p for p in snap.get('players', [])
                if p.get('bot') and not PLACEHOLDER_RE.match(str(p.get('displayName')))]
        for i, p in enumerate(real):
            pid = str(p.get('personaId'))
            idx_by_pid[pid] = i
            lang_by_pid[pid] = ctx.lang(i)
    except Exception:
        pass
    return lang_by_pid, idx_by_pid


def _style_text(ctx, item):
    """Apply one random built-in style (pinyin/multilingual/kaomoji/...)."""
    try:
        pid = str(item.get('personaId'))
        idx = _state.get('idx_by_pid', {}).get(pid)
        raw = item.get('raw_text') or item.get('text') or ''
        if idx is not None and hasattr(ctx, 'transform_line'):
            return ctx.transform_line(int(idx), raw)
        if hasattr(ctx, 'transform'):
            # Test stubs and older Overlay Ctx still support transform(idx,text).
            return ctx.transform(idx, raw)
    except Exception:
        pass
    return item.get('raw_text') or item.get('text') or ''


def _eligible(snap, role, roles):
    """Real AI players of one side, with deployment/placeholder guards."""
    team = roles.get(role)
    if not team:
        return []
    out = []
    for p in snap.get('players', []):
        try:
            if not p.get('bot'):
                continue
            if int(p.get('teamId') or 0) != int(team):
                continue
            name = str(p.get('displayName') or '').strip()
            if not name or PLACEHOLDER_RE.match(name):
                continue
            out.append(p)
        except Exception:
            continue
    return out


def _find_actor(snap, persona_id):
    for p in snap.get('players', []):
        if str(p.get('personaId')) == str(persona_id):
            return p
    return None


def _choose_actor(ctx, snap, role, roles, avoid_ids=(), lang=None):
    pool = _eligible(snap, role, roles)
    if lang:
        by_pid = _state.get('lang_by_pid') or {}
        pool = [p for p in pool if by_pid.get(str(p.get('personaId'))) == lang]
    if not pool:
        return None, None
    avoid = set(str(x) for x in avoid_ids)
    fresh = [p for p in pool if str(p.get('personaId')) not in avoid]
    if fresh:
        pool = fresh
    recent = _state.get('recent_ids') or []
    # Prefer someone who didn't speak very recently, but never wander outside
    # this role's real roster.
    preferred = [p for p in pool if str(p.get('personaId')) not in recent[-8:]] or pool
    return ctx.rnd.choice(preferred), roles[role]


def _remember_line(ctx, item):
    _state['last_line'] = {
        'name': item['name'],
        'role': item['role'],
        'channel': item.get('channel') or item['role'],
        'team': item['team'],
        'text': item['text'],
        'time': item['sent'],
    }
    _state['batches'] = _state.get('batches', 0)
    r = _state.setdefault('recent_ids', [])
    r.append(str(item['personaId']))
    del r[:-20]
    rt = _state.setdefault('recent_texts', [])
    rt.append(item['text'])
    del rt[:-40]


def _queue_from_script(ctx, snap, roles, team_to_channel, script, start,
                       require_lang=None, theme=None):
    """Resolve semantic tokens (ally/enemy/atk/def) to real bots + channels."""
    rnd = ctx.rnd
    queue = []
    avoid = set()
    t = float(start)
    for token, raw in (script or ()):
        actor, team = _choose_actor(ctx, snap, token, roles, avoid_ids=avoid,
                                    lang=require_lang)
        if not actor:
            continue
        channel = team_to_channel.get(int(team))
        if not channel:
            continue
        avoid.add(str(actor['personaId']))
        item = {
            'due': t,
            'personaId': str(actor['personaId']),
            'name': actor['displayName'],
            'role': token,
            'channel': channel,
            'team': int(team),
            'raw_text': raw,
            'text': raw,
            'theme': theme,
        }
        # 点名场景必须保证玩家 ID 原样可见，不能把大小写改写或转成拼音。
        item['text'] = raw if theme == 'noob' else _style_text(ctx, item)
        queue.append(item)
        t += rnd.uniform(1.35, 2.45)
    return queue, t


def _pick_old_ad_script(ctx, rnd, recent_texts):
    """以前的分工攻防台词，继续作为「攻防模式·战术」的主干。"""
    chance = float(_load_cfg(ctx, 'roster_dialogue_chance', 0.48))
    hot = rnd.random() < 0.5
    if rnd.random() < chance:
        if hot:
            pool = ATK_HOT_DIALOGS + DEF_HOT_DIALOGS + MIXED_HOT_DIALOGS
        else:
            pool = ATK_DIALOGS + DEF_DIALOGS + MIXED_DIALOGS
        pool = [x for x in pool if roster_content.vehicle_context_ok(x)] or pool
        script = roster_deck.choose_script(rnd, pool, recent_texts)
        if script:
            return script
    role = _next_solo_role()
    hist = _state.setdefault('last_solo_roles', [])
    hist.append(role)
    del hist[:-6]
    if hot:
        pool = ATK_HOT_SOLO if role == 'atk' else DEF_HOT_SOLO
    else:
        pool = ATK_SOLO if role == 'atk' else DEF_SOLO
    allowed = [x for x in pool if roster_content.vehicle_context_ok(x)]
    text = roster_deck.choose_script(rnd, allowed, recent_texts)
    if text:
        return [(role, text)]
    return None


def _choose_batch(ctx, snap, roles, team_to_channel, now, side, mode_kind):
    """Build one natural mini conversation or a single role-appropriate line."""
    rnd = ctx.rnd
    batches = int(_state.get('batches') or 0)
    recent_texts = set(_state.get('recent_texts') or [])
    tracker = _state.get('tracker')
    phase = tracker.phase(now) if tracker is not None else 'none'
    langs = sorted(set((_state.get('lang_by_pid') or {}).values()))
    res = None
    mood = _state.get('mood')
    mood_active = bool(mood is not None and mood.is_active(now))
    live = _state.get('live')
    live_active = bool(live is not None and live.phase(now))
    vehicle_available = bool(live is not None and live.vehicle_available(now))
    roster_content.set_vehicle_context(vehicle_available)
    human_role = live.human_role if live is not None else None
    human_team = snap.get('human_team')
    vehicle_hot = bool(vehicle_available and (
        (live_active and bool(live.vehicle_hot)) or
        (mood_active and mood.strong_team == human_team)))
    valid_roles = ('atk', 'def', 'ally', 'enemy')
    paired_phase = bool(
        live is not None and live_active and mode_kind != 'ad' and
        live.phase_tone in ('momentum_up', 'momentum_down'))
    if phase == 'burst':
        script = roster_content.pick_hype_script(rnd, single=False, recent_texts=recent_texts)
        if script:
            res = {'theme': 'hype', 'lines': script, 'lang': None}
    elif live is not None and live.near_tone and human_role in valid_roles:
        # 票数逼近见底：优势方提前进入欢呼，弱势方是着急但不服输。
        # 优先于刚推进的兴奋期：局势已经到了赛点，不该继续无脑欢呼推进。
        res = roster_live.pick_near_script(
            rnd, live.near_tone, human_role, recent_texts=recent_texts)
    elif live_active and mode_kind == 'ad' and human_role in ('atk', 'def'):
        # 攻防/行动模式拿下一段后的 60 秒高情绪窗口：所有台词仍来自真实
        # 名册里的当前阵营；守方视角则是“被推进后的不甘/紧绷”，不会假装欢呼。
        if vehicle_hot and rnd.random() < 0.5:
            res = roster_live.pick_vehicle_praise(rnd, human_role, recent_texts=recent_texts)
        if res is None:
            res = roster_live.pick_phase_script(
                rnd, human_role, vehicle_hot=vehicle_hot, recent_texts=recent_texts)
    elif paired_phase and human_role in valid_roles:
        # 其它有双队计分的模式：己方打出一波得分高潮时，由真实己方名册
        # 欢呼/催推；若是敌队突然拉开，就只让真实敌方 AI 得意，不会让
        # 己方去为对手喝彩。载具夸赞只在己方高潮且确有载具遥测时允许。
        if (vehicle_hot and live.phase_tone == 'momentum_up' and
                rnd.random() < 0.42):
            res = roster_live.pick_vehicle_praise(
                rnd, human_role, recent_texts=recent_texts)
        if res is None:
            res = roster_live.pick_momentum_script(
                rnd, live.phase_tone, recent_texts=recent_texts)
    elif mood_active:
        # 一方快撑不住的三分钟气氛：阴阳/破防/劝降是主线，期间不再
        # 播报“压上去/守住”这类死板攻防口号；真实名册与阵营映射不变。
        draw = rnd.random()
        if vehicle_hot and human_role in valid_roles and rnd.random() < 0.42:
            res = roster_live.pick_vehicle_praise(rnd, human_role, recent_texts=recent_texts)
        if res is None and draw < 0.55:
            weak_token = (team_to_channel or {}).get(mood.weak_team)
            strong_token = (team_to_channel or {}).get(mood.strong_team)
            script = roster_content.pick_mood_script(
                rnd, weak_token, strong_token, mode_kind, recent_texts=recent_texts)
            if script:
                res = {'theme': 'mood', 'lines': script, 'lang': None}
        if res is None and draw < 0.85:
            res = roster_content.pick_script(rnd, mode_kind, recent_texts=recent_texts,
                                             available_langs=langs, forced_theme='thunder')
        if res is None:
            theme = 'offtopic' if rnd.random() < 0.62 else 'banter'
            res = roster_content.pick_script(rnd, mode_kind, recent_texts=recent_texts,
                                             available_langs=langs, forced_theme=theme)
    elif not _state.get('greeted'):
        # 首次激活仍以一段有来有回的完整对话开场。
        if mode_kind == 'ad':
            script = roster_deck.choose_script(rnd, MIXED_DIALOGS, recent_texts)
            if script:
                res = {'theme': 'tactical', 'lines': list(script), 'lang': None}
        else:
            res = roster_content.pick_script(rnd, 'team', recent_texts=recent_texts,
                                             available_langs=langs, forced_theme='banter')
        if res and res.get('lines'):
            _state['greeted'] = True
    else:
        for _attempt in range(6):
            theme = roster_content.choose_theme(rnd)
            if theme == 'tactical' and mode_kind == 'ad' and rnd.random() < 0.78:
                script = _pick_old_ad_script(ctx, rnd, recent_texts)
                if script:
                    res = {'theme': 'tactical', 'lines': list(script), 'lang': None}
            else:
                res = roster_content.pick_script(
                    rnd, mode_kind, recent_texts=recent_texts,
                    available_langs=langs, forced_theme=theme)
            if not res or not res.get('lines'):
                continue
            q, _ = _queue_from_script(ctx, snap, roles, team_to_channel,
                                      res['lines'], now + 0.15,
                                      require_lang=res.get('lang'), theme=res['theme'])
            if q:
                # reset the random start offset for the real enqueue below
                break
        else:
            res = None
    if res is None:
        res = roster_content.pick_script(rnd, mode_kind, recent_texts=recent_texts,
                                         available_langs=langs, forced_theme='tactical')
    queue, t = _queue_from_script(ctx, snap, roles, team_to_channel, res['lines'],
                                  now + 0.15, require_lang=res.get('lang'),
                                  theme=res.get('theme'))
    _state['last_theme'] = res.get('theme')
    counts = _state.setdefault('theme_counts', {})
    counts[res.get('theme') or '?'] = counts.get(res.get('theme') or '?', 0) + 1
    _state['batches'] = batches + 1
    lo = float(_load_cfg(ctx, 'roster_chat_min_gap', 4.0))
    hi = float(_load_cfg(ctx, 'roster_chat_max_gap', 9.0))
    if hi < lo:
        lo, hi = hi, lo
    _state['next_talk'] = t + rnd.uniform(lo, hi)
    return queue


def _next_solo_role():
    recent = _state.get('last_solo_roles') or []
    if len(recent) >= 2 and recent[-1] == recent[-2]:
        return 'def' if recent[-1] == 'atk' else 'atk'
    return 'atk' if len(recent) % 2 == 0 else 'def'


def _tracker_config(ctx):
    defaults = {
        'roster_streak_min': 5,
        'roster_streak_max': 7,
        'roster_pro_chance': 0.30,
        'roster_pro_guarantee': 12,
        'hype_burst_seconds': 30.0,
        'hype_total_seconds': 60.0,
        'hype_aftermath_min': 1,
        'hype_aftermath_max': 2,
        'roster_noob_chance': 0.30,
        'roster_noob_min_deaths': 4,
        'roster_noob_kd_ratio': 4,
    }
    try:
        return {k: ctx.cfg.get(k, v) for k, v in defaults.items()}
    except Exception:
        return defaults


def _mood_config(ctx):
    """Copy mood tunables from config; missing keys fall back in MoodTracker."""
    try:
        return dict(ctx.cfg)
    except Exception:
        return {}


def _live_config(ctx):
    """Copy live-cue tunables; missing keys fall back in LiveTracker."""
    try:
        return dict(ctx.cfg)
    except Exception:
        return {}


def _stats_path(ctx):
    try:
        return os.path.join(str(ctx.cfg.get('game_dir') or ''), 'bf1stats_v2.bin')
    except Exception:
        return ''


def _hud_status(now=None):
    now = time.time() if now is None else float(now)
    h = _state.get('hud') or {}
    ts = float(h.get('ts') or 0.0)
    return {
        'age': round(max(0.0, now - ts), 1) if ts else None,
        'obs': h.get('obs'),
        'raw_text': h.get('raw_text') or '',
        'error': h.get('error') or '',
    }


def _status_dict(ctx, now):
    snap = _state.get('snap')
    mood = _state.get('mood')
    live = _state.get('live')
    if not snap:
        return {'ready': False, 'reason': _state.get('pause_reason') or 'no_roster',
                'time': now, 'mode': _state.get('mode'),
                'corpus_deck': roster_deck.deck().snapshot(),
                'mood': mood.snapshot(now) if mood is not None else None,
                'live': live.snapshot(now) if live is not None else None,
                'hud': _hud_status(now),
                'tracker': (_state.get('tracker').snapshot(now)
                            if _state.get('tracker') is not None else None)}
    side = _state.get('side')
    tracker = _state.get('tracker')
    queue = _state.get('queue') or []
    return {
        'ready': bool(_state.get('active')),
        'time': now,
        'pause_reason': _state.get('pause_reason') or '',
        'pid': _state.get('pid'),
        'signature': snap.get('signature'),
        'bot_count': snap.get('botCount'),
        'team_counts': {str(k): len(v) for k, v in (snap.get('by_team') or {}).items()},
        'human': (snap.get('human') or {}).get('displayName'),
        'human_team': snap.get('human_team'),
        'side': side,
        'mode': _state.get('mode'),
        'mode_kind': _state.get('mode_kind') or 'team',
        'roles': _state.get('roles'),
        'stable_for': round(max(0.0, now - float(_state.get('since') or now)), 1) if _state.get('sig') else 0,
        'next_talk_in': round(max(0.0, float(_state.get('next_talk') or now) - now), 1),
        'batches': _state.get('batches', 0),
        'pending_lines': len(queue),
        'queue': [{'name': x.get('name'), 'channel': x.get('channel'),
                   'text': x.get('text'), 'due_in': round(max(0.0, float(x.get('due') or now) - now), 1),
                   'theme': x.get('theme')} for x in queue[:8]],
        'last_theme': _state.get('last_theme'),
        'last_line': _state.get('last_line'),
        'tracker': tracker.snapshot(now) if tracker is not None else None,
        'event_counts': dict(_state.get('event_counts') or {}),
        'theme_counts': dict(_state.get('theme_counts') or {}),
        'mood': mood.snapshot(now) if mood is not None else None,
        'mood_events': list(_state.get('mood_events') or []),
        'live': live.snapshot(now) if live is not None else None,
        'live_events': list(_state.get('live_events') or []),
        'hud': _hud_status(now),
        'last_error': _state.get('last_error', ''),
        'corpus_deck': roster_deck.deck().snapshot(),
    }


def _set_paused(ctx, reason, message=None):
    was_active = bool(_state.get('active'))
    _state['active'] = False
    _state['queue'] = []
    _state['pause_reason'] = reason
    if was_active and message:
        _log(ctx, message)


def _activate_if_ready(ctx, now):
    snap = _state['snap']
    mode_kind = _state.get('mode_kind') or 'team'
    # side_mode 每帧把经 OCR 确认的攻守写入 ctx.cfg['_side']；不能只读上一轮缓存。
    side = str(ctx.cfg.get('_side') or '')
    roles, team_to_channel = _roles_for_mode(snap, side, mode_kind)
    _state['team_to_channel'] = team_to_channel
    if not _state.get('row'):
        _set_paused(ctx, 'waiting_stats')
        return False, side, roles
    force = str(ctx.cfg.get('force_side') or '')
    if mode_kind == 'ad':
        # 只有真正的攻防模式才依赖攻守识别；并且必须是新鲜的战场HUD确认。
        if force:
            side = force
            roles, team_to_channel = _roles_for_mode(snap, side, mode_kind)
            _state['team_to_channel'] = team_to_channel
        seen = float(ctx.cfg.get('_side_seen') or 0.0)
        ttl = float(_load_cfg(ctx, 'roster_side_ttl', 8.0))
        if not force and (now - seen) > ttl:
            _set_paused(ctx, 'side_stale',
                        'chat paused: side HUD not freshly confirmed (age=%.1fs)' % (now - seen))
            return False, side, roles
    if not roles:
        _set_paused(ctx, 'roles_unavailable')
        return False, side, roles
    min_bots = int(_load_cfg(ctx, 'roster_min_bots', 10))
    hold = float(_load_cfg(ctx, 'roster_stable_seconds', 3.0))
    if int(snap.get('botCount') or 0) < min_bots:
        _set_paused(ctx, 'roster_too_small')
        return False, side, roles
    if now - float(_state.get('since') or now) < hold:
        _set_paused(ctx, 'roster_settling')
        return False, side, roles
    key = (str(snap.get('signature')), mode_kind, side if mode_kind == 'ad' else 'team')
    if not _state.get('active') or _state.get('chat_key') != key:
        if _state.get('chat_key') is not None:
            _state['greeted'] = False
        _state['active'] = True
        _state['pause_reason'] = ''
        _state['side'] = side if mode_kind == 'ad' else None
        _state['roles'] = roles
        _state['chat_key'] = key
        _state['queue'] = []
        _state['next_talk'] = now + 0.5
        _state['last_error'] = ''
        _log(ctx, 'chat enabled: pid=%s mode=%s kind=%s side=%s human_team=%s team1=%s team2=%s bots=%s sig=%s' % (
            _state.get('pid'), (_state.get('mode') or {}).get('raw'),
            mode_kind, side if mode_kind == 'ad' else '-', snap.get('human_team'),
            team_to_channel.get(1, '?'), team_to_channel.get(2, '?'),
            snap.get('botCount'), snap.get('signature')))
    return True, side, roles


def _reset_round_chat(ctx, now, row):
    prev = _state.get('round_id')
    _state['round_id'] = str(row.get('id') or '')
    _state['queue'] = []
    _state['next_talk'] = now + 0.8
    _state['recent_ids'] = []
    _state['recent_texts'] = []
    _state['last_line'] = None
    _state['last_solo_roles'] = []
    _state['batches'] = 0
    _state['greeted'] = False
    _state['pending_noob'] = 0
    _state['last_theme'] = None
    _state['mood_events'] = []
    mood = _state.get('mood')
    if mood is not None:
        mood.reset_round(_state.get('round_id'))
    live = _state.get('live')
    if live is not None:
        live.reset_round(_state.get('round_id'))
    _state['live_events'] = []
    if prev is not None:
        _log(ctx, 'new round %s (was %s): chat state reset' % (row.get('id'), prev))


def _poll_stats(ctx, now):
    """Poll live BF1Offline stats and advance the per-life drama state machine."""
    if now < float(_state.get('next_stats_poll') or 0.0):
        return
    _state['next_stats_poll'] = now + 0.7
    row = None
    try:
        row = roster_stats.read_round(_state.get('stats_path'))
    except Exception as exc:
        _state['last_error'] = 'stats: ' + repr(exc)
    _state['row'] = row
    if not row:
        _state['mode'] = None
        return
    try:
        info = roster_stats.mode_info(row.get('mode'))
    except Exception:
        info = {'raw': str(row.get('mode') or ''), 'label': str(row.get('mode') or ''),
                'kind': 'team', 'ad': False}
    prev_kind = _state.get('mode_kind')
    kind = info.get('kind') or 'team'
    _state['mode'] = info
    _state['mode_kind'] = kind
    if prev_kind is not None and prev_kind != kind:
        _state['queue'] = []
        _state['greeted'] = False
        _state['next_talk'] = now + 0.6
        _log(ctx, 'mode kind changed: %s -> %s' % (prev_kind, kind))
    tracker = _state.get('tracker')
    if tracker is None:
        return
    try:
        events = tracker.update(row, now, ctx.rnd)
    except Exception as exc:
        _state['last_error'] = 'tracker: ' + repr(exc)
        return
    _state['last_events'] = events
    if 'round_new' in events:
        _reset_round_chat(ctx, now, row)
    if events:
        counts = _state.setdefault('event_counts', {'hype': 0, 'noob': 0})
        counts['noob'] = counts.get('noob', 0) + events.count('noob_call')
        counts['hype'] = counts.get('hype', 0) + events.count('hype_start')
    if 'hype_start' in events:
        # 单命多杀达到随机5–7门槛时只有30%概率触发；单命>=12杀固定触发。
        _state['queue'] = []
        _state['next_talk'] = now + 0.1
        _state['greeted'] = True
        _log(ctx, 'HYPE start: reason=%s life_kills=%s threshold=%s guarantee=%s chance=%s rolls=%s guaranteed=%s (burst=%ss total=%ss)' % (
            tracker.last_hype_reason, tracker.life_kills,
            tracker.streak_threshold, tracker.pro_guarantee,
            tracker.pro_chance, tracker.pro_rolls,
            tracker.pro_guaranteed, tracker.burst, tracker.duration))
    if events.count('noob_call'):
        _state['pending_noob'] = int(_state.get('pending_noob') or 0) + events.count('noob_call')
        _log(ctx, 'NOOB call pending: k=%s d=%s pending=%s' % (
            tracker.kills, tracker.deaths, _state['pending_noob']))


def _poll_mood(ctx, now, roles):
    """Advance the 3-minute lopsided-round atmosphere from a fresh HUD only."""
    mood = _state.get('mood')
    if mood is None:
        return []
    snap = _state.get('snap') or {}
    row = _state.get('row') or {}
    hud = _state.get('hud') or {}
    age = now - float(hud.get('ts') or 0.0)
    try:
        interval = float(ctx.cfg.get('roster_mood_ocr_interval', 1.1))
    except Exception:
        interval = 1.1
    obs = hud.get('obs') if age <= max(2.0, interval * 2.5) else None
    events = mood.update(_state.get('round_id') or (row.get('id') or ''), now,
                         obs, str(row.get('mode') or ''), roles,
                         snap.get('human_team'))
    _state['mood_events'] = events
    if 'mood_start' in events:
        _log(ctx, 'MOOD start: %s weak_team=%s strong_team=%s obs=%r stable=%.1fs duration=%.0fs' % (
            mood.source, mood.weak_team, mood.strong_team, mood.last_obs,
            float(mood.cfg.get('roster_mood_stable_seconds', 3.0)),
            max(0.0, mood.end_at - now)))
    if 'mood_end' in events:
        _log(ctx, 'MOOD end: cooldown=%.0fs' % (
            max(0.0, mood.cooldown_until - now)))
    return events


def _poll_live(ctx, now, roles):
    """Advance phase/result/vehicle cues from the same fresh HUD snapshot."""
    live = _state.get('live')
    if live is None:
        return []
    snap = _state.get('snap') or {}
    row = _state.get('row') or {}
    hud = _state.get('hud') or {}
    age = now - float(hud.get('ts') or 0.0)
    try:
        interval = float(ctx.cfg.get('roster_mood_ocr_interval', 1.1))
    except Exception:
        interval = 1.1
    obs = hud.get('obs') if age <= max(2.0, interval * 2.5) else None
    mood = _state.get('mood')
    ref = mood.ad_ref_tickets if mood is not None else None
    events = live.update(
        _state.get('round_id') or (row.get('id') or ''), now, obs,
        str(row.get('mode') or ''), _state.get('team_to_channel') or {},
        snap.get('human_team'), ref_tickets=ref)
    _state['live_events'] = events
    return events


def _enqueue_hype_afterthoughts(ctx, now, count, roles, team_to_channel):
    snap = _state.get('snap')
    if not snap:
        return
    rnd = ctx.rnd
    queue = _state.setdefault('queue', [])
    recent = set(_state.get('recent_texts') or [])
    last_t = now
    for i in range(int(count)):
        script = None
        for _ in range(8):
            sc = roster_content.pick_hype_script(rnd, single=True, recent_texts=recent)
            if sc and sc[0][1] not in recent:
                script = sc
                break
        if not script:
            continue
        q, t = _queue_from_script(ctx, snap, roles, team_to_channel, script,
                                  now + 0.8 + i * 1.6, theme='hype_after')
        if q:
            queue.extend(q)
            recent.add(q[0].get('text'))
            last_t = max(last_t, t)
    _state['queue'] = sorted(queue, key=lambda x: float(x.get('due') or 0))
    _state['next_talk'] = max(float(_state.get('next_talk') or 0), last_t + 0.6)


def _enqueue_noob_call(ctx, now, roles, team_to_channel):
    snap = _state.get('snap')
    if not snap:
        return
    victim = str((snap.get('human') or {}).get('displayName') or '').strip()
    if not victim:
        return
    recent = set(_state.get('recent_texts') or [])
    script = roster_content.pick_noob_script(ctx.rnd, victim, recent_texts=recent)
    if not script:
        return
    q, t = _queue_from_script(ctx, snap, roles, team_to_channel, script,
                              now + 0.35, theme='noob')
    if q:
        _state.setdefault('queue', []).extend(q)
        _state['queue'] = sorted(_state['queue'], key=lambda x: float(x.get('due') or 0))
        _state['next_talk'] = max(float(_state.get('next_talk') or 0), t + 0.6)


def _drain_deck_events(ctx):
    try:
        for ev in roster_deck.deck().pop_events():
            if isinstance(ev, (tuple, list)) and ev and ev[0] in ('pool_recycle', 'global_recycle'):
                _log(ctx, 'CORPUS new lap: kind=%s count=%s lap=%s' % (ev[0], ev[1], ev[2]))
    except Exception:
        pass


def on_tick(ctx):
    now = time.time()
    _drain_deck_events(ctx)
    _poll_stats(ctx, now)
    snap = _state.get('snap')
    if not snap:
        _set_paused(ctx, 'no_roster', 'chat paused: roster disappeared')
        _write_status(_status_dict(ctx, now))
        return
    sig = snap.get('signature')
    if sig != _state.get('sig'):
        _state['sig'] = sig
        _state['since'] = now
        _state['active'] = False
        _state['chat_key'] = None
        _state['queue'] = []
        _state['batches'] = 0
        _state['greeted'] = False
        _state['last_line'] = None
        _state['recent_ids'] = []
        _state['recent_texts'] = []
        _state['last_solo_roles'] = []
        # Make the overlay's generic name maps reflect the real in-game roster
        # too (other tooling / plugins may inspect ctx.name_of/team_of).
        try:
            real = [p for p in snap.get('players', []) if p.get('bot') and not PLACEHOLDER_RE.match(str(p.get('displayName')))]
            ctx.app.name_map = {i: p['displayName'] for i, p in enumerate(real)}
            ctx.app.teams = {i: int(p.get('teamId') or 0) for i, p in enumerate(real)}
            ctx.app.human_team = int(snap.get('human_team') or 0)
            ctx.app.roster_ready = True
            # 语言/风格索引必须跟着真实名册一起刷新，否则多语言池看不到语言标签。
            _state['lang_by_pid'], _state['idx_by_pid'] = _add_actor_languages(ctx, snap)
        except Exception:
            pass
        _log(ctx, 'roster loaded: pid=%s bots=%s total=%s team1=%s team2=%s human=%s team=%s sig=%s' % (
            _state.get('pid'), snap.get('botCount'), snap.get('playerCount'),
            len((snap.get('by_team') or {}).get(1, [])), len((snap.get('by_team') or {}).get(2, [])),
            (snap.get('human') or {}).get('displayName'), snap.get('human_team'), sig))
    ready, side, roles = _activate_if_ready(ctx, now)
    _poll_mood(ctx, now, roles)
    live_events = _poll_live(ctx, now, roles)
    if 'phase_start' in live_events:
        live = _state.get('live')
        _state['queue'] = []
        _state['next_talk'] = now + 0.1
        _state['greeted'] = True
        if live is not None and live.phase_source == 'score_run':
            _log(ctx, 'PHASE momentum start: tone=%s side=%s from_margin=%s -> to_margin=%s gain=%s duration=%.0fs count=%s' % (
                live.phase_tone, live.phase_side,
                live.phase_low, live.phase_high,
                live.momentum_gain,
                float(ctx.cfg.get('roster_phase_duration', 60.0)),
                live.phase_count))
        else:
            _log(ctx, 'PHASE excitement start: role=%s low=%s -> high=%s duration=%.0fs count=%s' % (
                live.human_role if live is not None else '?',
                live.phase_low if live is not None else '?',
                live.phase_high if live is not None else '?',
                float(ctx.cfg.get('roster_phase_duration', 60.0)),
                live.phase_count if live is not None else '?'))
    if 'phase_end' in live_events:
        _log(ctx, 'PHASE excitement end: back to normal scheduling')
    if not ready:
        _write_status(_status_dict(ctx, now))
        return
    team_to_channel = _state.get('team_to_channel') or {}
    tracker = _state.get('tracker')
    # 30 秒后穿插 1~2 句疑惑语录；其它时段继续由正常随机调度器出话。
    if tracker is not None:
        due_count = tracker.take_due_afterthoughts(now)
        if due_count:
            _enqueue_hype_afterthoughts(ctx, now, due_count, roles, team_to_channel)
            _log(ctx, 'HYPE afterthought(s) queued: %s phase=%s' % (due_count, tracker.phase(now)))
    pending_noob = int(_state.get('pending_noob') or 0)
    if pending_noob > 0:
        _state['pending_noob'] = 0
        _enqueue_noob_call(ctx, now, roles, team_to_channel)
        _log(ctx, 'NOOB call queued: k=%s d=%s' % (tracker.kills if tracker else '?', tracker.deaths if tracker else '?'))
    queue = _state.setdefault('queue', [])
    # Emit due lines. Re-check the actual roster and role so a queued line
    # can't outlive its speaker or attribute a team incorrectly.
    while queue and float(queue[0].get('due', 0)) <= now:
        item = queue.pop(0)
        cur = _find_actor(_state['snap'], item.get('personaId'))
        if not cur or cur.get('displayName') != item.get('name') or not cur.get('bot'):
            continue
        valid_roles = _eligible(_state['snap'], item.get('role'), roles)
        if not any(str(p.get('personaId')) == item['personaId'] for p in valid_roles):
            continue
        if team_to_channel.get(int(cur.get('teamId') or 0)) != item.get('channel'):
            continue
        item['sent'] = now
        try:
            ctx.app.add_line(item['name'], item['text'], item['channel'])
        except Exception as exc:
            _state['last_error'] = repr(exc)
            continue
        _remember_line(ctx, item)
    if not queue and now >= float(_state.get('next_talk') or 0):
        _state['queue'] = _choose_batch(ctx, _state['snap'], roles, team_to_channel, now, side,
                                        _state.get('mode_kind') or 'team')
    _drain_deck_events(ctx)
    _write_status(_status_dict(ctx, now))


def _scanner_loop():
    """Continuously read the real roster without blocking the Tk main loop."""
    import winproc
    import roster_reader
    last_pid = 0
    snap = None
    last_full = 0.0
    while not _state.get('stop'):
        try:
            pids = winproc.game_pids()
            pid = int(pids[0]) if pids else 0
            if not pid:
                if _state.get('snap') is not None or _state.get('pid'):
                    _state['snap'] = None
                    _state['pid'] = 0
                last_pid = 0
                snap = None
                last_full = 0.0
                time.sleep(1.2)
                continue
            now = time.time()
            if pid != last_pid:
                last_pid = pid
                snap = None
                last_full = 0.0
                _state['snap'] = None
                _state['pid'] = pid
            got = None
            if snap and (now - last_full) < 20.0:
                try:
                    got = roster_reader.scan(pid, hint_bases=snap.get('regions'))
                except Exception as exc:
                    _state['last_error'] = repr(exc)
                    got = None
            if got is None:
                got = roster_reader.scan(pid)
                last_full = time.time()
            if got:
                if not snap or got.get('signature') != snap.get('signature'):
                    _log(_state.get('ctx'), 'scan: roster pid=%s bots=%s players=%s sig=%s regions=%s' % (
                        pid, got.get('botCount'), got.get('playerCount'), got.get('signature'),
                        [hex(x) for x in got.get('regions', [])]))
                got['pid'] = pid
                snap = got
                _state['snap'] = got
                time.sleep(0.7)
            else:
                if snap is not None:
                    _log(_state.get('ctx'), 'scan: roster cleared pid=%s' % pid)
                snap = None
                _state['snap'] = None
                time.sleep(0.8)
        except Exception as exc:
            _state['last_error'] = repr(exc)
            time.sleep(2.0)


def on_start(ctx):
    _state.update({
        'snap': None, 'pid': 0, 'sig': None, 'since': 0.0, 'active': False,
        'side': None, 'roles': {}, 'queue': [], 'next_talk': 0.0,
        'recent_ids': [], 'recent_texts': [], 'last_line': None,
        'batches': 0, 'greeted': False, 'stop': False, 'last_error': '', 'last_solo_roles': [],
        'team_to_channel': {}, 'mode': None, 'mode_kind': 'team', 'mode_kind_prev': None,
        'round_id': None, 'row': None, 'chat_key': None, 'pause_reason': '',
        'stats_path': _stats_path(ctx), 'next_stats_poll': 0.0,
        'pending_noob': 0, 'last_theme': None, 'last_events': [],
        'event_counts': {'hype': 0, 'noob': 0},
        'theme_counts': {},
        'tracker': roster_stats.PerformanceTracker(_tracker_config(ctx)),
        'hud': {'ts': 0.0, 'obs': None, 'raw_text': '', 'error': ''},
        'mood': roster_mood.MoodTracker(_mood_config(ctx)),
        'mood_events': [],
        'live': roster_live.LiveTracker(_live_config(ctx), ROOT),
        'live_events': [],
    })
    try:
        usage_path = (ctx.cfg.get('roster_corpus_usage_path') or
                      roster_deck.DEFAULT_FILENAME)
        roster_deck.configure(usage_path)
        roster_content.reset_quota_state()
        _state['corpus_deck'] = roster_deck.deck().snapshot()
    except Exception as exc:
        _state['last_error'] = 'deck: ' + repr(exc)
    _state.pop('afterthoughts_armed', None)
    _state['ctx'] = ctx
    global _thread, _mood_reader
    if not (_thread and _thread.is_alive()):
        _thread = threading.Thread(target=_scanner_loop, name='bf1-roster', daemon=True)
        _thread.start()
    if not (_mood_reader and _mood_reader.thread.is_alive()):
        _mood_reader = roster_mood.HudReader(ctx, _state)
        _mood_reader.start()
