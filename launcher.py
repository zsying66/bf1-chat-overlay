# -*- coding: utf-8 -*-
"""聊天覆盖层控制台 v3（深色主题，无闪窗进程检测，含聊天模式选择）"""
import json, os, re, subprocess, sys, time, winreg
import tkinter as tk
from tkinter import ttk, messagebox

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import winproc

CFG = os.path.join(ROOT, 'config.json')
OVERLAY = os.path.join(ROOT, 'overlay.py')
WATCHER = os.path.join(ROOT, 'watcher.py')
PIDFILE = os.path.join(ROOT, 'overlay.pid')
WPID = os.path.join(ROOT, 'watcher.pid')

BG = '#14141a'; CARD = '#1c1c24'; FG = '#e8e8e8'; MUTED = '#8a8a96'
ACCENT = '#c8a45c'; DANGER = '#a04a4a'; OK = '#6fbf73'

MODES = [('正常模式', 'normal'), ('战场模式', 'war')]
LANGS = [('zh','中文'),('en','英文'),('ru','俄语'),('ja','日语'),('de','德语'),('fr','法语'),('es','西语'),('pt','葡语'),('it','意语'),('tr','土语'),('pl','波语')]
DEFAULT_W = {'zh':45,'en':20,'ru':10,'ja':8,'de':6,'fr':4,'es':3,'pt':2,'it':1,'tr':1,'pl':1}

def load_cfg():
    try:
        return json.load(open(CFG, encoding='utf-8'))
    except Exception:
        return {}

def save_cfg(cfg):
    with open(CFG, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)



GAME_EXE_NAMES = ('bf1_no_drm.exe', 'BF1.exe', 'bf1.exe', 'BF1OFFLINE.exe')


def _norm_dir(p):
    p = (p or '').strip().strip('"').strip("'")
    if not p:
        return ''
    p = os.path.expanduser(os.path.expandvars(p))
    if os.path.isfile(p):
        p = os.path.dirname(p)
    return os.path.normpath(p) if p else ''


def valid_game_dir(p):
    p = _norm_dir(p)
    if not p or not os.path.isdir(p):
        return False
    for fn in GAME_EXE_NAMES:
        if os.path.isfile(os.path.join(p, fn)):
            return True
    if os.path.isfile(os.path.join(p, 'bf1stats.bin')) and os.path.isfile(os.path.join(p, 'config.txt')):
        return True
    return False


def _steam_libraries():
    roots = []
    try:
        for hive, key, valname in (
                (winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam', 'SteamPath'),
                (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam', 'InstallPath'),
                (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Valve\Steam', 'InstallPath')):
            try:
                with winreg.OpenKey(hive, key) as k:
                    v, _ = winreg.QueryValueEx(k, valname)
                    if v:
                        roots.append(v)
            except Exception:
                pass
    except Exception:
        pass
    libs = []
    for r in roots:
        r = r.replace('/', '\\')
        if r not in libs:
            libs.append(r)
        vf = os.path.join(r, 'steamapps', 'libraryfolders.vdf')
        try:
            txt = open(vf, encoding='utf-8', errors='replace').read()
            for m in re.finditer(r'"path"\s+"([^"]+)"', txt):
                q = m.group(1).replace('\\\\', '\\')
                if q not in libs:
                    libs.append(q)
        except Exception:
            pass
    return libs


def detect_game_dirs():
    """自动识别 Battlefield 1 游戏目录：运行中的游戏进程、Steam 库、常见路径、工具目录上层。"""
    cands = []
    # 1) 正在运行的游戏进程
    try:
        for exe in GAME_EXE_NAMES:
            for pid in winproc.find_pids(exe):
                ep = winproc.exe_path(pid)
                if ep:
                    cands.append(os.path.dirname(ep))
    except Exception:
        pass
    # 2) 已保存的游戏目录 / 工作目录
    try:
        cfgp = os.path.join(ROOT, 'config.json')
        if os.path.exists(cfgp):
            cfg = json.load(open(cfgp, encoding='utf-8'))
            if cfg.get('game_dir'):
                cands.append(cfg['game_dir'])
    except Exception:
        pass
    # 3) Steam 库
    for lib in _steam_libraries():
        cands.append(os.path.join(lib, 'steamapps', 'common', 'Battlefield 1'))
        cands.append(os.path.join(lib, 'SteamApps', 'common', 'Battlefield 1'))
    # 4) 所有盘符常见安装位置
    for drv in 'CDEFGHIJKLMNOPQRSTUVWXYZ':
        base = drv + ':\\'
        if not os.path.isdir(base):
            continue
        for sub in (
                'steam\\steamapps\\common\\Battlefield 1',
                'Steam\\steamapps\\common\\Battlefield 1',
                'SteamLibrary\\steamapps\\common\\Battlefield 1',
                'Program Files (x86)\\Steam\\steamapps\\common\\Battlefield 1',
                'Program Files\\Steam\\steamapps\\common\\Battlefield 1',
                'Games\\Steam\\steamapps\\common\\Battlefield 1',
                '战地1离线\\BF1BOT-AI-Patch-v0.5.0-beta.1-win-x64',
        ):
            cands.append(base + sub)
    # 5) 工具目录与上级目录（工具被解压到游戏目录内时）
    d = ROOT
    for _ in range(5):
        cands.append(d)
        d = os.path.dirname(d)
        if not d or d == os.path.dirname(d):
            break
    out = []
    seen = set()
    for c in cands:
        c = _norm_dir(c)
        if c and c.lower() not in seen and valid_game_dir(c):
            seen.add(c.lower())
            out.append(c)
    return out


def _pythonw_exe():
    exe = sys.executable
    if exe.lower().endswith('python.exe'):
        cand = exe[:-10] + 'pythonw.exe'
        if os.path.exists(cand):
            return cand
    return exe

class App:
    def __init__(self, root):
        self.root = root
        root.title('BF1 聊天覆盖层 · 控制台')
        root.configure(bg=BG)
        root.geometry('680x760')
        root.minsize(580, 540)
        self.cfg = load_cfg()
        self.vars = {}
        self._chatter_per_min = str(round(float(self.cfg.get('chatter_rate', 0.07)) * 120))
        self.style()
        self.build()
        self.refresh()
        if self.cfg.get('auto_start'):
            self.start_watcher()

    def style(self):
        s = ttk.Style()
        s.theme_use('clam')
        s.configure('TFrame', background=BG)
        s.configure('TLabel', background=BG, foreground=FG, font=('Microsoft YaHei UI', 10))
        s.configure('Muted.TLabel', background=BG, foreground=MUTED, font=('Microsoft YaHei UI', 9))
        s.configure('Title.TLabel', background=BG, foreground=ACCENT, font=('Microsoft YaHei UI', 17, 'bold'))
        s.configure('TButton', background='#2a2a35', foreground='#ffffff', borderwidth=0, focusthickness=0,
                    padding=(14, 7), font=('Microsoft YaHei UI', 10))
        s.map('TButton', background=[('active', '#3a3a48')], foreground=[('active', '#ffffff')])
        s.configure('Accent.TButton', background=ACCENT, foreground='#14141a', font=('Microsoft YaHei UI', 10, 'bold'))
        s.map('Accent.TButton', background=[('active', '#e0b768')])
        s.configure('Danger.TButton', background='#3a2626', foreground='#e0b0b0')
        s.map('Danger.TButton', background=[('active', DANGER)])
        s.configure('TNotebook', background=BG, borderwidth=0)
        s.configure('TNotebook.Tab', background='#22222b', foreground=MUTED, padding=(18, 9), font=('Microsoft YaHei UI', 10))
        s.map('TNotebook.Tab', background=[('selected', CARD)], foreground=[('selected', ACCENT)])
        s.configure('TEntry', fieldbackground='#1f1f28', foreground='#ffffff', insertcolor='#ffffff', borderwidth=0, padding=6)
        s.configure('TCombobox', fieldbackground='#1f1f28', background='#1f1f28', foreground='#ffffff',
                    arrowcolor='#d8d8d8', borderwidth=0, padding=6)
        s.map('TCombobox', fieldbackground=[('readonly', '#1f1f28'), ('active', '#262632')],
              foreground=[('readonly', '#ffffff')], background=[('readonly', '#1f1f28')],
              selectbackground=[('readonly', '#1f1f28')], selectforeground=[('readonly', '#ffffff')])
        self.root.option_add('*TCombobox*Listbox.background', '#1f1f28')
        self.root.option_add('*TCombobox*Listbox.foreground', '#ffffff')
        self.root.option_add('*TCombobox*Listbox.selectBackground', '#3a3a48')

    def header(self):
        h = tk.Frame(self.root, bg=BG)
        h.pack(fill='x', padx=18, pady=(16, 4))
        ttk.Label(h, text='BF1 聊天覆盖层', style='Title.TLabel').pack(side='left')
        ttk.Label(h, text='  不读写游戏内存 · 事件驱动 · 插件化', style='Muted.TLabel').pack(side='left', pady=(8, 0))

    def build(self):
        self.header()
        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill='x', padx=18, pady=(4, 8))
        ttk.Button(bar, text='启动覆盖层', style='Accent.TButton', command=self.start_overlay).pack(side='left', padx=(0, 8))
        ttk.Button(bar, text='停止', style='Danger.TButton', command=self.stop_overlay).pack(side='left', padx=(0, 8))
        ttk.Button(bar, text='保存设置', command=self.save).pack(side='left', padx=(0, 8))
        ttk.Button(bar, text='重启覆盖层', command=self.restart_overlay).pack(side='left', padx=(0, 8))
        ttk.Button(bar, text='打开目录', command=lambda: os.startfile(ROOT)).pack(side='right')
        ttk.Button(bar, text='关于', command=self.about).pack(side='right', padx=(0, 8))
        ttk.Button(bar, text='自定义台词', command=self.custom_lines_editor).pack(side='right', padx=(0, 8))
        ttk.Button(bar, text='bot 名单', command=self.bot_names_editor).pack(side='right', padx=(0, 8))

        def scroll_page(nb_, title):
            outer = tk.Frame(nb_, bg=CARD)
            nb_.add(outer, text=title)
            canvas = tk.Canvas(outer, bg=CARD, highlightthickness=0)
            vsb = ttk.Scrollbar(outer, orient='vertical', command=canvas.yview)
            canvas.configure(yscrollcommand=vsb.set)
            vsb.pack(side='right', fill='y')
            canvas.pack(side='left', fill='both', expand=True)
            inner = tk.Frame(canvas, bg=CARD)
            win = canvas.create_window((0, 0), window=inner, anchor='nw')
            inner.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
            canvas.bind('<Configure>', lambda e: canvas.itemconfigure(win, width=e.width))
            canvas.bind_all('<MouseWheel>', lambda e: canvas.yview_scroll(int(-e.delta / 120), 'units'))
            return inner

        nb = ttk.Notebook(self.root)
        nb.pack(fill='both', expand=True, padx=18, pady=(0, 8))

        f1 = scroll_page(nb, '基本')
        tk.Button(f1, text='＋ 添加我的台词（点这里编辑，一行一句）', command=self.custom_lines_editor,
                  bg=ACCENT, fg='#111', relief='flat', font=('Microsoft YaHei UI', 11, 'bold'),
                  padx=10, pady=6).pack(fill='x', padx=8, pady=(8, 6))
        tk.Button(f1, text='✎ 改游戏内玩家名', command=self.player_name_editor,
                  bg=CARD, fg=FG, relief='flat', font=('Microsoft YaHei UI', 11),
                  padx=10, pady=6).pack(fill='x', padx=8, pady=(0, 6))
        tk.Button(f1, text='✎ 编辑 / 导入 bot 名单（支持 txt）', command=self.bot_names_editor,
                  bg=CARD, fg=FG, relief='flat', font=('Microsoft YaHei UI', 11),
                  padx=10, pady=6).pack(fill='x', padx=8, pady=(0, 8))
        self.check(f1, '随游戏自动启动 / 退出自动关闭（后台监听）', 'auto_start', False)
        self.check(f1, '开机自启（登录后自动运行监听）', 'windows_startup', False)
        self.check(f1, '音效：冲锋哨（指挥部下达冲锋时）', 'sound_enabled', True)
        self.mode_cb = self.combo(f1, '聊天模式', 'chat_mode', MODES, 'normal')
        self.mode_cb.bind('<<ComboboxSelected>>', self.on_mode_change)
        self._game_dir_row(f1)
        self.combo(f1, '覆盖层定位', 'anchor',
                   [('自动 auto', 'auto'), ('跟随游戏窗口 game', 'game'), ('固定屏幕左上 screen', 'screen')], 'auto')
        self.row(f1, '闲聊频率（条/分钟）', 'chatter_per_min', self._chatter_per_min)
        tk.Label(f1, text='0 = 只有事件触发；正常 4~12；沉浸战场自动加密；仅特殊报告只发里程碑/榜单。',
                 bg=CARD, fg=MUTED, font=('Microsoft YaHei UI', 10)).pack(anchor='w', padx=12, pady=(0, 6))
        self.row(f1, '小队模式 auto/on/off', 'in_squad', 'auto')
        FACS = ['', '德軍', '英軍', '法軍', '美軍', '鄂圖曼', '義軍', '奧匈', '俄軍', '紅軍', '白軍']
        MAPS = ['', '亞眠', '阿爾貢森林', '蒙特格拉帕', '法歐堡', '西奈沙漠', '蘇伊士', '凡爾登高地',
                '蘇瓦松', '加利西亞', '沃爾加河畔', '察里津', '阿爾比恩', '赫爾戈蘭灣', '索姆河',
                '帕斯尚爾', '卡波雷托', '阿奇貝', '聖康坦疤痕', '舞廳', '河口', '布魯姆']
        self.combo(f1, '阵营（留空=自动）', 'force_faction', [(x, x) for x in FACS], '')
        self.combo(f1, '攻防（留空=自动）', 'force_side', [('', ''), ('進攻 atk', 'atk'), ('防守 def', 'def')], '')
        self.combo(f1, '地图（留空=自动）', 'force_map', [(x, x) for x in MAPS], '')
        self.freq_row(f1, '指挥部频率', 'freq_hq', 'freq_hq')
        self.freq_row(f1, '连长频率', 'freq_leader', 'freq_leader')
        self.freq_row(f1, '士兵频率', 'freq_soldier', 'freq_soldier')
        self.freq_row(f1, '编制播报频率', 'freq_unit', 'freq_unit')

        f2 = scroll_page(nb, '显示')
        self.row(f2, '字号', 'font_size', str(self.cfg.get('font_size', 13)))
        self.row(f2, '最多行数', 'max_lines', str(self.cfg.get('max_lines', 7)))
        self.row(f2, '停留秒数', 'linger_sec', str(self.cfg.get('linger_sec', 16)))
        self.row(f2, '淡入毫秒', 'fade_in_ms', str(self.cfg.get('fade_in_ms', 350)))
        self.row(f2, '淡出毫秒', 'fade_out_ms', str(self.cfg.get('fade_out_ms', 600)))
        self.row(f2, '左边距', 'left_margin', str(self.cfg.get('left_margin', 24)))
        self.row(f2, '上边距', 'top_margin', str(self.cfg.get('top_margin', 90)))

        fl = scroll_page(nb, '语言')
        tk.Label(fl, text='各语言权重（越大越多；同一名字语言固定）', bg=CARD, fg=MUTED,
                 font=('Microsoft YaHei UI', 10)).pack(anchor='w', padx=10, pady=(8, 4))
        lw = (self.cfg.get('lang_weights') or DEFAULT_W)
        for code, label in LANGS:
            self.row(fl, label, 'lw_' + code, str(lw.get(code, DEFAULT_W[code])), width=10)
        self.row(fl, '拼音比例 (0~1)', 'pinyin_rate', str(self.cfg.get('pinyin_rate', 0.1)), width=10)

        f3 = scroll_page(nb, 'LLM（可选）')
        self.check(f3, '启用 LLM 实时生成（失败自动回退本地台词）', 'llm_enabled', False)
        self.row(f3, '接口地址', 'llm_base_url', (self.cfg.get('llm') or {}).get('base_url','https://api.deepseek.com/v1'), 42)
        self.row(f3, 'API Key', 'llm_api_key', (self.cfg.get('llm') or {}).get('api_key',''), 42, show='*')
        self.row(f3, '模型', 'llm_model', (self.cfg.get('llm') or {}).get('model','deepseek-chat'), 26)
        self.row(f3, '生成间隔(秒)', 'llm_interval', str((self.cfg.get('llm') or {}).get('min_interval_sec', 60)))
        tk.Label(f3, text='不填 Key 不会联网；Key 只保存在本机 config.json。', bg=CARD, fg=MUTED,
                 font=('Microsoft YaHei UI', 10)).pack(anchor='w', padx=10, pady=8)

        st = tk.Frame(self.root, bg=CARD)
        st.pack(fill='x', padx=18, pady=(0, 12))
        self.dot_overlay = tk.Label(st, text='●', bg=CARD, fg=DANGER, font=('Arial', 12))
        self.dot_overlay.pack(side='left', padx=(12, 2), pady=8)
        self.lbl_overlay = tk.Label(st, text='覆盖层未运行', bg=CARD, fg=MUTED, font=('Microsoft YaHei UI', 10))
        self.lbl_overlay.pack(side='left', padx=(0, 18))
        self.dot_game = tk.Label(st, text='●', bg=CARD, fg=DANGER, font=('Arial', 12))
        self.dot_game.pack(side='left', padx=(0, 2))
        self.lbl_game = tk.Label(st, text='游戏未运行', bg=CARD, fg=MUTED, font=('Microsoft YaHei UI', 10))
        self.lbl_game.pack(side='left', padx=(0, 18))
        self.lbl_auto = tk.Label(st, text='自动启动：关', bg=CARD, fg=MUTED, font=('Microsoft YaHei UI', 10))
        self.lbl_auto.pack(side='left')
        self.lbl_fac = tk.Label(st, text='', bg=CARD, fg=ACCENT, font=('Microsoft YaHei UI', 10))
        self.lbl_fac.pack(side='right', padx=(0, 12))
        self.lbl_map = tk.Label(st, text='', bg=CARD, fg=MUTED, font=('Microsoft YaHei UI', 10))
        self.lbl_map.pack(side='right', padx=(0, 12))


    def _game_dir_row(self, parent):
        fr = tk.Frame(parent, bg=CARD); fr.pack(fill='x', padx=10, pady=4)
        tk.Label(fr, text='游戏目录', width=10, anchor='w', bg=CARD, fg=FG,
                 font=('Microsoft YaHei UI', 10)).pack(side='left')
        v = tk.StringVar(value=self.cfg.get('game_dir', '') or '')
        e = ttk.Entry(fr, textvariable=v, width=22)
        e.pack(side='left', fill='x', expand=True)
        self.vars['game_dir'] = v

        def browse():
            from tkinter import filedialog
            start = _norm_dir(v.get()) or (detect_game_dirs()[0] if detect_game_dirs() else ROOT)
            d = filedialog.askdirectory(parent=self.root, initialdir=start,
                                        title='选择 Battlefield 1 游戏目录（里面有 bf1_no_drm.exe / BF1.exe）')
            if d:
                v.set(_norm_dir(d))

        def autod():
            ds = detect_game_dirs()
            if ds:
                v.set(ds[0])
                messagebox.showinfo('已识别游戏目录', '找到：\n' + ds[0], parent=self.root)
            else:
                messagebox.showwarning('未找到',
                                       '没有自动找到游戏目录。\n请点击「浏览…」手动选择 Battlefield 1 的安装文件夹',
                                       parent=self.root)

        ttk.Button(fr, text='浏览…', command=browse).pack(side='left', padx=(4, 0))
        ttk.Button(fr, text='自动检测', command=autod).pack(side='left', padx=(4, 0))
        return e

    def row(self, parent, label, key, default='', width=26, show=None):
        fr = tk.Frame(parent, bg=CARD); fr.pack(fill='x', padx=10, pady=4)
        tk.Label(fr, text=label, width=16, anchor='w', bg=CARD, fg=FG, font=('Microsoft YaHei UI', 10)).pack(side='left')
        try:
            cur = self.cfg.get(key, default)
            if cur is None:
                cur = default
        except Exception:
            cur = default
        v = tk.StringVar(value=str(cur))
        e = ttk.Entry(fr, textvariable=v, width=width, show=show)
        e.pack(side='left', fill='x', expand=True)
        self.vars[key] = v
        return e

    def freq_row(self, parent, label, key, ckey):
        fr = tk.Frame(parent, bg=CARD); fr.pack(fill='x', padx=10, pady=4)
        tk.Label(fr, text=label, width=16, anchor='w', bg=CARD, fg=FG, font=('Microsoft YaHei UI', 10)).pack(side='left')
        v = tk.DoubleVar(value=float(self.cfg.get(key, 1.0) or 1.0))
        val = tk.Label(fr, text='%.1fx' % v.get(), bg=CARD, fg=ACCENT, width=5, font=('Microsoft YaHei UI', 10))
        val.pack(side='right')
        s = ttk.Scale(fr, from_=0.3, to=2.5, variable=v, orient='horizontal',
                      command=lambda x, lb=val: lb.config(text='%.1fx' % float(x)))
        s.pack(side='left', fill='x', expand=True, padx=(8, 8))
        self.vars[key] = v

    def combo(self, parent, label, key, values, default):
        fr = tk.Frame(parent, bg=CARD); fr.pack(fill='x', padx=10, pady=4)
        tk.Label(fr, text=label, width=16, anchor='w', bg=CARD, fg=FG, font=('Microsoft YaHei UI', 10)).pack(side='left')
        cur = self.cfg.get(key, default)
        disp = next((d for d, v in values if v == cur), values[0][0])
        sv = tk.StringVar(value=disp)
        cb = ttk.Combobox(fr, textvariable=sv, values=[d for d, _ in values], state='readonly', width=24)
        cb.pack(side='left', fill='x', expand=True)
        self.vars[key] = (sv, values)
        return cb

    def check(self, parent, label, key, default=False):
        v = tk.BooleanVar(value=bool(self.cfg.get(key, default)))
        tk.Checkbutton(parent, text=label, variable=v, bg=CARD, fg=FG, selectcolor='#2a2a35',
                       activebackground=CARD, activeforeground=ACCENT, font=('Microsoft YaHei UI', 10),
                       bd=0, highlightthickness=0).pack(anchor='w', padx=10, pady=(12, 4))
        self.vars[key] = v

    def collect(self):
        c = dict(self.cfg)
        try:
            gd = _norm_dir(self.vars['game_dir'].get())
            if gd:
                c['game_dir'] = gd
            else:
                c.pop('game_dir', None)
        except Exception:
            pass
        def num(v, t, d):
            try: return t(v)
            except Exception: return d
        for k, t, d, var in [
            ('font_size', int, 13, 'font_size'), ('max_lines', int, 7, 'max_lines'),
            ('linger_sec', float, 16, 'linger_sec'), ('fade_in_ms', int, 350, 'fade_in_ms'),
            ('fade_out_ms', int, 600, 'fade_out_ms'), ('left_margin', int, 24, 'left_margin'),
            ('top_margin', int, 24, 'top_margin')]:
            c[k] = num(self.vars[var].get(), t, d)
        sv, values = self.vars['chat_mode']
        c['chat_mode'] = dict((d, v) for d, v in values).get(sv.get(), 'normal')
        c['war_mode'] = (c['chat_mode'] == 'war')
        for key in ('force_faction', 'force_side', 'force_map'):
            try:
                sv, values = self.vars[key]
                val = dict((d, v) for d, v in values).get(sv.get(), '')
                if val:
                    c[key] = val
                else:
                    c.pop(key, None)
            except Exception:
                pass
        per_min = num(self.vars['chatter_per_min'].get(), float, 8.0)
        c['chatter_rate'] = max(0.0, min(1.0, per_min / 120.0))
        c['in_squad'] = self.vars['in_squad'].get() or 'auto'
        for k in ('freq_hq', 'freq_leader', 'freq_soldier', 'freq_unit'):
            try:
                c[k] = round(float(self.vars[k].get()), 2)
            except Exception:
                c[k] = 1.0
        c['auto_start'] = bool(self.vars['auto_start'].get())
        try:
            c['sound_enabled'] = bool(self.vars['sound_enabled'].get())
        except Exception:
            pass
        try:
            c['windows_startup'] = bool(self.vars['windows_startup'].get())
        except Exception:
            pass
        llm = dict(c.get('llm') or {})
        llm['enabled'] = bool(self.vars['llm_enabled'].get())
        llm['base_url'] = self.vars['llm_base_url'].get().strip()
        llm['api_key'] = self.vars['llm_api_key'].get().strip()
        llm['model'] = self.vars['llm_model'].get().strip() or 'deepseek-chat'
        llm['min_interval_sec'] = num(self.vars['llm_interval'].get(), float, 60)
        c['llm'] = llm
        weights = {}
        for code, _ in LANGS:
            try:
                weights[code] = int(float(self.vars['lw_' + code].get()))
            except Exception:
                weights[code] = DEFAULT_W[code]
        c['lang_weights'] = weights
        try:
            c['pinyin_rate'] = float(self.vars['pinyin_rate'].get())
        except Exception:
            c['pinyin_rate'] = 0.1
        return c

    def watcher_pid(self):
        try:
            pid = int(open(WPID).read().strip())
            return pid if winproc.pid_alive(pid) else None
        except Exception:
            return None

    def overlay_pid(self):
        try:
            pid = int(open(PIDFILE).read().strip())
            return pid if winproc.pid_alive(pid) else None
        except Exception:
            return None

    def custom_lines_editor(self):
        import json as _json
        path = os.path.join(ROOT, 'custom_lines.json')
        try:
            data = _json.load(open(path, encoding='utf-8'))
        except Exception:
            data = {}
        win = tk.Toplevel(self.root)
        win.title('自定义台词（一行一句，保存后立刻生效）')
        win.geometry('1000x720')
        win.configure(bg=BG)
        tk.Label(win, text='每行一条台词；不要删除字段。保存后下一次播报即生效。',
                 bg=BG, fg=MUTED, font=('Microsoft YaHei UI', 10)).pack(anchor='w', padx=10, pady=(8, 4))
        body = tk.Frame(win, bg=BG); body.pack(fill='both', expand=True, padx=10, pady=4)
        keys = [('正常·日常聊天', 'normal_chat'), ('正常·玩梗/骂人', 'normal_meme'),
                ('正常·粗话/嘲讽', 'normal_rage'), ('战场·士兵', 'war_soldier'),
                ('战场·连长', 'war_leader'), ('战场·队长(班/排)', 'war_squad'),
                ('战场·指挥部', 'war_hq')]
        texts = {}
        for i, (label, key) in enumerate(keys):
            col = tk.Frame(body, bg=BG); col.grid(row=i // 3, column=i % 3, sticky='nsew', padx=4, pady=4)
            body.columnconfigure(i % 3, weight=1); body.rowconfigure(i // 3, weight=1)
            tk.Label(col, text=label, bg=BG, fg=FG, font=('Microsoft YaHei UI', 10, 'bold')).pack(anchor='w')
            txt = tk.Text(col, height=7, width=28, bg=CARD, fg=FG, insertbackground=FG,
                          relief='flat', font=('Microsoft YaHei UI', 10))
            txt.pack(fill='both', expand=True)
            txt.insert('1.0', '\n'.join(data.get(key) or []))
            texts[key] = txt

        def do_save():
            out = {'_说明': data.get('_说明', '一行一句，保存后重启覆盖层生效')}
            for _, key in keys:
                lines = [x.strip() for x in texts[key].get('1.0', 'end').splitlines() if x.strip()]
                out[key] = lines
            try:
                _json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
                messagebox.showinfo('已保存', '自定义台词已保存，立刻生效。')
            except Exception as e:
                messagebox.showerror('保存失败', str(e))
        tk.Button(win, text='保存', command=do_save, bg=ACCENT, fg='#111', relief='flat',
                  font=('Microsoft YaHei UI', 11, 'bold'), padx=24, pady=6).pack(pady=8)

    def _game_dir(self):
        try:
            v = self.vars['game_dir'].get()
        except Exception:
            v = ''
        for g in (v, self.cfg.get('game_dir') or ''):
            p = _norm_dir(g)
            if valid_game_dir(p):
                return p
        ds = detect_game_dirs()
        return ds[0] if ds else ''

    def bot_names_editor(self):
        gdir = self._game_dir()
        target = os.path.join(gdir, 'bf1bot_names.txt') if gdir else ''
        default = os.path.join(ROOT, 'bot_names.txt')
        cur = ''
        try:
            if target and os.path.exists(target):
                cur = open(target, encoding='utf-8', errors='replace').read()
            elif os.path.exists(default):
                cur = open(default, encoding='utf-8').read()
        except Exception:
            cur = ''
        win = tk.Toplevel(self.root)
        win.title('bot 名单（对局中生成的新 bot 生效；重启游戏后必定生效）')
        win.geometry('520x680')
        win.configure(bg=BG)
        tk.Label(win, text='目标文件：%s' % (target or '未找到游戏目录'),
                 bg=BG, fg=MUTED, font=('Microsoft YaHei UI', 9)).pack(anchor='w', padx=10, pady=(8, 4))
        txt = tk.Text(win, bg=CARD, fg=FG, insertbackground=FG, relief='flat',
                      font=('Microsoft YaHei UI', 11), wrap='none')
        txt.pack(fill='both', expand=True, padx=10, pady=4)
        txt.insert('1.0', cur)

        def load_default():
            try:
                txt.delete('1.0', 'end')
                txt.insert('1.0', open(default, encoding='utf-8').read())
            except Exception as e:
                messagebox.showerror('失败', str(e))

        def save():
            if not target:
                messagebox.showerror('失败', '找不到游戏目录，请在“基本”页填写游戏目录')
                return
            lines = [x.strip() for x in txt.get('1.0', 'end').splitlines() if x.strip()]
            if not lines:
                messagebox.showerror('失败', '名单是空的')
                return
            try:
                bak = target + '.bak'
                if os.path.exists(target) and not os.path.exists(bak):
                    import shutil
                    shutil.copy2(target, bak)
                with open(target, 'w', encoding='utf-8', newline='\n') as f:
                    f.write('\n'.join(lines) + '\n')
                # 名字钩子实际读取的是游戏目录的 bot_names.txt（插件会从 ROOT 同步）
                try:
                    with open(os.path.join(gdir, 'bot_names.txt'), 'w', encoding='utf-8', newline='\n') as fg:
                        fg.write('\n'.join(lines) + '\n')
                except Exception:
                    pass
                own = os.path.join(ROOT, 'bot_names.txt')
                try:
                    with open(own, 'w', encoding='utf-8', newline='\n') as f0:
                        f0.write('\n'.join(lines) + '\n')
                except Exception:
                    pass
                messagebox.showinfo('已保存', '已写入 %d 个名字。\n说明：只对之后新生成的 bot 生效，已生成的 bot 不会改名；重启游戏后必定用新名单；每条名字最多 23 字节（英文 23 字符，中文约 7 字）。' % len(lines))
            except Exception as e:
                messagebox.showerror('保存失败', str(e))

        def import_txt():
            try:
                from tkinter import filedialog
                fp = filedialog.askopenfilename(title='选择 txt 名单', filetypes=[('文本', '*.txt'), ('所有文件', '*.*')])
                if not fp:
                    return
                data = open(fp, encoding='utf-8', errors='replace').read().splitlines()
                names = [x.strip() for x in data if x.strip()]
                txt.delete('1.0', 'end')
                txt.insert('1.0', '\n'.join(names))
            except Exception as e:
                messagebox.showerror('导入失败', str(e))

        bar2 = tk.Frame(win, bg=BG); bar2.pack(pady=8)
        tk.Button(bar2, text='载入插件默认名单', command=load_default, bg=CARD, fg=FG,
                  relief='flat', padx=12, pady=6).pack(side='left', padx=6)
        tk.Button(bar2, text='从 txt 导入', command=import_txt, bg=CARD, fg=FG,
                  relief='flat', padx=12, pady=6).pack(side='left', padx=6)
        tk.Button(bar2, text='保存到游戏', command=save, bg=ACCENT, fg='#111',
                  relief='flat', padx=18, pady=6, font=('Microsoft YaHei UI', 11, 'bold')).pack(side='left', padx=6)
    def player_name_editor(self):
        gdir = self._game_dir()
        cfgp = os.path.join(gdir, 'config.txt') if gdir else ''
        cur = ''
        if cfgp and os.path.exists(cfgp):
            try:
                for line in open(cfgp, encoding='utf-8', errors='replace'):
                    if line.strip().lower().startswith('name='):
                        cur = line.split('=', 1)[1].strip()
                        break
            except Exception:
                pass
        win = tk.Toplevel(self.root)
        win.title('游戏内玩家名（写入 config.txt）')
        win.geometry('420x160')
        win.configure(bg=BG)
        tk.Label(win, text='游戏内显示名字（重启游戏后生效）', bg=BG, fg=MUTED,
                 font=('Microsoft YaHei UI', 9)).pack(anchor='w', padx=12, pady=(10, 4))
        ent = tk.Entry(win, bg=CARD, fg=FG, insertbackground=FG, relief='flat',
                       font=('Microsoft YaHei UI', 12))
        ent.pack(fill='x', padx=12)
        ent.insert(0, cur)

        def save():
            if not cfgp or not os.path.exists(cfgp):
                messagebox.showerror('失败', '找不到 config.txt（先在“基本”页填游戏目录）')
                return
            name = ent.get().strip()
            if not name:
                messagebox.showerror('失败', '名字不能为空')
                return
            try:
                lines = open(cfgp, encoding='utf-8', errors='replace').read().splitlines()
                done = False
                for i, line in enumerate(lines):
                    if line.strip().lower().startswith('name='):
                        lines[i] = 'Name=' + name
                        done = True
                        break
                if not done:
                    lines.insert(1, 'Name=' + name)
                open(cfgp + '.bak_name', 'w', encoding='utf-8').write('\n'.join(open(cfgp, encoding='utf-8', errors='replace').read().splitlines()) + '\n')
                open(cfgp, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
                messagebox.showinfo('已保存', '玩家名改为 %s，重启游戏后生效。' % name)
            except Exception as e:
                messagebox.showerror('保存失败', str(e))

        tk.Button(win, text='保存到 config.txt', command=save, bg=ACCENT, fg='#111',
                  relief='flat', padx=18, pady=6, font=('Microsoft YaHei UI', 11, 'bold')).pack(pady=12)

    def mem_rename(self):
        import subprocess
        names = []
        try:
            names = [l.strip() for l in open(os.path.join(ROOT, 'bot_names.txt'), encoding='utf-8', errors='replace')
                     if l.strip() and not l.strip().startswith('#') and all(32 <= ord(c) < 127 for c in l.strip())]
        except Exception:
            pass
        if not names:
            messagebox.showerror('失败', 'bot_names.txt 里没有可用的英文名字')
            return
        if not messagebox.askyesno('确认', '将把 %d 个英文名字写入当前游戏进程内存（只改呼号字符串）。\n游戏崩溃会丢失本局进度，继续？' % len(names)):
            return
        script = os.path.join(ROOT, 'rename_bots_mem.py')
        try:
            r = subprocess.run([sys.executable, script, 'rename'] + names[:64], capture_output=True, text=True, timeout=180)
            messagebox.showinfo('结果', (r.stdout or '')[-500:] + (r.stderr or '')[-300:])
        except Exception as e:
            messagebox.showerror('失败', str(e))

    def about(self):
        messagebox.showinfo('关于 · BF1 聊天覆盖层',
                            'BF1 聊天覆盖层（离线 bot 战场电台）\n'
                            '版本 1.2\n\n'
                            '由B站：芝士吉诃德使用DeepSeek Harness完成，请勿下载来源不明安装包。\n\n'
                            '本插件为独立外挂式覆盖层，不修改游戏文件。\n'
                            '欢迎转载，请保留作者与出处；\n'
                            '请勿从来源不明的网盘/三连包下载。')

    def on_mode_change(self, _evt=None):
        try:
            c = self.collect()
            save_cfg(c)
            self.cfg = c
        except Exception:
            pass

    def restart_overlay(self):
        self.stop_overlay()
        time.sleep(0.8)
        self.start_overlay()

    def open_input(self):
        try:
            open(os.path.join(ROOT, 'input.flag'), 'w').close()
        except Exception as e:
            messagebox.showerror('失败', str(e))

    def start_watcher(self):
        if not self.watcher_pid():
            subprocess.Popen([_pythonw_exe(), WATCHER], cwd=ROOT, close_fds=True, creationflags=0x08000000)

    def set_startup(self, enable):
        key = r'Software\Microsoft\Windows\CurrentVersion\Run'
        name = 'BF1ChatOverlayWatcher'
        try:
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE)
        except OSError:
            k = winreg.CreateKey(winreg.HKEY_CURRENT_USER, key)
        try:
            if enable:
                pyw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
                winreg.SetValueEx(k, name, 0, winreg.REG_SZ, '"' + pyw + '" "' + WATCHER + '"')
            else:
                try:
                    winreg.DeleteValue(k, name)
                except OSError:
                    pass
        finally:
            winreg.CloseKey(k)

    def save(self):
        try:
            c = self.collect()
            gd = _norm_dir(c.get('game_dir', ''))
            if gd and not valid_game_dir(gd):
                messagebox.showerror('游戏目录无效',
                                     '目录里找不到 bf1_no_drm.exe / BF1.exe / bf1stats.bin：\n' + gd +
                                     '\n请点「浏览…」选择 Battlefield 1 的安装文件夹。')
                return
            if not gd:
                ds = detect_game_dirs()
                if ds:
                    gd = ds[0]
                    c['game_dir'] = gd
                    try:
                        self.vars['game_dir'].set(gd)
                    except Exception:
                        pass
            if not gd:
                messagebox.showerror('找不到游戏目录',
                                     '自动识别失败。请点「浏览…」选择 Battlefield 1 游戏文件夹（里面有 bf1_no_drm.exe 或 BF1.exe）。')
                return
            self.cfg = c
            save_cfg(c)
            self.set_startup(bool(c.get('windows_startup')))
            if c.get('auto_start'):
                self.start_watcher()
            elif self.watcher_pid():
                winproc.kill_pid(self.watcher_pid())
            messagebox.showinfo('已保存', '已保存：游戏目录 = ' + gd + '\n重启覆盖层后生效。')
        except Exception as e:
            messagebox.showerror('保存失败', str(e))
        self.refresh()

    def start_overlay(self):
        proc = None
        try:
            if not self.overlay_pid():
                # 清掉上次残留的 PID 文件
                try:
                    os.remove(PIDFILE)
                except Exception:
                    pass
                proc = subprocess.Popen([_pythonw_exe(), OVERLAY], cwd=ROOT, close_fds=True,
                                        creationflags=0x08000000)
                for _ in range(15):
                    time.sleep(0.4)
                    if self.overlay_pid():
                        break
                if not self.overlay_pid():
                    tail = ''
                    try:
                        tail = open(os.path.join(ROOT, 'overlay.log'), encoding='utf-8', errors='replace').read()[-500:]
                    except Exception:
                        pass
                    messagebox.showerror('覆盖层没有启动',
                                         '覆盖层进程没有跑起来。最近日志：\n' + (tail or '(无日志)') +
                                         '\n可尝试直接双击「启动聊天覆盖层.bat」看提示。')
        except Exception as e:
            messagebox.showerror('启动失败', str(e))
        self.refresh()

    def stop_overlay(self):
        pid = self.overlay_pid()
        if pid:
            winproc.kill_pid(pid)
        wp = self.watcher_pid()
        if wp:
            winproc.kill_pid(wp)
        self.refresh()

    def refresh(self):
        pid = self.overlay_pid()
        game = winproc.game_running()
        auto = '开' if load_cfg().get('auto_start') else '关'
        self.dot_overlay.config(fg=OK if pid else DANGER)
        self.lbl_overlay.config(text=('覆盖层运行中 (pid %s)' % pid) if pid else '覆盖层未运行')
        self.dot_game.config(fg=OK if game else DANGER)
        self.lbl_game.config(text='游戏运行中' if game else '游戏未运行')
        self.lbl_auto.config(text='自动启动：' + auto)
        self.root.after(2000, self.refresh)

if __name__ == '__main__':
    root = tk.Tk()
    App(root)
    root.mainloop()
