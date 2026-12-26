# -*- coding: utf-8 -*-
"""Read the live BF1Offline stats DB and track per-life / drama events."""
import os
import pathlib
import re
import sqlite3


def normalize_mode(raw):
    return re.sub(r'\d+$', '', str(raw or '').strip()).lower()


# Modes whose top-centre HUD shows two numeric team counters.  The first
# value is the human player's team.  "up" means the two bars rise toward the
# winning score; "down" means both pools drain toward zero.  The thresholds
# are templates used by the mood/momentum watchers, not assumptions about an
# arbitrary OCR reading.
PAIRED_SCORE_CAPS = {
    'teamdeathmatch': {'score_direction': 'up', 'score_target': 100,
                        'mood_lead': 30, 'momentum_gain': 8},
    'tdm': {'score_direction': 'up', 'score_target': 100,
            'mood_lead': 30, 'momentum_gain': 8},
    'conquest': {'score_direction': 'up', 'score_target': 1000,
                 'mood_lead': 300, 'momentum_gain': 80},
    'domination': {'score_direction': 'up', 'score_target': 200,
                   'mood_lead': 60, 'momentum_gain': 16},
    'frontline': {'score_direction': 'down', 'score_target': 100,
                  'mood_lead': 30, 'momentum_gain': 8},
    'warpigeon': {'score_direction': 'up', 'score_target': 3,
                  'mood_lead': 2, 'momentum_gain': 1},
    'supremacy': {'score_direction': 'up', 'score_target': 200,
                  'mood_lead': 60, 'momentum_gain': 16},
    'possession': {'score_direction': 'up', 'score_target': 1000,
                   'mood_lead': 300, 'momentum_gain': 80},
}


def mode_info(raw):
    """Return HUD/mood capability metadata for a BF1Offline mode id.

    ``ad`` is the attacker-ticket-only layout (Operations/Breakthrough/Rush).
    ``paired`` is the two-numerical-counter layout used by the other team
    modes.  Callers must still require a complete fresh OCR observation;
    capability metadata alone never invents a score.
    """
    norm = normalize_mode(raw)
    label = re.sub(r'\d+$', '', str(raw or '')).strip() or '未知模式'
    ad = False
    if 'breakthrough' in norm:
        label, ad = '突破模式', True
    elif norm.startswith('rush'):
        label, ad = '突袭', True
    elif 'operation' in norm:
        label, ad = '行动模式', True
    elif 'teamdeathmatch' in norm or norm == 'tdm':
        label = '团队死斗'
    elif 'conquest' in norm:
        label = '征服'
    elif 'domination' in norm:
        label = '抢攻'
    elif 'frontline' in norm:
        label = '前线'
    elif 'warpigeon' in norm:
        label = '战争信鸽'
    elif 'supremacy' in norm:
        label = '据点争夺'
    elif 'possession' in norm:
        label = '占领'
    key = re.sub(r'[^a-z0-9]', '', norm)
    if 'teamdeathmatch' in key:
        key = 'teamdeathmatch'
    elif key.startswith('rush'):
        key = 'rush'
    caps = None
    if not ad:
        if key in PAIRED_SCORE_CAPS:
            caps = PAIRED_SCORE_CAPS[key]
        else:
            for token, cap in PAIRED_SCORE_CAPS.items():
                if token and token in key:
                    caps = cap
                    break
    info = {'raw': str(raw or ''), 'mode': norm, 'label': label,
            'ad': bool(ad), 'kind': 'ad' if ad else 'team',
            'paired': bool(caps is not None),
            'score_direction': '', 'score_target': 0,
            'mood_lead': 0, 'momentum_gain': 0}
    if caps:
        info.update(caps)
    return info


def check_paired_scores(scores, info, previous=None):
    """Reject impossible readings before either emotion tracker consumes them.

    WinOCR occasionally drops a leading digit (136 -> 43) or appends a zero
    from the crest artwork (112 -> 1120).  Those are not small errors: they
    can look like a huge comeback or collapse.  A real pair must stay within
    the mode's winning score.  For rising counters it can never go backwards;
    ``previous`` is the last pair accepted for the same round.  Down-counting
    layouts are only range-checked here because their exact reset behaviour
    still needs a live fixture.

    Returns ``([left, right], 'ok')`` or ``(None, reason)``.
    """
    try:
        left, right = int(scores[0]), int(scores[1])
    except (TypeError, ValueError, IndexError):
        return None, 'score_parse'
    target = int((info or {}).get('score_target') or 0)
    direction = str((info or {}).get('score_direction') or '')
    if target <= 0 or direction not in ('up', 'down'):
        return None, 'score_cap_missing'
    if not (0 <= left <= target and 0 <= right <= target):
        return None, 'score_out_of_range'
    if direction == 'up' and previous is not None:
        try:
            prev_left, prev_right = int(previous[0]), int(previous[1])
        except (TypeError, ValueError, IndexError):
            prev_left = prev_right = -1
        if left < prev_left or right < prev_right:
            return None, 'score_regressed'
    return [left, right], 'ok'


def read_round(db_path):
    """Return newest participated round, or None if absent/locked/unreadable."""
    if not db_path or not os.path.exists(db_path):
        return None
    uri = pathlib.Path(db_path).resolve().as_uri() + '?mode=ro'
    con = None
    try:
        con = sqlite3.connect(uri, uri=True, timeout=0.25)
        con.execute('PRAGMA query_only=ON')
        con.row_factory = sqlite3.Row
        # rounds.id is a random UUID, not a sequence.  Ordering by it returns
        # whichever old round happens to sort highest, so live performance was
        # compared against a stale row (always 0/0 in one match).  SQLite's
        # implicit rowid is insertion order and reflects the current round.
        r = con.execute(
            'SELECT rowid AS row_id, id, level, mode, team, completed, participated, '
            'kills, deaths, score, seconds, observed, identity FROM rounds '
            'WHERE participated = 1 ORDER BY rowid DESC LIMIT 1').fetchone()
        if not r:
            return None
        d = dict(r)
        # BF1Offline writes UUID-like strings here (not integers).
        d['id'] = str(d.get('id') or '')
        d['team'] = int(d.get('team') or 0)
        d['completed'] = int(d.get('completed') or 0)
        d['participated'] = int(d.get('participated') or 0)
        d['kills'] = int(d.get('kills') or 0)
        d['deaths'] = int(d.get('deaths') or 0)
        return d
    except Exception:
        return None
    finally:
        try:
            if con is not None:
                con.close()
        except Exception:
            pass


class PerformanceTracker:
    """Pure-ish state machine: feed newest DB row each poll, inspect its snapshot.

    Events returned by update():
      round_new, hype_start, noob_call, aftermath_scheduled, hype_end
    """

    def __init__(self, cfg=None):
        self.cfg = dict(cfg or {})
        self.round_id = None
        self.kills = 0
        self.deaths = 0
        self.life_kills = 0
        self.streak_threshold = 5
        self.streak_triggered = False
        self.pro_rolled = False
        self.guarantee_done = False
        self.pro_rolls = 0
        self.pro_fails = 0
        self.pro_guaranteed = 0
        self.last_hype_reason = ''
        self.hype_start = None
        self.aftermath = []
        self.hype_count = 0
        self.noob_count = 0
        self.last_events = []
        self.last_event_time = 0.0

    def _cfg_float(self, key, default):
        try:
            return float(self.cfg.get(key, default))
        except Exception:
            return float(default)

    def _cfg_int(self, key, default):
        try:
            return int(self.cfg.get(key, default))
        except Exception:
            return int(default)

    @property
    def burst(self):
        return self._cfg_float('hype_burst_seconds', 30.0)

    @property
    def duration(self):
        return self._cfg_float('hype_total_seconds', 60.0)

    @property
    def noob_chance(self):
        return self._cfg_float('roster_noob_chance', 0.30)

    @property
    def noob_min_deaths(self):
        return self._cfg_int('roster_noob_min_deaths', 4)

    @property
    def noob_ratio(self):
        return self._cfg_int('roster_noob_kd_ratio', 4)

    @property
    def pro_chance(self):
        """Probability of the ordinary multi-kill reaction, once per life."""
        try:
            return max(0.0, min(1.0, self._cfg_float('roster_pro_chance', 0.30)))
        except Exception:
            return 0.30

    @property
    def pro_guarantee(self):
        """A single-life killing spree at/above this count is always voiced."""
        return max(1, self._cfg_int('roster_pro_guarantee', 12))

    def _reset_round(self, row, now, rng):
        self.round_id = str(row.get('id') or '')
        self.kills = int(row.get('kills') or 0)
        self.deaths = int(row.get('deaths') or 0)
        self.life_kills = 0
        lo = self._cfg_int('roster_streak_min', 5)
        hi = self._cfg_int('roster_streak_max', 7)
        if hi < lo:
            lo, hi = hi, lo
        self.streak_threshold = int(rng.randint(lo, hi))
        self.streak_triggered = False
        self.pro_rolled = False
        self.guarantee_done = False
        self.pro_rolls = 0
        self.pro_fails = 0
        self.pro_guaranteed = 0
        self.last_hype_reason = ''
        self.hype_start = None
        self.aftermath = []
        self.hype_count = 0
        self.noob_count = 0
        self.last_event_time = now

    def phase(self, now):
        if self.hype_start is None:
            return 'none'
        el = now - self.hype_start
        if el < self.burst:
            return 'burst'
        if el < self.duration:
            return 'aftermath'
        return 'none'

    def _bad_kd(self, kills, deaths):
        return deaths >= self.noob_min_deaths and deaths >= self.noob_ratio * max(0, kills)

    def _begin_hype(self, now, events, reason):
        """Start a fresh PRO burst. A new trigger always opens its own window."""
        self.streak_triggered = True
        self.hype_start = now
        self.aftermath = []
        self.hype_count += 1
        events.append('hype_start')
        self.last_hype_reason = reason

    def update(self, row, now, rng):
        events = []
        if not row:
            return events
        rid = str(row.get('id') or '')
        if rid != self.round_id:
            self._reset_round(row, now, rng)
            events.append('round_new')
            self.last_events = events
            self.last_event_time = now
            return events
        kills = int(row.get('kills') or 0)
        deaths = int(row.get('deaths') or 0)
        dk = max(0, kills - self.kills)
        dd = max(0, deaths - self.deaths)
        if dk:
            # 连杀播报分两层：
            # 1) 本次单命首次达到随机多杀门槛（5–7）时，只掷一次 30% 概率骰；
            # 2) 单命累计到 12 杀（可配置）时独立保底，哪怕概率骰已经命中或落空，
            #    也会再开一个完整的 PRO 高光窗口；每一条命只在 12 杀这一档触发一次。
            before = self.life_kills
            after = before + dk
            gate = self.pro_guarantee
            # 同一批数据从门槛以下直接跨到 12 杀时，只走保底，不重复触发概率事件。
            if (not self.pro_rolled and before < self.streak_threshold <= after
                    and after < gate):
                self.pro_rolled = True
                self.pro_rolls += 1
                if rng.random() < self.pro_chance:
                    self._begin_hype(now, events, 'probability')
                else:
                    self.pro_fails += 1
            self.life_kills = after
            if after >= gate and not self.guarantee_done:
                self.guarantee_done = True
                self.pro_guaranteed += 1
                self._begin_hype(now, events, 'guaranteed_spree')
        if dd:
            for _ in range(dd):
                if self._bad_kd(kills, deaths) and rng.random() < self.noob_chance:
                    self.noob_count += 1
                    events.append('noob_call')
            self.life_kills = 0
            lo = self._cfg_int('roster_streak_min', 5)
            hi = self._cfg_int('roster_streak_max', 7)
            if hi < lo:
                lo, hi = hi, lo
            self.streak_threshold = int(rng.randint(lo, hi))
            self.streak_triggered = False
            self.pro_rolled = False
            self.guarantee_done = False

        if self.hype_start is not None:
            el = now - self.hype_start
            if el >= self.duration:
                self.hype_start = None
                self.aftermath = []
                events.append('hype_end')
            elif el >= self.burst and not self.aftermath:
                n_lo = self._cfg_int('hype_aftermath_min', 1)
                n_hi = self._cfg_int('hype_aftermath_max', 2)
                if n_hi < n_lo:
                    n_lo, n_hi = n_hi, n_lo
                n = int(rng.randint(n_lo, n_hi))
                lo = max(self.hype_start + self.burst + 0.4, now + 0.6)
                hi = self.hype_start + self.duration - 0.8
                if hi <= lo:
                    hi = lo + 1.0
                times = sorted(rng.uniform(lo, hi) for _ in range(n))
                self.aftermath = [{'at': float(t), 'done': False} for t in times]
                events.append('aftermath_scheduled')

        self.kills = kills
        self.deaths = deaths
        self.last_events = events
        if events:
            self.last_event_time = now
        return events

    def take_due_afterthoughts(self, now):
        n = 0
        for x in self.aftermath:
            if not x.get('done') and float(x.get('at', 0)) <= now:
                x['done'] = True
                n += 1
        return n

    def snapshot(self, now):
        phase = self.phase(now)
        return {
            'round_id': self.round_id,
            'kills': self.kills,
            'deaths': self.deaths,
            'life_kills': self.life_kills,
            'streak_threshold': self.streak_threshold,
            'streak_triggered': self.streak_triggered,
            'pro_chance': self.pro_chance,
            'pro_guarantee': self.pro_guarantee,
            'pro_rolled': self.pro_rolled,
            'guarantee_done': self.guarantee_done,
            'pro_rolls': self.pro_rolls,
            'pro_fails': self.pro_fails,
            'pro_guaranteed': self.pro_guaranteed,
            'last_hype_reason': self.last_hype_reason,
            'phase': phase,
            'hype_count': self.hype_count,
            'noob_count': self.noob_count,
            'hype_elapsed': (round(now - self.hype_start, 1) if self.hype_start is not None else None),
            'aftermath_times': [round(float(x['at']), 1) for x in self.aftermath],
            'afterthoughts_done': sum(1 for x in self.aftermath if x.get('done')),
            'last_events': list(self.last_events),
        }
