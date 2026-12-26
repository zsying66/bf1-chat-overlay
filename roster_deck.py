# -*- coding: utf-8 -*-
"""Persistent least-recently-used deck for every chat catalogue.

v1 remembered only "used / not used"; once a pool ran dry the whole global
history could be cleared and familiar lines came back almost immediately.
v2 keeps a monotonic use stamp for every line.  Unseen lines always win.  When
a specific pool is exhausted, only that pool rotates, oldest-used first; the
rest of the history stays intact.  Calendar scopes let yearly festival lines
open a fresh lap next year without erasing ordinary chatter history.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import unicodedata

ROOT = os.path.dirname(os.path.abspath(__file__))
DECK_VERSION = 'bf1-corpus-deck-v2'
LEGACY_VERSION = 'bf1-corpus-deck-v1'
DEFAULT_FILENAME = 'roster_corpus_usage.json'
_ROLE_TOKENS = frozenset(('ally', 'enemy', 'atk', 'def'))


def script_texts(item):
    """Return the spoken sentence(s) from a solo, scene or role-pair item."""
    if isinstance(item, str):
        return [item]
    if isinstance(item, (tuple, list)):
        if (len(item) == 2 and isinstance(item[0], str) and
                item[0] in _ROLE_TOKENS and isinstance(item[1], str)):
            return [item[1]]
        out = []
        for part in item:
            out.extend(script_texts(part))
        return out
    return []


def normalize(text):
    """Case/punctuation/spacing/width-insensitive key for de-duplication."""
    s = unicodedata.normalize('NFKC', str(text or '')).lower()
    return ''.join(ch for ch in s if ch.isalnum())


def _item_keys(item, canonical=None):
    texts = canonical(item) if canonical is not None else script_texts(item)
    seen = []
    for text in texts or ():
        k = normalize(text)
        if k and k not in seen:
            seen.append(k)
    return tuple(seen)


class Deck:
    def __init__(self, path=None, version=DECK_VERSION):
        self.path = os.path.abspath(path) if path else None
        self.version = str(version)
        self.lock = threading.RLock()
        # key -> last use tick.  Dict keeps legacy ``k in deck.used`` and
        # ``len(deck.used)`` callers working while giving us LRU ordering.
        self.used = {}
        self.cycle = 0
        self.tick = 0
        self.events = []
        self.migrated_from = ''
        self._last_size = 0
        self._load()

    def _load(self):
        if not self.path or not os.path.isfile(self.path):
            return
        try:
            with open(self.path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            saved = str(data.get('version') or '')
            legacy = saved == LEGACY_VERSION
            # Accept both versions, then persist as v2 on the next save.
            if saved != self.version and not legacy:
                return
            used = data.get('used')
            if isinstance(used, dict):
                self.used = {str(k): int(v or 0) for k, v in used.items() if k}
                self.tick = int(data.get('tick') or max(self.used.values() or [0]))
            elif isinstance(used, list):
                # v1 only stored membership.  Keep every record and give all
                # legacy lines equal oldest priority; new lines are unseen.
                self.used = {str(k): 0 for k in used if k}
                self.tick = 0
            else:
                self.used = {}
            self.cycle = int(data.get('cycle') or 0)
            self.migrated_from = LEGACY_VERSION if legacy else ''
            self._last_size = len(self.used)
        except Exception:
            self.used = {}
            self.cycle = 0
            self.tick = 0

    def _save_locked(self):
        if not self.path:
            return
        data = {
            'version': self.version,
            'cycle': int(self.cycle),
            'tick': int(self.tick),
            'used': {k: int(self.used.get(k, 0)) for k in sorted(self.used)},
            'count': len(self.used),
            'updated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
        }
        tmp = self.path + '.tmp'
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
            os.replace(tmp, self.path)
            self.migrated_from = ''
        except Exception:
            # A locked/AV-scanned state file must never break chatting; the
            # in-memory deck still prevents repeats for this process.
            try:
                if os.path.isfile(tmp):
                    os.remove(tmp)
            except Exception:
                pass

    @staticmethod
    def _scoped(keys, scope):
        if not scope:
            return tuple(keys)
        prefix = str(scope) + '::'
        return tuple(prefix + k for k in keys)

    def choose(self, rng, pool, recent=(), canonical=None, allow_recycle=True,
               scope=None):
        """Pick an unseen item; exhausted pools rotate least-recently-used.

        ``allow_recycle=False`` makes exhaustion a soft failure (None).
        ``scope`` namespaces usage for date-bound calendar pools so the same
        Christmas catalogue is fresh next year but still nonrepeating within
        that season.  Ordinary lines need no scope.
        """
        items = list(pool or [])
        if not items:
            return None
        records = []
        for item in items:
            keys = _item_keys(item, canonical)
            if keys:
                records.append((item, keys))
        if not records:
            return None
        recent_norm = set()
        for text in recent or ():
            k = normalize(text)
            if k:
                recent_norm.add(k)

        def is_recent(item):
            return any(normalize(t) in recent_norm for t in script_texts(item))

        with self.lock:
            records = [(it, self._scoped(ks, scope)) for it, ks in records]
            pool_keys = set(k for _, keys in records for k in keys)
            unseen = [(it, ks) for it, ks in records
                      if not any(k in self.used for k in ks)]
            if not unseen:
                if not allow_recycle:
                    return None
                # Do not clear the pool's stamps: selecting the smallest
                # stamps (then stamping the chosen item as newest) is a pure
                # least-recently-used second/third/... lap.
                self.cycle += 1
                self.events.append(('pool_recycle', len(pool_keys), self.cycle))
                if len(self.events) > 48:
                    del self.events[:-48]

            def bucket_prefers_unseen(bucket):
                fresh = [(it, ks) for it, ks in bucket if not is_recent(it)]
                return fresh or bucket

            if unseen:
                # Random within the unseen set gives shuffled-deck behaviour.
                chosen_pool = bucket_prefers_unseen(unseen)
            else:
                # All candidates are already used.  Only items with the oldest
                # stamps are eligible this round, so a recent favourite can
                # never come back just because its pool happened to recycle.
                oldest = min(max(self.used.get(k, 0) for k in ks)
                             for _, ks in records)
                bucket = [(it, ks) for it, ks in records
                          if max(self.used.get(k, 0) for k in ks) == oldest]
                chosen_pool = bucket_prefers_unseen(bucket)
            item, keys = rng.choice(chosen_pool)
            self.tick = max(self.tick + 1, 1)
            for k in keys:
                self.used[k] = self.tick
            self._last_size = len(self.used)
            self._save_locked()
            return item

    def start_new_lap(self, reason='global_recycle'):
        """Explicit compatibility/test reset of every use stamp.

        Production ordinary chatter no longer calls this: its picker walks
        per-theme LRU rotations instead of wiping global memory.  Kept for
        tests and as a deliberate manual recovery operation.
        """
        with self.lock:
            previous = len(self.used)
            self.used.clear()
            self.cycle += 1
            self.events.append(('global_recycle', previous, self.cycle, str(reason)))
            if len(self.events) > 48:
                del self.events[:-48]
            self._last_size = 0
            self._save_locked()
            return previous

    def pop_events(self):
        with self.lock:
            out = list(self.events)
            self.events = []
            return out

    def snapshot(self):
        with self.lock:
            return {
                'used': len(self.used),
                'cycle': int(self.cycle),
                'tick': int(self.tick),
                'path': self.path or '',
                'persistent': bool(self.path),
                'version': self.version,
                'migrated_from': self.migrated_from,
            }


_DECK_LOCK = threading.RLock()
_DECK = Deck(None)


def _env_override():
    try:
        return os.environ.get('BF1_ROSTER_USAGE_PATH') or ''
    except Exception:
        return ''


def configure(path=None, version=None, reset=False):
    """Set the shared deck.  Called by roster_chat.on_start in production."""
    global _DECK
    env = _env_override()
    if env:
        path = env
    if path and not os.path.isabs(str(path)):
        path = os.path.join(ROOT, str(path))
    version = version or DECK_VERSION
    with _DECK_LOCK:
        target = os.path.abspath(path) if path else None
        if reset or _DECK.path != target or _DECK.version != str(version):
            _DECK = Deck(target, str(version))
        return _DECK


def deck():
    return _DECK


def get_deck():
    return _DECK


def choose_script(rng, pool, recent=(), canonical=None, allow_recycle=False,
                  scope=None):
    """Shared entry point for roster_content / roster_live / roster_chat."""
    return _DECK.choose(rng, pool, recent=recent, canonical=canonical,
                        allow_recycle=allow_recycle, scope=scope)
