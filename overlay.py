# -*- coding: utf-8 -*-
"""BF1 离线聊天覆盖层 —— 核心（插件化）

结构：
  overlay.py            本文件：窗口、渲染、插件加载、日志尾随
  plugins/*.py          插件：每个文件一个 PLUGIN 字典，实现 on_start/on_tick/on_stop
  config.json           配置
  bf1bot_names.txt      名字表（游戏目录里的部署文件优先）

插件可用的 ctx API：
  ctx.say(name, text, channel)  发一条假聊天（channel: team/squad/all）
  ctx.names                     名字列表
  ctx.rnd                       随机数
  ctx.cfg                       配置字典
  ctx.log_lines()               本次新增的 runtime 日志行（列表）
  ctx.subscribe('kill', cb)     订阅事件（core 会自动发 kill 事件）
"""
import json, os, sys, time, random, traceback, unicodedata
import tkinter as tk
from tkinter import font as tkfont
import ctypes, ctypes.wintypes as wt
try:
    from PIL import Image, ImageDraw, ImageFont, ImageTk
    _PIL_OK = True
except Exception:
    _PIL_OK = False

ROOT = os.path.dirname(os.path.abspath(__file__))
# The bundled Python runs in isolated mode (_pth), so it does not add this
# script's directory to sys.path automatically.  Plugins and winproc live here.
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
# 默认留空，由 detect_game_dir() 自动查找；也可通过环境变量或 config.json 指定。
GAME_DIR = os.environ.get('BF1_GAME_DIR', '')
REPORTS = os.path.join(GAME_DIR, 'reports')


def _pinyin_eligible(text):
    """Only short pure-Chinese lines may use pinyin.

    Spaces, punctuation and emoji are ignored for the length test; Latin
    words, digits and @mentions disqualify the line.  Returns True for 1..5
    Han characters after that cleanup.
    """
    raw = str(text or '').strip()
    if not raw or '@' in raw:
        return False
    core = []
    for ch in raw:
        cat = unicodedata.category(ch)
        if ch.isspace() or cat[0] in ('P', 'S', 'Z', 'C', 'M'):
            continue
        if ch.isdigit():
            return False
        cp = ord(ch)
        is_han = (0x3400 <= cp <= 0x4DBF or 0x4E00 <= cp <= 0x9FFF or
                  0xF900 <= cp <= 0xFAFF or 0x20000 <= cp <= 0x3134F)
        if not is_han:
            return False
        core.append(ch)
    return 1 <= len(core) <= 5

def detect_game_dir():
    # 1) 配置里指定
    try:
        import json as _json
        cfgp = os.path.join(ROOT, 'config.json')
        if os.path.exists(cfgp):
            g = (_json.load(open(cfgp, encoding='utf-8')) or {}).get('game_dir')
            if g and os.path.isdir(g):
                return g
    except Exception:
        pass
    # 2) 从运行中的 BF1OFFLINE.exe 反查目录
    try:
        import winproc
        for pid in (winproc.game_pids() if hasattr(winproc, 'game_pids') else winproc.find_pids('BF1OFFLINE.exe')):
            exe = winproc.exe_path(pid)
            if exe:
                d = os.path.dirname(exe)
                if os.path.isdir(d):
                    return d
    except Exception:
        pass
    # 3) 常见路径 + Steam 库 + 所有盘符
    cands = [r'D:\Steam\steamapps\common\Battlefield 1', r'D:\steam\steamapps\common\Battlefield 1',
             r'D:\战地1离线', r'C:\Program Files\Battlefield 1']
    try:
        import winreg
        for hive, key, val in ((winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam', 'SteamPath'),
                               (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam', 'InstallPath')):
            try:
                with winreg.OpenKey(hive, key) as k:
                    root, _ = winreg.QueryValueEx(k, val)
                root = str(root).replace('/', '\\')
                cands.append(os.path.join(root, 'steamapps', 'common', 'Battlefield 1'))
                vf = os.path.join(root, 'steamapps', 'libraryfolders.vdf')
                if os.path.exists(vf):
                    import re as _re
                    txt = open(vf, encoding='utf-8', errors='replace').read()
                    for m in _re.finditer(r'"path"\s+"([^"]+)"', txt):
                        cands.append(os.path.join(m.group(1).replace('\\\\', '\\'), 'steamapps', 'common', 'Battlefield 1'))
            except Exception:
                pass
    except Exception:
        pass
    for drv in 'CDEFGHIJKLMNOPQRSTUVWXYZ':
        base = drv + ':\\'
        if os.path.isdir(base):
            cands.append(os.path.join(base, 'steam', 'steamapps', 'common', 'Battlefield 1'))
            cands.append(os.path.join(base, 'SteamLibrary', 'steamapps', 'common', 'Battlefield 1'))
    for g in cands:
        try:
            if g and os.path.isdir(g) and any(os.path.isfile(os.path.join(g, fn)) for fn in
                    ('bf1_no_drm.exe', 'BF1.exe', 'bf1.exe', 'BF1OFFLINE.exe', 'bf1stats.bin')):
                return g
        except Exception:
            pass
    return GAME_DIR
PID_FILE = os.path.join(ROOT, 'overlay.pid')

# ---------------- win32 ----------------
u32 = ctypes.WinDLL('user32', use_last_error=True)
u32.FindWindowW.restype = wt.HWND
u32.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
class RECT(ctypes.Structure):
    _fields_ = [('L', ctypes.c_long), ('T', ctypes.c_long), ('R', ctypes.c_long), ('B', ctypes.c_long)]
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]
u32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
u32.GetWindowLongW.restype = ctypes.c_long
u32.SetWindowLongW.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_long]
u32.SetWindowLongW.restype = ctypes.c_long
u32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]
u32.SetWindowPos.restype = wt.BOOL
u32.SetForegroundWindow.argtypes = [wt.HWND]

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x80000
WS_EX_TRANSPARENT = 0x20
WS_EX_NOACTIVATE = 0x8000000
WS_EX_TOOLWINDOW = 0x80
HWND_TOPMOST = wt.HWND(-1)
SWP_NOMOVE = 0x2; SWP_NOSIZE = 0x1; SWP_NOACTIVATE = 0x10

# ---------------- 配置 ----------------
DEFAULT_CFG = {
    "roster_mode": False,
    "roster_phase_enabled": True,
    "roster_phase_duration": 60.0,
    "roster_phase_min_jump": 25,
    "roster_phase_confirm": 2,
    "roster_phase_low_cap": 165,
    "roster_phase_near_ratio": 0.12,
    "roster_phase_momentum_window": 45.0,
    "roster_phase_momentum_gain": 0.0,
    "roster_phase_vehicle_enabled": True,
    "roster_phase_vehicle_fresh": 4.0,
    "roster_perf_log": "",
    "roster_pro_chance": 0.30,
    "roster_pro_guarantee": 12,
    "roster_corpus_usage_path": "roster_corpus_usage.json",
    "font_family": "Microsoft YaHei UI",
    "font_size": 16,
    "linger_sec": 16,
    "fade_in_ms": 350,
    "fade_out_ms": 600,
    "max_lines": 7,
    "width": 860,
    "top_margin": 90,
    "bottom_margin": 90,
    "position_mode": "top-left",
    "left_margin": 24,
    "tick_ms": 500,
    "transparent_color": "#010203",
    "stroke_width": 3,
    "line_bg": "#0b0b0e",
    "colors": {
        "team": "#4FC3F7",
        "squad": "#AED581",
        "all":  "#FFB74D",
        "name": "#FFFFFF",
        "text": "#F5F5F5"
    }
}

def load_cfg():
    cfg = dict(DEFAULT_CFG)
    p = os.path.join(ROOT, 'config.json')
    if os.path.exists(p):
        try:
            user = json.load(open(p, encoding='utf-8'))
            for k, v in user.items():
                if k == 'colors' and isinstance(v, dict):
                    cfg['colors'].update(v)
                else:
                    cfg[k] = v
        except Exception:
            traceback.print_exc()
    return cfg

# ---------------- 日志尾随 ----------------
class LogTail:
    def __init__(self, reports):
        self.reports = reports
        self.path = None
        self.f = None
        self.buf = ''

    def _newest(self):
        try:
            files = [os.path.join(self.reports, n) for n in os.listdir(self.reports) if n.startswith('runtime_') and n.endswith('.log')]
        except OSError:
            return None
        if not files:
            return None
        return max(files, key=os.path.getmtime)

    def _open(self, path):
        if self.f:
            try: self.f.close()
            except Exception: pass
        self.path = path
        self.f = open(path, 'r', encoding='utf-8', errors='replace')
        self.f.seek(0, os.SEEK_END)
        self.buf = ''

    def read(self):
        p = self._newest()
        if p is None:
            return []
        if p != self.path:
            self._open(p)
        try:
            data = self.f.read()
        except Exception:
            return []
        if not data:
            return []
        self.buf += data
        parts = self.buf.split('\n')
        self.buf = parts[-1]
        return parts[:-1]

# ---------------- 插件 ----------------
class Plugin:
    def __init__(self, name, mod, path):
        self.name = name
        self.mod = mod
        self.path = path
        self.enabled = True

    def call(self, fn, ctx):
        f = getattr(self.mod, fn, None)
        if not f:
            return
        try:
            f(ctx)
        except Exception:
            print(f'[plugin:{self.name}] {fn} error:', file=sys.stderr)
            traceback.print_exc()

import random as _rnd2, re as _re2

def _flagify(text, cfg):
    """把台词里的点位字母换成真实存在的点，并尽量匹配语义"""
    try:
        import re as _re, random as _rnd
        flags = cfg.get('_flags') or []
        n = len(flags)
        if n < 2:
            return text
        letters = 'ABCDEF'[:n]
        theirs = [letters[i] for i, v in enumerate(flags) if v == 2]
        ours = [letters[i] for i, v in enumerate(flags) if v == 1]
        neutral = [letters[i] for i, v in enumerate(flags) if v == 0]
        if any(k in text for k in ('被偷', '被搶', '被抢', '拿下', '丟了', '丢了', '失守')):
            want = theirs or neutral or list(letters)
        elif any(k in text for k in ('守', '回防')):
            want = ours or list(letters)
        elif any(k in text for k in ('去搶', '去抢', '沒人', '没人', '偷')):
            want = neutral or theirs or list(letters)
        else:
            want = list(letters)
        # 偷点/抢点：优先指向最近发生过归属变化的点
        recent = cfg.get('_flag_recent') or {}
        now2 = time.time()
        cand = [i for i, tt in recent.items() if isinstance(i, int) and i < n and now2 - float(tt) < 20]
        if cand and any(k in text for k in ('偷', '搶', '抢', '丟', '丢', '失守', '被佔', '被占')):
            L = letters[max(cand, key=lambda i: recent[i])]
            want = [L]
        used = {}
        def repl(m):
            ch = m.group(1)
            if ch in used:
                return used[ch] + m.group(2)
            pick = _rnd.choice(want)
            used[ch] = pick
            return pick + m.group(2)
        text = _re.sub(r'(?<![A-Za-z0-9])([A-F])([點点])', repl, text)
        text = _re.sub(r'(在打|去|守|拿)([A-F])(?![-A-Za-z])', lambda m: m.group(1) + _rnd.choice(want), text)
        return text
    except Exception:
        return text



NO_BUILDING_MAPS = {'西奈沙漠', '蘇伊士', '阿爾貢森林', '加利西亞', '聖康坦疤痕', '帕斯尚爾', '索姆河',
                    '凡爾登高地', '蒙特格拉帕', '卡波雷托', '阿爾比恩', '赫爾戈蘭灣'}
BUILD_WORDS = ('房子', '屋裡', '屋里', '屋頂', '屋顶', '樓上', '楼上', '樓下', '楼下', '樓梯', '楼梯',
               '二樓', '二楼', '房間', '房间', '室內', '室内', '客廳', '客厅', '廚房', '厨房',
               '陽台', '阳台', '門口', '门口', '窗戶', '窗户', '窗口', '街上', '大街', '巷子',
               '巷戰', '巷战', '屋', '房', '樓', '窗', '門', '街', '巷')
ATK_BAD = ('守點', '守点', '守住', '守這', '守这', '守家', '守著', '守着', '守樓', '守楼', '回防',
           '沒人守', '没人守', '被偷', '偷點', '偷点', '點丟', '点丢', '失守', '別丟', '别丢',
           '防住', '退守', '固守', '守一下', '偷')
DEF_BAD = ('衝上去', '冲上去', '壓上', '压上', '推進', '推进', '拿下', '進攻', '进攻', '衝鋒', '冲锋',
           '前壓', '前压', '打上去', '壓過去', '压过去', '去搶', '去抢', '偷點', '偷点')


MAP_ALIAS_GROUPS = [
    ('阿爾貢森林', '阿爾貢', '阿貢森林', '阿貢'), ('亞眠',), ('西奈沙漠',), ('蘇瓦松',),
    ('凡爾登高地', '凡爾登'), ('蒙特格拉帕', '格拉巴山'), ('察里津',), ('帕斯尚爾',),
    ('卡波雷托',), ('加利西亞',), ('索姆河',), ('阿爾比恩',), ('赫爾戈蘭灣',), ('法奧堡壘',),
    ('阿奇巴巴',), ('舞廳',), ('聖康坦疤痕',), ('尼維爾之夜',), ('沃爾加河畔',), ('布魯姆',), ('河口',),
]


def _mentions_other_map(text, mp):
    for g in MAP_ALIAS_GROUPS:
        if any(a in text for a in g) and not any(a in (mp or '') for a in g):
            return True
    return False


def _normal_ctx_ok(cfg, text):
    """普通模式下的安全过滤：进攻方不说守点/偷点，防守方不说冲锋命令；
    没有房屋的地图不出现屋里/楼上/窗口/巷子等台词。"""
    try:
        if not text:
            return False
        side = cfg.get('force_side') or cfg.get('_side')
        mp = cfg.get('force_map') or cfg.get('_map') or ''
        if side == 'atk' and any(w in text for w in ATK_BAD):
            return False
        if side == 'def' and any(w in text for w in DEF_BAD):
            return False
        if mp in NO_BUILDING_MAPS and any(w in text for w in BUILD_WORDS):
            return False
        if _mentions_other_map(text, mp):
            return False
        return True
    except Exception:
        return True

class Ctx:
    def __init__(self, app):
        self.app = app
        self.cfg = app.cfg
        self.rnd = random.Random()
        self.game_dir = GAME_DIR
        self.reports = REPORTS
        self._subs = {}
        self._recent = []

    @property
    def names(self):
        return self.app.names

    def pick(self, pool):
        try:
            rnd = self.rnd
            for _ in range(8):
                tx = rnd.choice(pool)
                if tx not in self._recent:
                    return tx
            return rnd.choice(pool)
        except Exception:
            return self.rnd.choice(pool)

    def _play_file(self, fname, cd=60):
        try:
            if not self.cfg.get('sound_enabled', True):
                return
            now = time.time()
            key = getattr(self, '_sfx_ts', None)
            if key is None:
                key = self._sfx_ts = {}
            if now - key.get(fname, 0) < cd:
                return
            key[fname] = now
            path = os.path.join(ROOT, 'sounds', fname)
            if not os.path.exists(path):
                return
            import winsound
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except Exception:
            pass

    def _play_sound(self, fname):
        # 兼容旧调用：传文件名就放这个文件（90 秒冷却）
        self._play_file(fname, 90)

    def _sfx_for_text(self, text):
        try:
            fac = self.cfg.get('_faction') or ''
            charge_map = {'德軍': 'charge_de.wav', '英軍': 'charge_en.wav', '法軍': 'charge_fr.wav',
                          '義軍': 'charge_it.wav', '俄軍': 'charge_ru.wav', '紅軍': 'charge_soviet.wav'}
            if any(k in text for k in ('衝鋒', '冲锋', '上刺刀', '突擊', '突击', '衝點', '衝上去', '全軍突擊')):
                import glob as _g
                refs = [os.path.basename(x) for x in _g.glob(os.path.join(ROOT, 'sounds', 'mix_*.wav'))] or [os.path.basename(x) for x in _g.glob(os.path.join(ROOT, 'sounds', 'ref_*.wav'))]
                pre = {'德軍': 'de', '英軍': 'en', '法軍': 'fr', '義軍': 'it', '俄軍': 'ru', '紅軍': 'su'}.get(fac)
                pick = [x for x in refs if pre and ('mix_ref_%s' % pre) in x] or refs
                f = self.rnd.choice(pick) if pick else (charge_map.get(fac) or 'whistle_long.wav')
                self._play_file(f, 90)
            if any(k in text for k in ('砲擊', '炮击', '彈幕', '轰击', '轟炸', '效力射', '火力壓制', '火力压制')):
                self._play_file(self.rnd.choice(['boom.wav', 'shell.wav']), 120)
            if any(k in text for k in ('空襲', '空袭', '飛機', '飞机', '轟炸機', '俯衝', '偵察機')):
                self._play_file('plane.wav', 150)
            if any(k in text for k in ('坦克', '裝甲', '装甲', '載具')):
                self._play_file('engine.wav', 180)
            if any(k in text for k in ('勝利', '胜利', '凱旋')):
                self._play_file('horn.wav', 120)
        except Exception:
            pass

    def command(self, text, name=None):
        if not (self.cfg.get('war_mode') or self.cfg.get('chat_mode') == 'war'):
            if not _normal_ctx_ok(self.cfg, text):
                return
        self._sfx_for_text(text)
        try:
            if text in list(self._recent)[-60:]:
                return
            self._recent.append(text)
        except Exception:
            pass
        self.app.add_line(name or self.cfg.get('_hq_name', '戰區指揮部'), _flagify(text, self.cfg), 'cmd')

    def say(self, name, text, channel='team'):
        if not (self.cfg.get('war_mode') or self.cfg.get('chat_mode') == 'war'):
            if not _normal_ctx_ok(self.cfg, text):
                return
        self._sfx_for_text(text)
        try:
            lab = self.cfg.get('_name_labels') or {}
            if isinstance(lab, dict) and name in lab and channel != 'cmd':
                name = lab[name]
        except Exception:
            pass
        try:
            recent = list(self._recent)
            if text in recent[-20:] and self.rnd.random() < 0.8:
                return
            self._recent.append(text)
        except Exception:
            pass
        self.app.add_line(name, text, channel)

    def log_lines(self):
        return self.app._lines

    @property
    def in_squad(self):
        return self.app.in_squad

    @property
    def human_team(self):
        return self.app.human_team

    @property
    def human_squad(self):
        return self.app.human_squad

    PERSONALITIES = ['arrogant','sarcastic','kind','chuuni','coward','newbie','meme','english','silent','boaster','gloomy','aggressive','strategist','philosopher','joker','gambler','streamer','boomer','contrarian','troll','lonewolf','jinx']

    LANG_HINTS = [('herr', 'de'), ('doktor', 'de'), ('kaiser', 'de'), ('kartoffel', 'de'), ('fritz', 'de'), ('hans', 'de'), ('otto', 'de'),
                  ('baguette', 'fr'), ('pierre', 'fr'), ('jean', 'fr'), ('bonjour', 'fr'),
                  ('jose', 'es'), ('amigo', 'es'), ('hola', 'es'), ('don', 'es'),
                  ('silva', 'pt'), ('santos', 'pt'), ('joao', 'pt'), ('costa', 'pt'),
                  ('giuseppe', 'it'), ('marco', 'it'), ('luca', 'it'), ('matteo', 'it'),
                  ('mehmet', 'tr'), ('yusuf', 'tr'), ('emre', 'tr'), ('can', 'tr'),
                  ('kowalski', 'pl'), ('nowak', 'pl'), ('piotr', 'pl'), ('wojtek', 'pl')]

    LANG_WEIGHTS = [('zh', 45), ('en', 20), ('ru', 10), ('ja', 8), ('de', 6),
                    ('fr', 4), ('es', 3), ('pt', 2), ('it', 1), ('tr', 1), ('pl', 1)]

    def lang(self, idx):
        try:
            name = self.name_of(idx)
        except Exception:
            name = ''
        if any('\u0400' <= c <= '\u04FF' for c in name):
            return 'ru'
        if any('\u3040' <= c <= '\u30FF' for c in name):
            return 'ja'
        if any('\uAC00' <= c <= '\uD7AF' for c in name):
            return 'ko'
        if any('\u4e00' <= c <= '\u9fff' for c in name):
            return 'zh'
        low = name.lower()
        for k, v in self.LANG_HINTS:
            if k in low:
                return v
        # 拉丁名：名字哈希 → 加权语言（同一名字固定，不必每局一致）
        weights = self.app.cfg.get('lang_weights') if isinstance(self.app.cfg.get('lang_weights'), dict) else None
        table = [(k, int(v)) for k, v in weights.items()] if weights else self.LANG_WEIGHTS
        total = sum(w for _, w in table)
        h = (sum(ord(c) for c in name) * 131 + len(name) * 17) & 0x7fffffff
        pick = h % total
        acc = 0
        for code, w in table:
            acc += w
            if pick < acc:
                return code
        return 'en'

    STYLES = ['normal', 'pinyin', 'abbr', 'caps', 'nospace', 'ja', 'ru', 'spaced', 'ellipsis', 'kaomoji', 'leet']

    def style(self, idx):
        try:
            name = self.name_of(idx)
        except Exception:
            name = str(idx)
        h = (sum(ord(c) for c in name) * 131 + int(idx) * 7) & 0x7fffffff
        lang = self.lang(idx)
        if lang == 'zh':
            pr = float(self.cfg.get('pinyin_rate', 0.3))
            if (h % 100) < int(pr * 100): return 'pinyin'
            return ['normal', 'normal', 'spaced', 'ellipsis', 'kaomoji', 'leet'][h % 6]
        if lang == 'en':
            return ['normal', 'caps', 'nospace', 'leet', 'ellipsis', 'kaomoji'][h % 6]
        return ['normal', 'ellipsis'][h % 2]

    def style_line(self, idx, text=''):
        """每句重新抽一次表达风格；只有 1~5 个汉字的短句才有 10% 概率走拼音。"""
        lang = self.lang(idx)
        # 概率针对「所有合格的短中文台词」，不只按中文名玩家计算。长句、
        # 带外文/数字/@玩家名 的句子不参与拼音，避免变成整屏拼音的机械腔。
        pr = float(self.cfg.get('pinyin_rate', 0.1) or 0)
        pr = max(0.0, min(1.0, pr))
        if _pinyin_eligible(text) and self.rnd.random() < pr:
            return 'pinyin'
        if lang == 'zh':
            return self.rnd.choice(['normal', 'normal', 'normal', 'normal', 'spaced',
                                    'ellipsis', 'kaomoji', 'leet', 'abbr'])
        if lang == 'en':
            return self.rnd.choice(['normal', 'normal', 'normal', 'normal', 'caps',
                                    'nospace', 'leet', 'ellipsis', 'kaomoji'])
        if lang in ('de', 'fr', 'es'):
            return self.rnd.choice(['normal', 'normal', 'normal', 'normal', 'caps',
                                    'nospace', 'leet', 'ellipsis', 'kaomoji'])
        if lang == 'ru':
            return self.rnd.choice(['normal', 'normal', 'normal', 'normal', 'ru',
                                    'ellipsis', 'kaomoji'])
        if lang == 'ja':
            return self.rnd.choice(['normal', 'normal', 'normal', 'normal', 'ja',
                                    'ellipsis', 'kaomoji'])
        return self.rnd.choice(['normal', 'normal', 'normal', 'normal', 'ellipsis', 'kaomoji'])

    def transform(self, idx, text):
        st = self.style(idx)
        if st == 'pinyin' and not _pinyin_eligible(text):
            st = 'normal'
        return self._transform_styled(idx, text, st)

    def transform_line(self, idx, text):
        return self._transform_styled(idx, text, self.style_line(idx, text))

    def _transform_styled(self, idx, text, st):
        lang = self.lang(idx)
        if lang != 'zh' and st in ('abbr', 'spaced', 'repeat'):
            st = 'normal'
        if lang not in ('en', 'de', 'fr', 'es') and st in ('caps', 'nospace', 'leet'):
            st = 'normal'
        try:
            if st == 'pinyin':
                from pypinyin import lazy_pinyin
                return ' '.join(lazy_pinyin(text)).lower()
            if st == 'abbr':
                from pypinyin import lazy_pinyin, Style
                parts = [lazy_pinyin(w) for w in text.split()]
                out = []
                for w in text:
                    if '\u4e00' <= w <= '\u9fff':
                        out.append(lazy_pinyin(w, style=Style.FIRST_LETTER)[0])
                    elif w.strip():
                        out.append(w[0].lower())
                return ''.join(out)
            if st == 'caps':
                return text.upper()
            if st == 'nospace':
                return text.replace(' ', '')
            if st == 'ja':
                return text + self.rnd.choice(['草', 'ｗ', 'おつ', '乙'])
            if st == 'ru':
                return text + ' ' + self.rnd.choice(['сука', 'молодец', 'да'])
            if st == 'spaced':
                return ' '.join(list(text))
            if st == 'ellipsis':
                return text + '...'
            if st == 'repeat':
                return (text[:1] * 2 + text[1:]) if text else text
            if st == 'kaomoji':
                return text + self.rnd.choice(['(╯‵□′)╯', '(￣▽￣)', '(・ω・)', '(╬▔皿▔)'])
            if st == 'leet':
                return text.translate(str.maketrans({'a': '4', 'e': '3', 'i': '1', 'o': '0', 'A': '4', 'E': '3', 'I': '1', 'O': '0'}))
        except Exception:
            pass
        return text

    def personality(self, idx):
        try:
            name = self.name_of(idx)
        except Exception:
            name = str(idx)
        h = (sum(ord(c) for c in name) * 31 + int(idx)) & 0x7fffffff
        return self.PERSONALITIES[h % len(self.PERSONALITIES)]

    def team_of(self, idx):
        return self.app.teams.get(int(idx), 0)

    def name_of(self, idx):
        return self.app.name_map.get(int(idx)) or (self.names[int(idx) % len(self.names)] if self.names else 'Unknown')

    def squad_names(self):
        key = (self.app.human_team, self.app.human_squad)
        members = self.app.squad_members.get(key, set())
        names = [self.name_of(i) for i in members if i != 0]
        return names or self.names

    def subscribe(self, event, cb):
        self._subs.setdefault(event, []).append(cb)

    def emit(self, event, payload=None):
        for cb in self._subs.get(event, []):
            try: cb(payload)
            except Exception: traceback.print_exc()

# ---------------- 主程序 ----------------
class OverlayApp:
    def __init__(self):
        self.cfg = load_cfg()
        c = self.cfg
        self.roster_mode = bool(c.get('roster_mode'))
        # Must happen before Tk is created: otherwise this 150%-scaled display
        # gives an unaware process 1707x1067 logical coordinates for a
        # 2560x1600 game window, and the overlay text is double-scaled.
        try:
            import game_capture
            self._dpi_ok = game_capture.enable_dpi_awareness()
        except Exception:
            self._dpi_ok = False
        self.root = tk.Tk()
        self.root.title('bf1-chat-overlay')
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        self.root.attributes('-transparentcolor', c['transparent_color'])
        self.root.configure(bg=c['transparent_color'])
        self.root.geometry(f"{c['width']}x480+0+0")
        self.root.resizable(False, False)

        # roster_mode 下名字只来自游戏实时内存名册（roster_chat 插件），
        # 这里不再加载与游戏实际不符的静态 bot_names.txt 猜测名单。
        self.names = [] if self.roster_mode else self.load_names()
        self.name_map = {i: self.names[i % len(self.names)] for i in range(64)} if self.names else {}
        self.tail = LogTail(REPORTS)
        self.lines = []
        self.plugins = []
        self.in_squad = False
        self._lines = []
        self.name_map = {}
        self.teams = {}
        self.squad_members = {}
        self.human_squad = 0
        self.human_team = 0
        self._names_last = 0.0
        self.ctx = Ctx(self)

        self.panel = tk.Frame(self.root, bg=c['transparent_color'])
        self.panel.place(relx=0, rely=0.0, anchor='nw', x=0, y=0)

        # 聊天输入框（默认隐藏，由控制台/热键触发显示）
        self.input_frame = tk.Frame(self.root, bg=c['transparent_color'])
        self.input_var = tk.StringVar()
        self.entry = tk.Entry(self.input_frame, textvariable=self.input_var, width=52,
                              bg='#14141a', fg='#ffffff', insertbackground='#ffffff',
                              relief='flat', font=(c['font_family'], 14))
        self.entry.pack(side='left', ipady=4)
        self.entry.bind('<Return>', self.submit_input)
        self.entry.bind('<Escape>', lambda e: self.hide_input())
        self.input_hint = tk.Label(self.input_frame, text=' Enter 发送  Esc 取消 ', bg='#14141a', fg='#c8a45c',
                                   font=(c['font_family'], 10))
        self.input_hint.pack(side='left')
        self.input_frame.place(relx=0, rely=1.0, anchor='sw', x=0, y=-6)
        self.input_frame.place_forget()

        self.win_setup_done = False
        self.root.after(250, self.after_map)
        if not self.roster_mode and (not self.name_map or len(self.name_map) < 8):
            self.name_map = {i: self.names[i % len(self.names)] for i in range(64)} if self.names else {}
        self.load_plugins()
        for p in self.plugins:
            p.call('on_start', self.ctx)
        self.root.after(c['tick_ms'], self.tick)

        self._render_err_t = 0.0
        self._pid_t = 0.0
        self._game_was_on = False
        self._write_pid()
        try:
            import game_capture
            self._log('dpi awareness: ok=%s state=%s screen=%sx%s' % (
                self._dpi_ok, game_capture.dpi_awareness_state(),
                u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)))
        except Exception:
            pass

    def load_names(self):
        # v0.4 框架把 bot 名固定成 BF1Bot_NN；内存改名会导致游戏崩溃，已停用
        try:
            import winproc as _wp
            if _wp.find_pids('bf1_no_drm.exe'):
                # v0.4：游戏内名字已被名字钩子改成 bot_names.txt 里的名字，
                # 覆盖层这里必须读同一份名单（按相同顺序、同样的 23 字节 UTF-8 截断）。
                def _fit23(s):
                    b = s.encode('utf-8')[:23]
                    while b and (b[-1] & 0xC0) == 0x80:
                        b = b[:-1]
                    return b.decode('utf-8', 'ignore')
                for p0 in (os.path.join(ROOT, 'bot_names.txt'), os.path.join(GAME_DIR, 'bot_names.txt'),
                           os.path.join(GAME_DIR, 'bf1bot_names.txt')):
                    if not os.path.exists(p0):
                        continue
                    try:
                        raw = [l.strip() for l in open(p0, encoding='utf-8', errors='replace')
                               if l.strip() and not l.strip().startswith('#')]
                        if raw:
                            names = [_fit23(x) for x in raw]
                            try:
                                with open(os.path.join(ROOT, 'overlay.log'), 'a', encoding='utf-8') as f:
                                    f.write(time.strftime('[%H:%M:%S] ') + 'names v0.4 loaded from %s: %d, sample=%r\n' % (p0, len(names), names[:4]))
                            except Exception:
                                pass
                            return names
                    except Exception:
                        pass
                names = ['BF1Bot_%02d' % i for i in range(1, 121)]
                return names
        except Exception:
            pass
        cands = []
        try:
            import winproc as _wp
            if _wp.find_pids('BF1BotLauncher.exe'):
                cands.append(r'D:\战地1离线\更智能\data\bot_names.txt')
        except Exception:
            pass
        nf = self.cfg.get('name_file')
        if nf:
            cands.append(nf)
        cands.append(os.path.join(ROOT, 'bot_names.txt'))
        cands.append(os.path.join(GAME_DIR, 'bf1bot_names.txt'))
        cands.append(r'D:\战地1离线\更智能\data\bot_names.txt')
        cands.append(os.path.join(ROOT, 'bf1bot_names.txt'))
        for p in cands:
            if os.path.exists(p):
                try:
                    names = [l.strip() for l in open(p, encoding='utf-8', errors='replace')
                             if l.strip() and not l.strip().startswith('#')]
                    if names:
                        try:
                            with open(os.path.join(ROOT, 'overlay.log'), 'a', encoding='utf-8') as f:
                                f.write(time.strftime('[%H:%M:%S] ') + 'names loaded from %s: %d, sample=%r' % (p, len(names), names[:4]) + '\n')
                        except Exception:
                            pass
                        return names
                except Exception:
                    traceback.print_exc()
        return ['TeaAndTanks', 'NoScope', 'V震天', '摸魚辦主任']

    def refresh_names(self):
        if self.cfg.get('roster_mode'):
            # 新模式的实时名册由 plugins/roster_chat.py 提供；旧的
            # reports/bots_*.json 是过期格式，不能拿它覆盖真实名册。
            return
        import json as _json
        import re
        now = time.time()
        if now - self._names_last < 4.0:
            return
        self._names_last = now
        try:
            files = [os.path.join(REPORTS, n) for n in os.listdir(REPORTS) if n.startswith('bots_') and n.endswith('.json')]
            if not files:
                return
            newest = max(files, key=os.path.getmtime)
            if time.time() - os.path.getmtime(newest) > 600:
                return
            j = _json.load(open(newest, encoding='utf-8'))
            pid = int(j.get('pid', 0))
            if not pid:
                return
            km = ctypes.WinDLL('kernel32', use_last_error=True)
            km.OpenProcess.restype = wt.HANDLE
            h = km.OpenProcess(0x0410, False, pid)
            if not h:
                return
            km.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
            m = {}
            for pl in j.get('players', []):
                try:
                    idx2 = int(pl.get('index', 0))
                    try:
                        self.teams[idx2] = int(pl.get('team', 0))
                    except Exception:
                        pass
                    ptr = int(pl['pointer'], 16) + 0x40
                    buf = ctypes.create_string_buffer(32)
                    got = ctypes.c_size_t()
                    if km.ReadProcessMemory(h, ctypes.c_void_p(ptr), buf, 32, ctypes.byref(got)):
                        name = buf.raw.split(b'\x00')[0].decode('utf-8', 'ignore').strip()
                        if name and re.match(r'^[0-9A-Za-z_\[\]\-\. ]{1,20}$', name) and any(ch.isalnum() for ch in name):
                            m[idx2] = name
                except Exception:
                    pass
            ctypes.windll.kernel32.CloseHandle(h)
            if len(m) >= 8:
                for i in range(64):
                    self.name_map.setdefault(i, self.names[i % len(self.names)])
                self.name_map.update(m)
        except Exception:
            pass

    def load_plugins(self):
        pdir = os.path.join(ROOT, 'plugins')
        if not os.path.isdir(pdir):
            return
        order = []
        for fn in sorted(os.listdir(pdir)):
            if not fn.endswith('.py') or fn.startswith('_'):
                continue
            if self.cfg.get('roster_mode') and fn not in ('roster_chat.py', 'side_mode.py'):
                continue
            path = os.path.join(pdir, fn)
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location('plug_' + fn[:-3], path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                meta = getattr(mod, 'PLUGIN', {})
                name = meta.get('name', fn[:-3])
                order.append(Plugin(name, mod, path))
            except Exception:
                print('[load plugin failed]', fn, file=sys.stderr)
                traceback.print_exc()
        self.plugins = order

    def after_map(self):
        try:
            hwnd = u32.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            self.hwnd = hwnd
            style = u32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            u32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW)
            u32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
            self.position()
        except Exception:
            traceback.print_exc()

    def _log(self, msg):
        try:
            with open(os.path.join(ROOT, 'overlay.log'), 'a', encoding='utf-8') as f:
                f.write(time.strftime('[%H:%M:%S] ') + msg + '\n')
        except Exception:
            pass

    def _write_pid(self):
        try:
            with open(PID_FILE, 'w', encoding='ascii') as f:
                f.write(str(os.getpid()))
        except Exception:
            pass

    def _remove_own_pid(self):
        try:
            with open(PID_FILE, 'r', encoding='ascii') as f:
                if f.read().strip() == str(os.getpid()):
                    os.remove(PID_FILE)
        except Exception:
            pass

    def _log_render_error(self, e):
        now = time.time()
        if now - getattr(self, '_render_err_t', 0) > 30:
            self._render_err_t = now
            self._log('render error: %r' % (e,))

    def position(self):
        c = self.cfg
        anchor = (c.get('anchor') or 'auto').lower()
        sw = u32.GetSystemMetrics(0)
        sh = u32.GetSystemMetrics(1)
        gh = None
        try:
            import game_capture
            gh = game_capture.find_game_hwnd()
        except Exception:
            pass
        if not gh:
            gh = u32.FindWindowW(None, 'Battlefield™ 1') or u32.FindWindowW(None, 'Battlefield 1')
        use_game = False
        if gh:
            r = RECT()
            if u32.GetWindowRect(gh, ctypes.byref(r)) and r.L > -1000:
                gw, gh2 = r.R - r.L, r.B - r.T
                if anchor == 'game':
                    use_game = True
                elif anchor == 'screen':
                    use_game = False
                else:
                    # auto：游戏窗口接近全屏才跟随，否则固定在屏幕左上
                    use_game = gw >= sw * 0.85 and gh2 >= sh * 0.80
                if use_game:
                    x = r.L + c['left_margin']
                    y = r.T + c.get('top_margin', 24)
                    self.root.geometry(f"{c['width']}x480+{x}+{y}")
                    if getattr(self, '_last_rect', None) != (r.L, r.T, r.R, r.B):
                        self._last_rect = (r.L, r.T, r.R, r.B)
                        self._log(f'game rect={r.L},{r.T},{r.R},{r.B}({gw}x{gh2}) -> overlay at {x},{y}')
                    return True
        self.root.geometry(f"{c['width']}x480+{c['left_margin']}+{c.get('top_margin', 24)}")
        if getattr(self, '_last_rect', None) != 'fallback':
            self._last_rect = 'fallback'
            self._log('overlay anchored to screen top-left (windowed game or missing window)')
        return False

    def _hex_rgb(self, h):
        h = h.lstrip('#')
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

    _fonts = {}

    def _font(self, size, bold=False):
        key = (size, bold)
        if key in self._fonts:
            return self._fonts[key]
        path = r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc'
        try:
            f = ImageFont.truetype(path, size)
        except Exception:
            try:
                f = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', size)
            except Exception:
                f = ImageFont.load_default()
        self._fonts[key] = f
        return f

    def _render_line(self, name, text, channel, alpha=255):
        c = self.cfg
        colors = c['colors']
        size = int(c['font_size'])
        sw = int(c.get('stroke_width', 3))
        f = self._font(size)
        fb = self._font(size, bold=True)
        W = int(c.get('width', 860))
        maxw = W - 24
        tmp = Image.new('RGB', (1, 1))
        d = ImageDraw.Draw(tmp)
        _labels = self.cfg.get('channel_labels') or {}
        if _labels:
            prefix = _labels.get(channel) or '［隊伍］'
        elif self.cfg.get('war_mode'):
            prefix = {'team': '［連隊］', 'squad': '［班組］', 'all': '［全體］', 'cmd': '［指揮部］'}.get(channel, '［連隊］')
        else:
            prefix = {'team': '［隊伍］', 'squad': '［小隊］', 'all': '［全部］', 'cmd': '［指揮部］'}.get(channel, '［隊伍］')
        pcol = colors.get(channel, colors['team'])
        head = prefix + name + ': '
        head_w = int(d.textlength(head, font=fb))
        def rgb(h):
            return self._hex_rgb(h)
        # 第一行要给前缀+名字留位置，后续行用整宽
        lines = []
        avail_first = max(60, maxw - head_w - 12)
        cur = ''
        first = True
        limit = avail_first
        for ch in text:
            if d.textlength(cur + ch, font=f) > limit and cur:
                lines.append(cur)
                cur = ch
                first = False
                limit = maxw - 12
            else:
                cur += ch
        if cur or not lines:
            lines.append(cur)
        lh = int(size * 1.6) + 2
        line_ws = [int(d.textlength(l, font=f)) for l in lines]
        w = min(maxw, max(head_w + (line_ws[0] if line_ws else 0), max(line_ws[1:] or [0])) + 16)
        h = lh * len(lines) + 10
        img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.text((4, 4), prefix, font=fb, fill=tuple(rgb(pcol)) + (alpha,), stroke_width=sw, stroke_fill=(0, 0, 0, alpha))
        x = 4 + int(d.textlength(prefix, font=fb))
        draw.text((x, 4), name + ': ', font=fb, fill=(255, 255, 255, alpha), stroke_width=sw, stroke_fill=(0, 0, 0, alpha))
        for i, l in enumerate(lines):
            if i == 0:
                draw.text((4 + head_w, 4), l, font=f, fill=(245, 245, 245, alpha), stroke_width=sw, stroke_fill=(0, 0, 0, alpha))
            else:
                draw.text((4, 4 + i * lh), l, font=f, fill=(245, 245, 245, alpha), stroke_width=sw, stroke_fill=(0, 0, 0, alpha))
        bg = Image.new('RGB', img.size, rgb(c['transparent_color']))
        bg.paste(img, (0, 0), img)
        return ImageTk.PhotoImage(bg)

    def _animate_line(self, item, a0, a1, steps):
        def is_alive():
            try:
                return bool(item['widget'].winfo_exists())
            except Exception:
                return False

        def step(i):
            # 行可能因为在淡入时超过 max_lines、或在淡出时到期而被销毁。
            # 已排队的 after 回调此时应直接结束，不能再操作旧 label。
            if not is_alive():
                return
            a = int(a0 + (a1 - a0) * i / steps)
            try:
                img = self._render_line(item['name'], item['text'], item['chan'], a)
                item['imgs'].append(img)
                item['widget'].configure(image=img)
            except Exception as e:
                try:
                    self._log_render_error(e)
                except Exception:
                    pass
            if i < steps:
                self.root.after(28, lambda: step(i + 1))
        step(0)

    def _fade(self, labels, targets, start, end, ms, steps=10):
        sr, sg, sb = self._hex_rgb(start)
        er, eg, eb = self._hex_rgb(end)
        def step(i):
            k = i / steps
            col = '#%02x%02x%02x' % (int(sr + (er - sr) * k), int(sg + (eg - sg) * k), int(sb + (eb - sb) * k))
            for lbl in labels:
                try: lbl.configure(fg=col)
                except Exception: pass
            if i < steps:
                self.root.after(max(15, ms // steps), lambda: step(i + 1))
        step(0)

    def _fade_bg(self, widget, start, end, ms, steps=10):
        sr, sg, sb = self._hex_rgb(start)
        er, eg, eb = self._hex_rgb(end)
        def step(i):
            k = i / steps
            col = '#%02x%02x%02x' % (int(sr + (er - sr) * k), int(sg + (eg - sg) * k), int(sb + (eb - sb) * k))
            try: widget.configure(bg=col)
            except Exception: pass
            if i < steps:
                self.root.after(max(15, ms // steps), lambda: step(i + 1))
        step(0)

    def add_line(self, name, text, channel='team'):
        c = self.cfg
        if c.get('roster_mode') and channel not in ('atk', 'def', 'ally', 'enemy'):
            # roster_mode 只允许「真实AI名册 + 已核实的攻守/敌我频道」发言。
            # 任何旧插件的随机名、系统提示或未经验证的角色都不能混进浮窗。
            return
        item = tk.Label(self.panel, bd=0, bg=c['transparent_color'], highlightthickness=0)
        item.pack(side='top', anchor='w', pady=1)
        rec = {'widget': item, 'born': time.time(), 'fading': False, 'name': name,
               'text': text, 'chan': channel, 'imgs': []}
        self.lines.append(rec)
        try:
            with open(os.path.join(ROOT, 'overlay.log'), 'a', encoding='utf-8') as _f:
                _f.write(time.strftime('[%H:%M:%S] ') + 'overlay line [' + channel + ']: ' + name + ': ' + text + '\n')
        except Exception:
            pass
        self._animate_line(rec, 0, 255, 6)
        while len(self.lines) > c['max_lines']:
            old = self.lines.pop(0)
            try: old['widget'].destroy()
            except Exception: pass

    def _tick(self):
        c = self.cfg
        now = time.time()
        # 过期：先淡出再移除
        keep = []
        for item in self.lines:
            age = now - item['born']
            if age > c['linger_sec'] + 1.2:
                try: item['widget'].destroy()
                except Exception: pass
                continue
            if age > c['linger_sec'] and not item['fading']:
                item['fading'] = True
                self._animate_line(item, 255, 0, 6)
            keep.append(item)
        self.lines = keep
        # 一次性读日志，更新小队状态
        self._lines = self.tail.read()
        import re as _re
        for line in self._lines:
            if 'chat_bound' in line:
                m = _re.search(r'chat_bound.*?squad=(\d+)', line)
                if m:
                    self.human_squad = int(m.group(1))
            elif 'squad_join' in line:
                m = _re.search(r'squad_join index=(\d+) team=(\d+).*?actual=(\d+)', line)
                if m:
                    idx = int(m.group(1)); team = int(m.group(2)); sq = int(m.group(3))
                    self.squad_members.setdefault((team, sq), set()).add(idx)
                    if idx == 0:
                        self.human_squad = sq
                        self.human_team = team
        self.in_squad = self.human_squad != 0
        self.refresh_names()
        try:
            flag = os.path.join(ROOT, 'input.flag')
            if os.path.exists(flag):
                os.remove(flag)
                self.show_input()
        except Exception:
            pass
        # 手动开关：squad.flag 存在则强制算在小队
        mode = str(c.get('in_squad', 'auto'))
        if os.path.exists(os.path.join(ROOT, 'squad.flag')) or mode == 'on':
            self.in_squad = True
        elif mode == 'off':
            self.in_squad = False
        for p in self.plugins:
            p.call('on_tick', self.ctx)
        self._pos_tick = getattr(self, '_pos_tick', 0) + 1
        if self._pos_tick % 4 == 0:
            self.position()

    def show_input(self):
        try:
            self.input_frame.place(relx=0, rely=1.0, anchor='sw', x=0, y=-6)
            style = u32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
            u32.SetWindowLongW(self.hwnd, GWL_EXSTYLE, style & ~(WS_EX_TRANSPARENT | WS_EX_NOACTIVATE))
            u32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)
            self.root.attributes('-topmost', True)
            try:
                u32.SetForegroundWindow(self.hwnd)
            except Exception:
                pass
            self.entry.focus_force()
        except Exception:
            pass

    def _on_game_shown(self):
        """Restore visibility/topmost when the game appears, then self-test."""
        try:
            self.root.deiconify()
            self.root.attributes('-topmost', True)
            self.root.lift()
            self.position()
            self.root.update_idletasks()
            self._log('overlay shown: hwnd=%s geometry=%s dpi_ok=%s' % (
                getattr(self, 'hwnd', None), self.root.geometry(), getattr(self, '_dpi_ok', None)))
            if not self.roster_mode:
                self.add_line('系统', '聊天覆盖层已就绪', 'all')
        except Exception as e:
            self._log('overlay show error: %r' % (e,))

    def hide_input(self):
        try:
            return self._hide_input()
        except Exception as e:
            self._log('hide_input error: %r' % (e,))

    def _hide_input(self):
        try:
            self.input_frame.place_forget()
            style = u32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
            u32.SetWindowLongW(self.hwnd, GWL_EXSTYLE, style | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE)
            self.input_var.set('')
        except Exception:
            pass

    def submit_input(self, event=None):
        text = self.input_var.get().strip()
        if text:
            self.add_line('你', text, 'team')
            try:
                self.ctx.emit('player_input', text)
            except Exception:
                pass
        self.hide_input()
        return 'break'

    def tick(self):
        try:
            if time.time() - getattr(self, '_pid_t', 0) > 1.0:
                self._pid_t = time.time()
                try:
                    cur = open(PID_FILE, 'r', encoding='ascii').read().strip()
                except Exception:
                    cur = ''
                if cur != str(os.getpid()):
                    self._write_pid()
            # 游戏没在运行时不显示覆盖层
            if time.time() - getattr(self, '_gp_t', 0) > 2:
                self._gp_t = time.time()
                try:
                    import winproc
                    run = winproc.game_running()
                except Exception:
                    run = True
                self._game_on = run
                try:
                    st = self.root.state()
                    if run and st == 'withdrawn':
                        self.root.deiconify()
                    elif (not run) and st != 'withdrawn':
                        self.root.withdraw()
                except Exception:
                    pass
                try:
                    if run and not getattr(self, '_game_was_on', False):
                        self._on_game_shown()
                    self._game_was_on = run
                except Exception:
                    pass
            if getattr(self, '_game_on', True) is False:
                return
            # 兜底：游戏在前台但窗口被意外隐藏/移出屏幕时自动恢复
            try:
                if time.time() - getattr(self, '_health_t', 0) > 10:
                    self._health_t = time.time()
                    st = self.root.state()
                    if st == 'withdrawn' and getattr(self, '_game_on', False):
                        self.root.deiconify()
                        self._log('recover: overlay was withdrawn, shown again')
                    pos = self.root.geometry()
                    if pos.startswith('-') or '+0+0' in pos:
                        self.position()
            except Exception:
                pass
            self._tick()
        except Exception:
            try:
                with open(os.path.join(ROOT, 'overlay.log'), 'a', encoding='utf-8') as f:
                    f.write(time.strftime('[%H:%M:%S] ') + 'tick error\n')
            except Exception:
                pass
        finally:
            try:
                self.root.after(int(self.cfg['tick_ms']), self.tick)
            except Exception:
                pass

    def run(self):
        self.root.mainloop()

if __name__ == '__main__':
    # 单实例互斥：已有覆盖层在跑就直接退出，避免多开叠字
    import ctypes as _ct
    _k32 = _ct.WinDLL('kernel32', use_last_error=True)
    _k32.CreateMutexW.restype = _ct.c_void_p
    _mutex = _k32.CreateMutexW(None, False, 'Global\\BF1ChatOverlay_SingleInstance')
    if _k32.GetLastError() == 183:
        raise SystemExit(0)

    GAME_DIR = detect_game_dir()
    REPORTS = os.path.join(GAME_DIR, 'reports')
    try:
        with open(os.path.join(ROOT, 'overlay.log'), 'a', encoding='utf-8') as _f:
            _f.write(time.strftime('[%H:%M:%S] ') + 'game_dir: %s (reports=%s)\n' % (GAME_DIR, os.path.isdir(REPORTS)))
    except Exception:
        pass
    app = OverlayApp()
    try:
        app.run()
    finally:
        try:
            for p in app.plugins:
                p.call('on_stop', app.ctx)
        except Exception:
            pass
        try:
            app._remove_own_pid()
        except Exception:
            pass
