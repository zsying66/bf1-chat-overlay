# -*- coding: utf-8 -*-
"""HUD mood sensor: read the live score HUD and track a lopsided round.

Only a fresh, stable HUD reading can start a mood phase.  If the HUD is
unreadable (wrong screen, game not foreground, OCR failure), the candidate is
cancelled; the reader never makes up a score.  The mood itself lasts three
minutes and has a cooldown so it cannot loop forever.
"""
import asyncio
import os
import re
import tempfile
import threading
import time

import game_capture
import roster_stats


ROOT = os.path.dirname(os.path.abspath(__file__))
TEMP_HUD = os.path.join(tempfile.gettempdir(), 'bf1_mood_hud.png')


DEFAULTS = {
    'roster_mood_enabled': True,
    'roster_mood_stable_seconds': 3.0,
    'roster_mood_duration': 180.0,
    'roster_mood_cooldown': 60.0,
    'roster_mood_ad_ratio': 0.30,
    'roster_mood_ad_max_flags': 1,
    'roster_mood_tdm_lead': 30,
    'roster_mood_ocr_interval': 1.1,
}


def _float(cfg, key, default):
    try:
        return float(cfg.get(key, default))
    except Exception:
        return float(default)


def _int(cfg, key, default):
    try:
        return int(cfg.get(key, default))
    except Exception:
        return int(default)


def _word_center(word):
    return (float(word['x']) + float(word['w']) / 2.0,
            float(word['y']) + float(word['h']) / 2.0)


def _is_tdm_mode(mode):
    n = roster_stats.normalize_mode(mode)
    compact = ''.join(ch for ch in n if ch.isalnum())
    return 'teamdeathmatch' in compact or compact == 'tdm'


def _vivid_counts(img, box, radius):
    """Count the HUD's saturated red/blue pixels around a letter box."""
    w, h = img.size
    x0 = max(0, int(box[0] - radius))
    y0 = max(0, int(box[1] - radius))
    x1 = min(w, int(box[0] + box[2] + radius))
    y1 = min(h, int(box[1] + box[3] + radius))
    red = blue = 0
    try:
        px = img.crop((x0, y0, x1, y1)).convert('RGB')
        for r, g, b in px.getdata():
            if r >= 170 and r - g >= 85 and r - b >= 85:
                red += 1
            elif b >= 190 and b - r >= 110 and b - g >= 55 and r < 110:
                blue += 1
    except Exception:
        pass
    return red, blue


def parse_ad_hud(words, img):
    """Parse the Operations/Breakthrough/Rush top-bar HUD.

    ``words`` are WinOCR words in full-frame pixels.  Only the attacker's
    numeric ticket counter is required: in these modes the defender has no
    corresponding public ticket number in the HUD.  WinOCR occasionally
    splits one counter into adjacent tokens (``1`` + ``78``), so all numeric
    tokens in the attacker-ticket window are joined left to right.
    """
    w, h = img.size
    nums = []
    for word in words:
        text = str(word.get('text') or '').strip()
        if not text:
            continue
        x, y = _word_center(word)
        if y >= h * 0.055:
            continue
        if not (0.39 * w <= x <= 0.525 * w):
            continue
        # Be forgiving about the common O-for-zero OCR confusion and stray
        # leading/trailing marks ("Z271", ".%241", "5,291").  Only digits are
        # taken from this narrow attacker-counter window.
        candidate = text.replace('O', '0').replace('o', '0')
        digits = ''.join(re.findall(r'\d', candidate))
        if digits:
            nums.append((x, digits))
    if not nums:
        return None
    nums.sort(key=lambda item: item[0])
    digits = ''.join(item[1] for item in nums)
    # A counter in these modes is at most three digits.  OCR sometimes puts
    # a stray glyph in front of the whole number; the visible counter is the
    # trailing three-digit group.
    digits = digits[-3:]
    try:
        tickets = int(digits)
    except Exception:
        return None
    if not (0 <= tickets <= 999):
        return None
    return {'kind': 'ad', 'tickets': tickets}


_SCORE_CHARS = str.maketrans({'O': '0', 'o': '0', 'I': '1', 'l': '1',
                              '|': '1'})
_CLOCK_RE = re.compile(r'[0-9OoIl|]{1,2}\s*[:;]\s*[0-9OoIl|]{2}')


def _score_prefix(text):
    """Extract a leading counter from one OCR word.

    WinOCR sometimes glues the team flag's caption to the neighbouring score
    (``6'p:``) and sometimes reads a zero as ``o``.  Only the leading numeric
    run is useful; a flag-only token such as ``v,`` or ``p:`` yields nothing.
    """
    text = str(text or '').strip()
    m = re.match(r'[0-9OoIl|]+', text)
    if not m:
        return ''
    run = m.group(0)
    # Legacy TDM OCR glued the flag caption onto a real digit (``6'p:``);
    # a real leading digit may therefore keep its trailing caption.  Do NOT
    # treat the leading "o" of an ordinary word such as the crest caption
    # "ocr" as a score zero: that once turned [112, 43] into [1120, 43].
    if not any(ch.isdigit() for ch in run):
        trailing = text[m.end():]
        if any(ch.isalpha() for ch in trailing):
            return ''
    return run.translate(_SCORE_CHARS)


def parse_paired_hud(words, img):
    """Parse a two-counter BF1 team-mode HUD (TDM, Conquest, Domination...).

    The map's clock sits between the two coloured score bars.  Scores are the
    numbers immediately outside the two flag crests, *not* the clock digits or
    stray glyphs from the crest captions.  We require an explicit clock token
    to anchor the layout and a complete number on each side.  Missing sides
    are never guessed as zero.  The returned scores are [left, right] in the
    order displayed; BF1 places the human team on the left.
    """
    w, h = img.size
    if not words:
        return None
    row = []
    for word in words:
        try:
            text = str(word.get('text') or '').strip()
            x, y, ww, hh = (float(word['x']), float(word['y']),
                            float(word['w']), float(word['h']))
        except (KeyError, TypeError, ValueError):
            continue
        if not text or y + hh / 2.0 >= h * 0.06:
            continue
        row.append((x, y, ww, hh, text))
    # Anchor on the mm:ss clock between the bars.  A colon is required: a
    # score/flag glyph without one can never be mistaken for the clock.
    clocks = [(abs((x + ww / 2.0) - 0.5 * w), x, x + ww)
              for x, y, ww, hh, text in row
              if _CLOCK_RE.search(text) and 0.46 * w <= x + ww / 2.0 <= 0.54 * w
              and any(ch.isdigit() for ch in text)]
    if not clocks:
        return None
    _, timer_left, timer_right = min(clocks, key=lambda item: item[0])
    half_gap = 0.018 * w
    timer_mid = (timer_left + timer_right) / 2.0

    def side_value(side):
        parts = []
        for x, y, ww, hh, text in sorted(row, key=lambda item: item[0]):
            # Skip the clock word itself.  Do not skip every word containing
            # a colon: WinOCR glued a crest's caption onto the left score as
            # "6'p:" in a real TDM capture.
            if x == timer_left and abs((x + ww) - timer_right) < 0.5:
                continue
            cx = x + ww / 2.0
            if abs(cx - timer_mid) > 0.5 * w:
                continue
            if side == 'left':
                # Check the left edge: WinOCR can glue the left score and its
                # flag into one word ("6'p:"), while an icon-only word such
                # as "o:" or "p:" starts much closer to the clock.
                if not (0.42 * w <= x < timer_left - half_gap):
                    continue
            else:
                if not (timer_right + half_gap <= x + ww <= 0.58 * w):
                    continue
            digits = _score_prefix(text)
            if digits:
                parts.append(digits)
        if not parts:
            return None
        value_text = ''.join(parts)
        if len(value_text) > 4:
            return None
        return int(value_text)

    left, right = side_value('left'), side_value('right')
    if left is None or right is None:
        return None
    if not (0 <= left <= 9999 and 0 <= right <= 9999):
        return None
    return {'kind': 'paired', 'scores': [left, right]}


def parse_tdm_hud(words, img):
    """Backward-compatible TDM wrapper around the paired-score parser."""
    parsed = parse_paired_hud(words, img)
    if parsed:
        return {'kind': 'tdm', 'scores': parsed['scores']}
    return None


class MoodTracker:
    """Pure-ish state machine driven once per overlay tick.

    Events: mood_start, mood_end.  ``weak_team`` / ``strong_team`` are real
    teamIds.  The caller maps them to displayed role tokens via team_to_channel.
    """

    def __init__(self, cfg=None):
        self.cfg = dict(cfg or {})
        self.round_id = None
        self.active = False
        self.weak_team = None
        self.strong_team = None
        self.source = ''
        self.candidate_key = None
        self.candidate_since = None
        self.ad_ref_tickets = None
        self.last_paired_scores = None
        self.ad_ref_pending = None
        self.ad_ref_pending_count = 0
        self.active_since = 0.0
        self.end_at = 0.0
        self.cooldown_until = 0.0
        self.trigger_count = 0
        self.end_count = 0
        self.last_events = []
        self.last_reason = 'waiting'
        self.last_obs = None
        self.last_obs_at = 0.0

    def reset_round(self, round_id=None):
        self.round_id = round_id
        self.active = False
        self.weak_team = None
        self.strong_team = None
        self.source = ''
        self.candidate_key = None
        self.candidate_since = None
        self.ad_ref_tickets = None
        self.last_paired_scores = None
        self.ad_ref_pending = None
        self.ad_ref_pending_count = 0
        self.active_since = 0.0
        self.end_at = 0.0
        self.cooldown_until = 0.0
        self.last_events = []
        self.last_reason = 'waiting'
        self.last_obs = None
        self.last_obs_at = 0.0

    def is_active(self, now=None):
        now = time.time() if now is None else float(now)
        return bool(self.active and now < self.end_at)

    def weak_token(self, team_to_channel):
        try:
            return (team_to_channel or {}).get(self.weak_team)
        except Exception:
            return None

    def strong_token(self, team_to_channel):
        try:
            return (team_to_channel or {}).get(self.strong_team)
        except Exception:
            return None

    def _params(self):
        cfg = self.cfg
        return {
            'stable': max(0.0, _float(cfg, 'roster_mood_stable_seconds', 3.0)),
            'duration': max(1.0, _float(cfg, 'roster_mood_duration', 180.0)),
            'cooldown': max(0.0, _float(cfg, 'roster_mood_cooldown', 60.0)),
            'ratio': _float(cfg, 'roster_mood_ad_ratio', 0.30),
            'max_flags': _int(cfg, 'roster_mood_ad_max_flags', 1),
            'lead': _int(cfg, 'roster_mood_tdm_lead', 30),
        }

    def update(self, round_id, now, obs, mode_name, roles=None, human_team=None):
        now = float(now)
        events = []
        self.last_events = events
        round_id = str(round_id or '')
        if round_id != self.round_id:
            self.reset_round(round_id)
            self.last_events = events

        if self.active:
            if now < self.end_at:
                self.last_reason = 'active'
                return events
            self.active = False
            self.end_count += 1
            self.cooldown_until = now + max(0.0, _float(self.cfg, 'roster_mood_cooldown', 60.0))
            self.last_reason = 'cooldown'
            self.candidate_key = None
            self.candidate_since = None
            events.append('mood_end')

        if now < self.cooldown_until:
            self.last_reason = 'cooldown'
            return events
        if not bool(self.cfg.get('roster_mood_enabled', True)):
            self.last_reason = 'disabled'
            return events

        info = roster_stats.mode_info(mode_name)
        kind = info.get('kind') or 'team'
        weak = strong = None
        source = ''
        reason = 'no_trigger'
        if obs is None:
            self.candidate_key = None
            self.candidate_since = None
            self.last_reason = 'no_fresh_hud'
            return events
        self.last_obs = dict(obs)
        self.last_obs_at = now

        if kind == 'ad':
            tickets = obs.get('tickets')
            if isinstance(tickets, int):
                if self.ad_ref_tickets is None:
                    self.ad_ref_tickets = tickets
                elif tickets > self.ad_ref_tickets:
                    # Never let one stray OCR frame (e.g. 175 -> 675) raise
                    # the whole-round baseline and make later normal play
                    # look like a collapse.  A real higher starting pool must
                    # persist for several samples before it becomes the ref.
                    if tickets == self.ad_ref_pending:
                        self.ad_ref_pending_count += 1
                    else:
                        self.ad_ref_pending = tickets
                        self.ad_ref_pending_count = 1
                    need = max(2, _int(self.cfg, 'roster_mood_ref_confirm', 3))
                    if self.ad_ref_pending_count >= need:
                        self.ad_ref_tickets = tickets
                        self.ad_ref_pending = None
                        self.ad_ref_pending_count = 0
                else:
                    self.ad_ref_pending = None
                    self.ad_ref_pending_count = 0
                limit = self.ad_ref_tickets * _float(self.cfg, 'roster_mood_ad_ratio', 0.30)
                # Only the attacking side's tickets are shown numerically in
                # these modes; a low count therefore means the attackers are
                # the side collapsing.  Never invent a defender score.
                if tickets <= limit:
                    atk_team = (roles or {}).get('atk')
                    def_team = (roles or {}).get('def')
                    if atk_team in (1, 2) and def_team in (1, 2) and atk_team != def_team:
                        weak, strong, source = int(atk_team), int(def_team), 'ad_low_tickets'
                    else:
                        reason = 'roles_unavailable'
                else:
                    reason = 'ad_not_low'
            else:
                reason = 'ad_parse'
        elif kind == 'team' and info.get('paired'):
            # Two-counter team modes: the HUD scores rise (most modes) or
            # drain (Frontline), but in both layouts the visibly lower score
            # belongs to the side under pressure.  Use each mode's own gap
            # threshold instead of applying TDM's 30-point gap to a 1,000
            # point Conquest bar.
            scores = obs.get('scores') or []
            if (obs.get('kind') in ('tdm', 'paired') and
                    isinstance(scores, (list, tuple)) and len(scores) == 2):
                checked, why = roster_stats.check_paired_scores(
                    scores, info, self.last_paired_scores)
                if checked is None:
                    reason = why
                    self.candidate_key = None
                    self.candidate_since = None
                else:
                    self.last_paired_scores = list(checked)
                    left, right = checked
                    human = int(human_team or 1)
                    if human not in (1, 2):
                        human = 1
                    other = 2 if human == 1 else 1
                    left_team = human
                    right_team = other
                    is_tdm = _is_tdm_mode(mode_name)
                    gap = (_int(self.cfg, 'roster_mood_tdm_lead', 30) if is_tdm
                           else int(info.get('mood_lead') or 30))
                    src = 'tdm_lead' if is_tdm else 'score_lead'
                    if abs(left - right) >= gap:
                        if left < right:
                            weak, strong, source = left_team, right_team, src
                        else:
                            weak, strong, source = right_team, left_team, src
                    else:
                        reason = 'score_close'
            else:
                reason = 'score_parse'
        else:
            reason = 'mode_not_supported'

        if weak and strong and weak != strong:
            key = (source, weak, strong)
            if key != self.candidate_key:
                self.candidate_key = key
                self.candidate_since = now
            since = self.candidate_since if self.candidate_since is not None else now
            stable_for = now - float(since)
            stable = max(0.0, _float(self.cfg, 'roster_mood_stable_seconds', 3.0))
            if stable_for + 1e-6 >= stable:
                self.active = True
                self.weak_team = weak
                self.strong_team = strong
                self.source = source
                self.active_since = now
                self.end_at = now + max(1.0, _float(self.cfg, 'roster_mood_duration', 180.0))
                self.trigger_count += 1
                self.last_reason = 'active'
                events.append('mood_start')
            else:
                self.last_reason = 'settling'
        else:
            self.candidate_key = None
            self.candidate_since = None
            if self.last_reason not in ('roles_unavailable',):
                self.last_reason = reason
        return events

    def snapshot(self, now):
        now = float(now)
        return {
            'enabled': bool(self.cfg.get('roster_mood_enabled', True)),
            'active': bool(self.active and now < self.end_at),
            'source': self.source,
            'weak_team': self.weak_team,
            'strong_team': self.strong_team,
            'remaining': round(max(0.0, self.end_at - now), 1) if self.active else 0.0,
            'candidate_for': round(max(0.0, now - float(
                self.candidate_since if self.candidate_since is not None else now)), 1) if self.candidate_key else 0.0,
            'trigger_count': self.trigger_count,
            'end_count': self.end_count,
            'reason': self.last_reason,
            'last_obs': self.last_obs,
            'ad_ref_tickets': self.ad_ref_tickets,
        }


class HudReader:
    """Background OCR probe; writes a timestamped observation to shared state."""

    def __init__(self, ctx, shared_state):
        self.ctx = ctx
        self.state = shared_state
        self._last_good_obs = None
        self._last_good_at = 0.0
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._thread_main,
                                       name='bf1-mood-hud', daemon=True)

    def start(self):
        if not self.thread.is_alive():
            self.thread.start()

    def _publish(self, **kwargs):
        rec = {'ts': time.time(), 'obs': None, 'raw_text': '', 'error': ''}
        rec.update(kwargs)
        self.state['hud'] = rec

    def _thread_main(self):
        try:
            asyncio.run(self._loop())
        except Exception as exc:
            self._publish(error='hud reader stopped: %r' % (exc,))

    async def _loop(self):
        from winsdk.windows.media.ocr import OcrEngine
        from winsdk.windows.graphics.imaging import BitmapDecoder
        from winsdk.windows.storage import StorageFile
        from winsdk.windows.globalization import Language
        eng = None
        for tag in ('en-US', 'en-GB'):
            try:
                eng = OcrEngine.try_create_from_language(Language(tag))
            except Exception:
                eng = None
            if eng is not None:
                break
        if eng is None:
            eng = OcrEngine.try_create_from_user_profile_languages()
        if eng is None:
            self._publish(error='no OCR engine')
            return

        while not self.stop_event.is_set() and not self.state.get('stop'):
            try:
                cfg = self.ctx.cfg if hasattr(self.ctx, 'cfg') else {}
                interval = max(0.5, _float(cfg, 'roster_mood_ocr_interval', 1.1))
            except Exception:
                interval = 1.1
            try:
                await asyncio.sleep(interval)
                info = self.state.get('mode') or {}
                mode = str(info.get('mode') or '')
                is_ad = bool(info.get('ad'))
                is_paired = (not is_ad) and bool(info.get('paired'))
                # The DB is the source of truth for which score layout to read.
                # While between rounds/unavailable there is no fresh observation.
                if not (is_ad or is_paired):
                    self._publish(error='waiting for a supported score HUD')
                    continue
                img = game_capture.grab_game_image(require_foreground=True)
                if img is None:
                    self._publish(error='game not foreground or capture failed')
                    continue
                w, h = img.size
                # WinOCR misses the tiny score bar when fed the whole 2560px
                # strip, so OCR a compact centre crop and map every word box
                # back to full-frame pixels.  The two HUD families need
                # different image treatments:
                #  * AD attacker ticket: white numerals on a blue block.
                #    Binarizing them fixed intermittent 179 -> 79 drops.
                #  * Paired team scores: tiny white digits on changing
                #    blue/red fills with dark outlines.  Binarization ate
                #    the digits entirely; plain grayscale at 2x reads them
                #    reliably.  Never feed the clock or crests into scores.
                from PIL import Image, ImageOps
                left = int(w * 0.39)
                right = int(w * 0.63)
                crop_box = (left, 0, right, int(h * 0.075))
                gray = ImageOps.grayscale(img.crop(crop_box))
                if is_ad:
                    roi = ImageOps.autocontrast(gray)
                    roi = roi.point(lambda p: 255 if p > 195 else 0)
                    scale = 2.5
                else:
                    roi = gray
                    scale = 2.0
                roi = roi.resize((int(roi.width * scale), int(roi.height * scale)),
                                 Image.LANCZOS)
                fd, hud_path = tempfile.mkstemp(prefix='bf1_mood_hud_',
                                                suffix='.png')
                os.close(fd)
                try:
                    roi.save(hud_path)
                    # Keep a quiet optional debug copy for calibration.
                    if cfg.get('roster_mood_debug'):
                        roi.save(os.path.join(ROOT, 'mood_hud_debug.png'))
                    sf = await StorageFile.get_file_from_path_async(hud_path)
                    stream = await sf.open_read_async()
                    dec = await BitmapDecoder.create_async(stream)
                    bitmap = await dec.get_software_bitmap_async()
                    result = await eng.recognize_async(bitmap)
                    try:
                        stream.close()
                    except Exception:
                        pass
                finally:
                    try:
                        os.remove(hud_path)
                    except OSError:
                        pass
                words = []
                for line in result.lines:
                    for wd in line.words:
                        br = wd.bounding_rect
                        words.append({'text': str(wd.text or ''),
                                      'x': left + float(br.x) / scale,
                                      'y': float(br.y) / scale,
                                      'w': float(br.width) / scale,
                                      'h': float(br.height) / scale})
                raw = str(result.text or '')
                if cfg.get('roster_mood_debug'):
                    try:
                        with open(os.path.join(ROOT, 'mood_hud_debug.txt'), 'w', encoding='utf-8') as f:
                            f.write(raw + '\n' + repr(words) + '\n')
                    except Exception:
                        pass
                if is_ad:
                    obs = parse_ad_hud(words, img)
                elif is_paired:
                    if _is_tdm_mode(mode):
                        obs = parse_tdm_hud(words, img)
                    else:
                        obs = parse_paired_hud(words, img)
                else:
                    obs = None
                # A single dropped glyph or two can happen from HUD motion or
                # a bright background.  Keep the last valid HUD reading for a
                # very short bridge so the 3-second confirmation does not
                # restart on one bad frame.  It can never outlive a round
                # transition (2.5s << the 12s freshness window).
                now = time.time()
                if obs is not None:
                    self._last_good_obs = dict(obs)
                    self._last_good_at = now
                elif (self._last_good_obs is not None and
                      now - self._last_good_at <= 2.5):
                    obs = dict(self._last_good_obs)
                    obs['cached_for'] = round(now - self._last_good_at, 2)
                self._publish(obs=obs, raw_text=raw, words=words,
                              error='' if obs is not None else 'HUD not readable')
            except Exception as exc:
                self._publish(error='%r' % (exc,))
