# -*- coding: utf-8 -*-
"""Live battlefield mood cues: phase push, scoreboard context and vehicles.

Everything here is deliberately conservative:
  * a phase push is announced only after the attacker ticket pool jumps and the
    new value is confirmed on two consecutive OCR samples;
  * "about to win/lose" comes from a genuinely low ticket ratio and the human
    player's actual side;
  * vehicle chatter is allowed only while the BF1BotAI performance telemetry
    reports a live vehicle slot.  When no fresh telemetry says that, vehicle
    words are filtered out of the ordinary dialogue catalogues.
"""
import glob
import os
import re
import sys
import time
from collections import deque

import roster_stats
import roster_deck

_HERE = os.path.dirname(os.path.abspath(__file__))
_PLUGINS = os.path.join(_HERE, 'plugins')
if _PLUGINS not in sys.path:
    sys.path.insert(0, _PLUGINS)
from roster_topics import (MOMENTUM_ALLY_HYPE, MOMENTUM_ENEMY_HYPE,
                           NEAR_LOSS_HYPE, NEAR_WIN_HYPE,
                           PHASE_ATK_HYPE, PHASE_DEF_HYPE)
import roster_topics_more as _MORE


DEFAULTS = {
    'roster_phase_enabled': True,
    'roster_phase_duration': 60.0,
    'roster_phase_min_jump': 25,
    'roster_phase_confirm': 2,
    'roster_phase_low_cap': 165,
    'roster_phase_near_ratio': 0.12,
    'roster_phase_momentum_window': 45.0,
    'roster_phase_momentum_gain': 0.0,
    'roster_phase_vehicle_enabled': True,
    'roster_phase_vehicle_fresh': 4.0,
    'roster_perf_log': '',
}


VEHICLE_RE = re.compile(
    r'载具|載具|坦克|装甲|裝甲|飞机|飛機|飞艇|飛艇|巨兽|巨獸|战车|戰車|'
    r'骑兵|騎兵|列车|列車|炮艇|砲艇|反坦克|防空炮|AA炮|aa炮|修车|修車|'
    r'上车|上車|下车|下車|开车|開車|驾驶|駕駛|飞行员|飛行員|战斗机|戰鬥機|'
    r'轰炸机|轟炸機|直升机|直升機|载炮|載炮|铁罐|鐵罐|铁皮车|鐵皮車|'
    r'\btank\b|\btanks\b|\bplane\b|\bplanes\b|a[eé]roplane|avion|tankı|飞机场|機場'
)


# ---------------------------------------------------------------------------
# New phase-push and result emotions.  Tokens are semantic roles; the chat
# plugin resolves them to real bot names in the real roster.
# ---------------------------------------------------------------------------
PHASE_ATK_SOLO = [
    "拿下了！这一片终于啃下来了，爽！弟兄们别停，趁热打铁继续压！",
    "推进成功！刚才那波配合真漂亮，下一道防线也给我冲烂！",
    "终于把这鬼地方踩平了！都跟上，别让对面缓过气来！",
    "听到没有？我们拿下了！再来一波，今天手感正热！",
    "这才像话！刚才谁说我们打不进去的，出来看看旗子是谁的！",
    "突破第二层了！趁对面还没站稳，全部给我往前涌！",
    "太解气了！把弹匣压满，下一个点也别想喘气！",
    "就是这股劲！刚才那排人压得真凶，继续！",
    "弟兄们，通道打开了！别蹲着，往前面灌进去！",
    "这一步迈得漂亮！我手心都出汗了，别停啊！",
    "赢下一段了！医疗兵先别急着救，前面还有得打呢！",
    "看到没有，这么快就换地方了！我还没打过瘾，继续冲！",
]
PHASE_ATK_DIALOGS = [
    ["漂亮！这破点总算拿下来了！", "刚才那波要不是你绕后，我们还卡着呢！", "少来，下一段继续给我顶上去！"],
    ["推进了推进了！别光顾着乐，弹药补满！", "我早就说这波能成！", "行行行，你最牛，赶紧跟上队伍！"],
    ["刚才那炮炸得真准，直接把他们掀了！", "这才刚热身呢，下一道防线继续给他们上强度！", "走着！趁手热再拿一个！"],
    ["我们过线了！后面别挤，散开往前压！", "终于换地图打了，这鬼地方我都快吐了！", "别吐了，打完这一轮再吐，先去占点！"],
    ["看到对面后退没有？他们怂了！", "别飘，前面还有装甲点呢，稳住队形。", "稳住个屁，现在不冲等他们修工事吗？冲！"],
]
PHASE_DEF_SOLO = [
    "这一道防线又丢了……别垂头丧气，把牙咬紧了，下一段死也不退！",
    "怎么又让他们推进来了！都回神，下一道防线不能再丢！",
    "对面现在手热得很，我们得给他们降降温！下个点给我守死！",
    "又后退了一步，我不甘心！弟兄们，下一波把场子找回来！",
    "刚才那波没顶住是我的问题，下个点我第一个站最前面！",
    "别沉默了！丢一个点而已，还没输呢，都给我把枪端起来！",
    "他们现在正得意，下一道防线就让他们撞得头破血流！",
    "退到这儿了……行，那就把这里变成他们的终点！",
]
PHASE_DEF_DIALOGS = [
    ["又丢了……刚才侧翼怎么没人看？", "别互相埋怨了，下一段补好位置！", "这次我守最前面，谁也别想再过去！"],
    ["对面推进去了，正嚣张着呢。", "那就杀杀他们的气焰，下个点死守！", "都听见了？谁退谁是小狗！"],
    ["这口气咽不下去，刚才明明还能救一下的！", "别想了，把弹药补满，下一段打回来！", "对，打回来！让他们知道我们没那么好啃！"],
]

NEAR_WIN_SOLO = [
    "对面只剩一口气了！兄弟们再加把劲，胜利就在眼前！",
    "他们快撑不住了！别松劲，把这最后一波给我打回去！",
    "听，对面枪声都稀了！我们马上就要赢了，给我顶住！",
    "就差这一下！谁也别失误，把胜利稳稳拿下来！",
    "他们没票了！大家振作起来，赢下这一局我请客——精神上的！",
    "对面已经慌了！我们赢了？还没呢，最后一口气别泄！",
    "胜利的味道都闻到了！给我把阵线收紧，别给他们翻盘！",
]
NEAR_WIN_DIALOGS = [
    ["他们要没票了！再顶一波就赢！", "真的假的？我手都抖了！", "抖什么抖，赢了再抖，先把枪拿稳！"],
    ["看对面那点兵力，已经不够送了吧？", "别毒奶！先守好眼前！", "行行行，守完这一波我们一起喊胜利！"],
    ["再坚持一下，我们就要赢了！", "我先把这句录下来，输了找你算账。", "不可能输，把心放回肚子里！"],
]
NEAR_LOSS_SOLO = [
    "票数见底了……还没结束呢！都别放弃，跟我堵住最后这道口子！",
    "我们快没兵力了，可我不想就这么输！还能打的都压上去！",
    "别叹气啊！现在认输就真完了，拼这一波，输了也不窝囊！",
    "我手都在抖……不是怕，是不甘心！再来一次，把局势扳回来！",
    "没多少票了，省着点命用！一个换两个，我们还追得回来！",
    "再丢就输了！听见没有，所有人都往点里顶！",
    "这也太难受了，明明差一点……不管了，最后这点兵力全梭哈！",
]
NEAR_LOSS_DIALOGS = [
    ["票不多了，我有点慌。", "慌也没用，把枪口抬稳！", "对，打一个不亏，打两个血赚！"],
    ["这局真要这样输掉？我不服！", "不服就拿出来打，别用嘴！", "看好了，我这波至少换三个！"],
    ["还有机会吗？", "有啊，把对面那面旗给我拔了！", "行，那老子这条命就押上去！"],
]

VEHICLE_PRAISE_SOLO = [
    "咱们这辆载具也太猛了！一路碾过去，对面连头都不敢抬！",
    "这载具谁开的？给我焊死在车上！这火力看得我热血沸腾！",
    "有这大家伙开路就是爽！跟着它往上冲，对面根本顶不住！",
    "听见履带声没有？咱们的宝贝又在收割了，快跟上！",
    "这才叫钢铁洪流！看着它一路平推，我差点忘了自己还要开枪！",
    "咱家载具这是杀疯了吧？不行，我得跟着蹭个助攻！",
    "对面现在看见咱们这辆车估计腿都软了！哈哈哈，继续压！",
]
VEHICLE_PRAISE_DIALOGS = [
    ["看咱们载具那火力，对面直接飞起来了！", "太爽了！这谁开的，回头给他敬个礼。", "先别敬礼了，跟着它往前压！"],
    ["这车轮子都快冒烟了还在冲！", "冒烟算什么，没散架就能继续杀！", "行了行了，赶紧给它清一下周围步兵！"],
    ["刚才那一炮炸了三个吧？", "至少四个！我看得清清楚楚！", "我的天，这载具是租来的吗，这么猛！"],
    ["有这大家伙在，感觉稳多了。", "别光顾着喊，跟着它把点占了！", "得嘞，今天我就给这铁疙瘩当挂件！"],
]

# Two-counter team modes (Conquest / Domination / TDM / ...).  A sudden swing
# in the score margin is the analogue of a successful push in Operations.
# The speaker role is always the side whose emotion is being voiced: our team
# when it is climbing, the opposing team when it is pulling away.
MOMENTUM_ALLY_SOLO = [
    "这波手感来了啊！比分咬上来了，别停，继续压！",
    "追上了追上了！刚才那波打得真解气，太爽了！",
    "看见没有？分差一点点追回来了，再冲一波就能反超！",
    "稳住这个节奏！我们刚把对面打退，趁现在继续上！",
    "刚才谁说要凉的？站出来看看比分，咱们这不就起来了嘛！",
    "对，就这么打！每波多换一个，分差马上就没了！",
    "我手心都出汗了，追分的感觉真爽！脚步别停！",
]
MOMENTUM_ALLY_DIALOGS = [
    ["分差缩小了！别松劲儿，接着拿分！", "真追回来了？我这波打得还行吧？", "行！就照这么打，再压他们一波！"],
    ["刚才那几枪太关键了！", "运气好而已，别吹了。", "吹什么吹，比分追上来是真的！继续！"],
    ["我们这波续上了！", "对面肯定急了，开始上头了。", "别管他们急不急，自己稳住，一分一分啃！"],
]
MOMENTUM_ENEMY_SOLO = [
    "哈哈，对面这就顶不住了？比分拉开了，兄弟们继续收！",
    "就这？他们还想追分，先看看比分差多少吧！",
    "这波打得漂亮！对面越急越乱，咱们稳稳把优势攥住！",
    "听到了吗？对面板子在往咱们这边倾斜，继续施压！",
    "刚才谁说他们要翻？这不又给咱送上了，谢谢啊！",
    "别给对面机会喘气，趁他们心态崩了再压一波！",
    "我们这节奏起来了啊！拿一分赚一分，分数越滚越大！",
]
MOMENTUM_ENEMY_DIALOGS = [
    ["哈哈哈，对面急了！看到他们那股劲儿没？", "别浪，比分领先也不能送。", "知道知道，再压他们一手就走！"],
    ["又拿一波！这局稳了吧？", "别毒奶！老老实实打。", "行，那就用枪法把这局拿下来！"],
    ["他们还想反扑？先问问我们手里的枪。", "我弹药不多了，给我补一下。", "找医疗兵去，我们先往前压！"],
]

# 阶段胜利/推进、将胜将负、反超乘胜采用扩写后的强气势语料。 仍保留原池，
# 全部台词共用一个持久化不放回牌库。
PHASE_ATK_SOLO = list(PHASE_ATK_SOLO) + list(PHASE_ATK_HYPE)
PHASE_DEF_SOLO = list(PHASE_DEF_SOLO) + list(PHASE_DEF_HYPE)
NEAR_WIN_SOLO = list(NEAR_WIN_SOLO) + list(NEAR_WIN_HYPE)
NEAR_LOSS_SOLO = list(NEAR_LOSS_SOLO) + list(NEAR_LOSS_HYPE)
MOMENTUM_ALLY_SOLO = list(MOMENTUM_ALLY_SOLO) + list(MOMENTUM_ALLY_HYPE)
MOMENTUM_ENEMY_SOLO = list(MOMENTUM_ENEMY_SOLO) + list(MOMENTUM_ENEMY_HYPE)
PHASE_ATK_SOLO = list(PHASE_ATK_SOLO) + list(_MORE.PHASE_ATK_SOLO_STRONG_MORE)
PHASE_DEF_SOLO = list(PHASE_DEF_SOLO) + list(_MORE.PHASE_DEF_SOLO_STRONG_MORE)
PHASE_ATK_DIALOGS = list(PHASE_ATK_DIALOGS) + list(_MORE.PHASE_ATK_DIALOGS_STRONG_MORE)
PHASE_DEF_DIALOGS = list(PHASE_DEF_DIALOGS) + list(_MORE.PHASE_DEF_DIALOGS_STRONG_MORE)


def _clean(lines):
    if isinstance(lines, str):
        return lines
    return ' '.join(str(x[1] if isinstance(x, (list, tuple)) else x) for x in lines)


def pick_phase_script(rng, human_role, vehicle_hot=False, recent_texts=()):
    """One emotionally charged mini-conversation for the 60s push window."""
    recent = set(str(x) for x in (recent_texts or ()))
    role = human_role if human_role in ('atk', 'def') else 'atk'
    if vehicle_hot and rng.random() < 0.46:
        return pick_vehicle_praise(rng, role, recent, theme='vehicle_praise')
    dialogs = PHASE_DEF_DIALOGS if role == 'def' else PHASE_ATK_DIALOGS
    solos = PHASE_DEF_SOLO if role == 'def' else PHASE_ATK_SOLO
    if not vehicle_hot:
        # Without a live vehicle signal, do not let incidental "装甲" wording
        # sneak a vehicle-themed line into the push celebration.
        dialogs = [sc for sc in dialogs if not any(VEHICLE_RE.search(x) for x in sc)]
        solos = [text for text in solos if not VEHICLE_RE.search(text)]
    script = _pick_fresh(rng, dialogs, recent)
    if script:
        return {'lines': [(role, x) for x in script],
                'theme': 'phase_hold' if role == 'def' else 'phase_excited', 'lang': None}
    text = _pick_fresh(rng, solos, recent)
    if not text:
        return None
    return {'lines': [(role, text)], 'theme': 'phase_hold' if role == 'def' else 'phase_excited', 'lang': None}


def pick_near_script(rng, tone, human_role, recent_texts=()):
    recent = set(str(x) for x in (recent_texts or ()))
    role = human_role if human_role in ('atk', 'def', 'ally', 'enemy') else 'atk'
    if tone == 'near_win':
        dialogs, solos, theme = NEAR_WIN_DIALOGS, NEAR_WIN_SOLO, 'near_win'
    elif tone == 'near_loss':
        dialogs, solos, theme = NEAR_LOSS_DIALOGS, NEAR_LOSS_SOLO, 'near_loss'
    else:
        return None
    script = _pick_fresh(rng, dialogs, recent)
    if script:
        return {'lines': [(role, x) for x in script], 'theme': theme, 'lang': None}
    text = _pick_fresh(rng, solos, recent)
    if text:
        return {'lines': [(role, text)], 'theme': theme, 'lang': None}
    return None


def pick_vehicle_praise(rng, human_role, recent_texts=(), theme='vehicle_praise'):
    recent = set(str(x) for x in (recent_texts or ()))
    role = human_role if human_role in ('atk', 'def', 'ally', 'enemy') else 'atk'
    script = _pick_fresh(rng, VEHICLE_PRAISE_DIALOGS, recent)
    if script:
        return {'lines': [(role, x) for x in script], 'theme': theme, 'lang': None}
    text = _pick_fresh(rng, VEHICLE_PRAISE_SOLO, recent)
    if text:
        return {'lines': [(role, text)], 'theme': theme, 'lang': None}
    return None


def pick_momentum_script(rng, tone, recent_texts=()):
    """A two-counter-mode scoring run from our perspective.

    ``tone == 'momentum_up'`` voices our own team after we cut into the
    opponent's lead (or stretched our own).  ``tone == 'momentum_down'``
    voices the *opposing* team after its margin suddenly grew.  The semantic
    role tokens are resolved against the real roster by the chat plugin.
    """
    recent = set(str(x) for x in (recent_texts or ()))
    if tone == 'momentum_up':
        role, dialogs, solos = 'ally', MOMENTUM_ALLY_DIALOGS, MOMENTUM_ALLY_SOLO
    elif tone == 'momentum_down':
        role, dialogs, solos = 'enemy', MOMENTUM_ENEMY_DIALOGS, MOMENTUM_ENEMY_SOLO
    else:
        return None
    script = _pick_fresh(rng, dialogs, recent)
    if script:
        return {'lines': [(role, x) for x in script], 'theme': tone, 'lang': None}
    text = _pick_fresh(rng, solos, recent)
    if text:
        return {'lines': [(role, text)], 'theme': tone, 'lang': None}
    return None


def _pick_fresh(rng, pool, recent):
    # 特殊语境也从全局未用池取新句；本小池用完时宁可不触发/回落普通台词，
    # 也不要在整个语料库还有新句时提前 LRU 轮换旧句。
    return roster_deck.choose_script(rng, pool, recent, allow_recycle=False)


# ---------------------------------------------------------------------------
# Optional vehicle telemetry from BF1BotAI's existing perf log.
# ---------------------------------------------------------------------------
def locate_perf_log(cfg, root=None):
    path = str((cfg or {}).get('roster_perf_log') or '').strip()
    if path and os.path.isfile(path):
        return path
    candidates = []
    if root:
        candidates += glob.glob(os.path.join(root, 'reports', 'brain_perf.log'))
    candidates += glob.glob(os.path.join(os.path.expanduser('~'), 'Desktop',
                                         'BF1BotAI*', 'reports', 'brain_perf.log'))
    candidates += glob.glob(os.path.join(os.path.expanduser('~'), 'Desktop',
                                         'BF1BotAI*', 'reports', '*perf*.log'))
    return max(candidates, key=os.path.getmtime) if candidates else ''


def read_vehicle_slots(path, now):
    """Return (slots, age, path).  Only the known perf line is parsed."""
    try:
        mtime = os.path.getmtime(path)
        age = max(0.0, float(now) - mtime)
        with open(path, 'rb') as f:
            try:
                f.seek(-4096, os.SEEK_END)
            except OSError:
                f.seek(0)
            tail = f.read().decode('utf-8', 'ignore')
        slots = None
        for line in reversed(tail.splitlines()):
            m = re.search(r'\bslots=(\d+)', line)
            if m:
                slots = int(m.group(1))
                break
        if slots is None:
            return None, age, path
        return slots, age, path
    except Exception:
        return None, 999.0, path


class LiveTracker:
    """Pure-ish state machine for phase pushes, near-result tone and vehicles."""

    def __init__(self, cfg=None, root=None):
        self.cfg = dict(cfg or {})
        self.root = root
        self.round_id = None
        self.kind = 'team'
        self.human_team = None
        self.human_role = None
        self.phase_active = False
        self.phase_started_at = 0.0
        self.phase_end_at = 0.0
        self.phase_count = 0
        self.phase_source = ''
        self.phase_side = None
        self.phase_tone = None
        self.phase_low = None
        self.phase_high = None
        self.near_tone = None
        self.last_tickets = None
        self.last_obs = None
        self.last_obs_at = 0.0
        self.last_events = []
        self.last_reason = 'waiting'
        self.ticket_window = deque(maxlen=4)
        self.rise_pending = False
        self.rise_count = 0
        self.rise_threshold = 0.0
        self.vehicle_slots = 0
        self.vehicle_seen_at = 0.0
        self.vehicle_path = ''
        self.vehicle_age = 999.0
        self.vehicle_last_check = 0.0
        self.vehicle_hot = False
        self.ref_tickets = None
        self.score_target = 0
        self.score_direction = ''
        self.momentum_gain = 0
        self.last_scores = None
        self.last_margin = None
        self.score_window = deque(maxlen=96)
        self.momentum_pending = None
        self.momentum_count = 0

    def reset_round(self, round_id=None):
        self.round_id = round_id
        self.phase_active = False
        self.phase_started_at = 0.0
        self.phase_end_at = 0.0
        self.phase_count = 0
        self.phase_source = ''
        self.phase_side = None
        self.phase_tone = None
        self.phase_low = None
        self.phase_high = None
        self.near_tone = None
        self.last_tickets = None
        self.last_obs = None
        self.last_obs_at = 0.0
        self.last_events = []
        self.last_reason = 'waiting'
        self.ticket_window.clear()
        self.rise_pending = False
        self.rise_count = 0
        self.rise_threshold = 0.0
        self.ref_tickets = None
        self.score_target = 0
        self.score_direction = ''
        self.momentum_gain = 0
        self.last_scores = None
        self.last_margin = None
        self.score_window.clear()
        self.momentum_pending = None
        self.momentum_count = 0
        # Vehicle telemetry is round-independent and may linger briefly.

    def _float(self, key, default):
        try:
            return float(self.cfg.get(key, default))
        except Exception:
            return float(default)

    def _int(self, key, default):
        try:
            return int(self.cfg.get(key, default))
        except Exception:
            return int(default)

    def phase(self, now):
        return bool(self.phase_active and now < self.phase_end_at)

    def _refresh_vehicle(self, now):
        if not bool(self.cfg.get('roster_phase_vehicle_enabled', True)):
            self.vehicle_slots = 0
            return
        if now - self.vehicle_last_check < 1.0:
            return
        self.vehicle_last_check = now
        path = locate_perf_log(self.cfg, self.root)
        self.vehicle_path = path
        if not path:
            self.vehicle_slots = 0
            return
        slots, age, path = read_vehicle_slots(path, now)
        self.vehicle_age = age
        fresh = self._float('roster_phase_vehicle_fresh', 4.0)
        if slots is not None and age <= fresh:
            self.vehicle_slots = slots
            if slots > 0:
                self.vehicle_seen_at = now
        else:
            self.vehicle_slots = 0

    def vehicle_available(self, now):
        self._refresh_vehicle(now)
        return bool(self.vehicle_slots > 0 and now - self.vehicle_seen_at <= 4.0)

    def _update_paired(self, obs, now, events):
        """Scoreboard-driven emotion for the non-Operations team modes.

        A sudden swing in the visible score margin starts one 60-second push
        window.  Individual observations are never trusted on their own: the
        swing must persist in two fresh samples.  The same mode-specific
        target also drives honest "about to win/lose" cues.  The window is
        deliberately not refreshed while a phase is active.
        """
        scores = obs.get('scores') if isinstance(obs, dict) else None
        if (obs.get('kind') not in ('tdm', 'paired') or
                not isinstance(scores, (list, tuple)) or len(scores) != 2):
            self.last_reason = 'score_parse'
            self.near_tone = None
            return
        try:
            left, right = int(scores[0]), int(scores[1])
        except (TypeError, ValueError):
            self.last_reason = 'score_parse'
            self.near_tone = None
            return
        checked, why = roster_stats.check_paired_scores(
            [left, right],
            {'score_target': self.score_target,
             'score_direction': self.score_direction},
            self.last_scores)
        if checked is None:
            # A missing leading digit or a crest caption misread as zero can
            # look like a massive swing.  Drop the invalid sample, keep the
            # last accepted scoreboard, and cancel any half-confirmed run.
            self.last_reason = why
            self.near_tone = None
            self.momentum_pending = None
            self.momentum_count = 0
            return
        left, right = checked

        self.last_scores = [left, right]
        margin = left - right
        self.last_margin = margin
        target = self.score_target
        direction = self.score_direction
        near_ratio = self._float('roster_phase_near_ratio', 0.12)
        self.near_tone = None
        if target > 0 and self.human_role in ('ally', 'enemy'):
            if direction == 'down':
                # Both teams' remaining resources count down.  The lower
                # number is the side closer to exhaustion.
                if left != right and min(left, right) <= target * near_ratio:
                    weaker_is_ally = left < right
                    if self.human_role == 'ally':
                        self.near_tone = 'near_loss' if weaker_is_ally else 'near_win'
                    else:
                        self.near_tone = 'near_win' if weaker_is_ally else 'near_loss'
            else:
                leader, trailing = max(left, right), min(left, right)
                if target <= 10:
                    edge = (leader >= target - 1 and
                            trailing <= int(target * 0.34))
                else:
                    edge = (leader >= target * (1.0 - near_ratio) and
                            trailing <= target * near_ratio)
                if edge and left != right and trailing >= 0:
                    ally_is_leader = left > right
                    if self.human_role == 'ally':
                        self.near_tone = 'near_win' if ally_is_leader else 'near_loss'
                    else:
                        self.near_tone = 'near_loss' if ally_is_leader else 'near_win'

        if self.phase_active:
            self.last_reason = 'phase_active'
            return
        if not bool(self.cfg.get('roster_phase_enabled', True)):
            self.last_reason = 'phase_disabled'
            self.momentum_pending = None
            self.momentum_count = 0
            return
        if target <= 0 or direction not in ('up', 'down'):
            self.last_reason = 'score_cap_missing'
            return
        gain = self._float('roster_phase_momentum_gain', 0.0)
        if gain <= 0:
            gain = float(self._int('roster_phase_momentum_gain', 0) or
                         self.momentum_gain)
        if gain <= 0:
            self.last_reason = 'momentum_gain_missing'
            return

        window_len = max(5.0, self._float('roster_phase_momentum_window', 45.0))
        cutoff = now - window_len
        while self.score_window and self.score_window[0][0] < cutoff:
            self.score_window.popleft()
        old = [m for _, m in self.score_window]
        self.score_window.append((now, margin))
        if not old:
            self.momentum_pending = None
            self.momentum_count = 0
            self.last_reason = 'score_warming'
            return

        # OCR can occasionally mis-read a single frame (for example 397 read
        # as 997).  Do not let the immediately preceding sample become the
        # baseline for the opposite swing: 0 -> 200 -> 0 is a spike returning
        # to normal, not an enemy momentum burst.
        base_old = old[:-1] if len(old) >= 2 else old
        pending = None
        swing = 0
        if margin - min(base_old) >= gain:
            pending = 'up'
            swing = margin - min(base_old)
            baseline = min(base_old)
        elif max(base_old) - margin >= gain:
            pending = 'down'
            swing = max(base_old) - margin
            baseline = max(base_old)
        if pending is None:
            self.momentum_pending = None
            self.momentum_count = 0
            self.last_reason = 'score_watching'
            return
        confirm = max(2, self._int('roster_phase_confirm', 2))
        if pending == self.momentum_pending:
            self.momentum_count += 1
        else:
            self.momentum_pending = pending
            self.momentum_count = 1
        self.last_reason = 'momentum_candidate'
        if self.momentum_count < confirm:
            return

        self.phase_active = True
        self.phase_started_at = now
        self.phase_end_at = now + max(5.0, self._float('roster_phase_duration', 60.0))
        self.phase_count += 1
        self.phase_source = 'score_run'
        self.phase_low = baseline
        self.phase_high = margin
        if pending == 'up':
            # The human's side is suddenly scoring more (cutting a deficit
            # or stretching a lead): joyful, push-on chatter from allies.
            self.phase_tone = 'momentum_up'
            self.phase_side = 'ally'
        else:
            # The opposing side is running away with the score: only that
            # side gets hype lines.  Our team does not celebrate being left.
            self.phase_tone = 'momentum_down'
            self.phase_side = 'enemy'
        self.momentum_pending = None
        self.momentum_count = 0
        self.score_window.clear()
        events.append('phase_start')
        self.last_reason = 'phase_active'
        self.vehicle_hot = bool(self.vehicle_available(now) and
                                 self.phase_side == 'ally' and self.phase(now))

    def update(self, round_id, now, obs, mode_name, team_to_channel=None,
               human_team=None, ref_tickets=None):
        now = float(now)
        events = []
        self.last_events = events
        round_id = str(round_id or '')
        if round_id != self.round_id:
            self.reset_round(round_id)
            self.last_events = events
        self.human_team = human_team
        team_to_channel = team_to_channel or {}
        try:
            role = team_to_channel.get(int(human_team)) if human_team is not None else None
        except Exception:
            role = None
        # AD maps to atk/def; every paired-score mode maps to ally/enemy.
        self.human_role = role if role in ('atk', 'def', 'ally', 'enemy') else None
        try:
            info = roster_stats.mode_info(mode_name)
        except Exception:
            info = {}
        self.kind = info.get('kind') or 'team'
        self.score_target = int(info.get('score_target') or 0)
        self.score_direction = str(info.get('score_direction') or '')
        self.momentum_gain = int(info.get('momentum_gain') or 0)
        self._refresh_vehicle(now)
        if self.phase_active and now >= self.phase_end_at:
            self.phase_active = False
            events.append('phase_end')
            self.last_reason = 'phase_ended'
            # The low-ticket samples that preceded the refill are still in the
            # short window.  Drop them on expiry, otherwise a normal reading
            # on the very tick the phase ends can look like a fresh refill and
            # immediately start the episode again.
            self.ticket_window.clear()
            self.rise_pending = False
            self.rise_count = 0
            self.score_window.clear()
            self.momentum_pending = None
            self.momentum_count = 0
        self.vehicle_hot = bool(
            self.vehicle_available(now) and self.phase(now) and
            (self.kind == 'ad' or self.phase_side == 'ally'))

        fresh_obs = obs is not None
        if fresh_obs:
            self.last_obs = dict(obs)
            self.last_obs_at = now
        if self.kind != 'ad':
            self.near_tone = None
            if self.kind == 'team' and info.get('paired'):
                if fresh_obs:
                    self._update_paired(obs, now, events)
                else:
                    self.last_reason = 'no_fresh_hud'
            else:
                self.last_reason = 'mode_not_supported'
            return events
        if not fresh_obs:
            # Do not invent a phase or result from stale HUD.
            self.last_reason = 'no_fresh_hud'
            self.near_tone = None
            return events
        tickets = obs.get('tickets')
        if not isinstance(tickets, int):
            self.last_reason = 'ad_parse'
            self.near_tone = None
            return events
        self.last_tickets = tickets
        self.last_obs_at = now
        self.last_reason = 'ad_watching'
        # Keep an independent running maximum so near-result cues still work
        # when the separate lopsided-mood tracker is disabled.
        self.ref_tickets = max(int(self.ref_tickets or 0), tickets)

        enabled = bool(self.cfg.get('roster_phase_enabled', True))
        min_jump = self._int('roster_phase_min_jump', 25)
        confirm = max(2, self._int('roster_phase_confirm', 2))
        low_cap = self._int('roster_phase_low_cap', 165)
        prior = list(self.ticket_window)
        base = min(prior) if prior else None
        candidate = False
        # One captured sector grants one phase.  During the 60-second episode
        # further ticket fluctuations are part of the same fight and must not
        # restart/refresh the countdown.
        if enabled and not self.phase_active and base is not None:
            threshold = max(base + min_jump, int(base * 1.25))
            # A real reinforcement jump after a captured sector is both large
            # and abrupt; a single stray OCR reading can never fire because the
            # high value must be confirmed on consecutive samples.
            if tickets >= threshold and base <= low_cap:
                candidate = True
                self._rise_threshold = threshold
                if self.rise_pending and tickets >= self._rise_threshold:
                    self.rise_count += 1
                else:
                    self.rise_pending = True
                    self.rise_count = 1
                if self.rise_count >= confirm:
                    self.phase_active = True
                    self.phase_started_at = now
                    self.phase_end_at = now + max(5.0, self._float('roster_phase_duration', 60.0))
                    self.phase_count += 1
                    self.phase_source = 'ad_ticket_refill'
                    self.phase_side = 'ally'
                    self.phase_tone = 'push'
                    self.phase_low = base
                    self.phase_high = tickets
                    self.rise_pending = False
                    self.rise_count = 0
                    self.ticket_window.clear()
                    self.ticket_window.append(tickets)
                    events.append('phase_start')
                    self.last_reason = 'phase_active'
                    candidate = True
            else:
                self.rise_pending = False
                self.rise_count = 0
        if not candidate:
            self.rise_pending = False
            self.rise_count = 0
        if not (events and 'phase_start' in events):
            self.ticket_window.append(tickets)
        if self.phase_active:
            self.last_reason = 'phase_active'
            self.vehicle_hot = bool(self.vehicle_available(now) and self.phase(now))

        # "About to lose" / "about to win": only meaningful when a trusted
        # reference pool exists.  The attacker pool is the only number on the
        # attack/defend HUD, so we never pretend to know the defender score.
        near_ratio = self._float('roster_phase_near_ratio', 0.12)
        ref = ref_tickets or self.ref_tickets
        if ref and ref >= 100:
            self.ref_tickets = int(ref)
            try:
                if tickets <= float(ref) * near_ratio and tickets > 0:
                    if self.human_role == 'atk':
                        self.near_tone = 'near_loss'
                    elif self.human_role == 'def':
                        self.near_tone = 'near_win'
                    else:
                        self.near_tone = None
                else:
                    self.near_tone = None
            except Exception:
                self.near_tone = None
        else:
            self.near_tone = None
        return events

    def snapshot(self, now):
        now = float(now)
        return {
            'human_role': self.human_role,
            'kind': self.kind,
            'phase_active': self.phase(now),
            'phase_remaining': round(max(0.0, self.phase_end_at - now), 1) if self.phase_active else 0.0,
            'phase_count': self.phase_count,
            'phase_source': self.phase_source,
            'phase_side': self.phase_side,
            'phase_tone': self.phase_tone,
            'phase_low': self.phase_low,
            'phase_high': self.phase_high,
            'near_tone': self.near_tone,
            'near_ratio': self._float('roster_phase_near_ratio', 0.12),
            'vehicle_slots': self.vehicle_slots,
            'vehicle_age': round(self.vehicle_age, 1),
            'vehicle_hot': bool(self.vehicle_hot and self.phase(now) and self.vehicle_available(now)),
            'vehicle_path': self.vehicle_path,
            'last_tickets': self.last_tickets,
            'last_scores': list(self.last_scores) if self.last_scores else None,
            'last_margin': self.last_margin,
            'momentum_gain': self.momentum_gain,
            'momentum_pending': self.momentum_pending,
            'score_target': self.score_target,
            'score_direction': self.score_direction,
            'reason': self.last_reason,
            'events': list(self.last_events),
        }
