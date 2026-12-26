# -*- coding: utf-8 -*-
"""回复玩家聊天（只读内存）

记录结构（逆向所得）：
  +0x00  8 字节哨兵 FF..FF
  +0x38  频道 dword = 2
  +0x40  文本（0x100 字节，0 结尾，UTF-8）
策略：启动时全内存扫描一次，之后每 5 秒在已知记录附近（±1MB）增量扫描，
捕获新槽位；文本变化或新记录 = 玩家发了一条聊天，让随机 bot 按关键词回一句。
"""
import ctypes, ctypes.wintypes as wt, json, os, queue, re, threading, time

PLUGIN = {'name': 'player_chat'}
_pending_replies = []

REPLIES = [
    (re.compile(r'kong\s*bao|kao\s*bao|k\s*b|空爆|迫擊|kb', re.I), ['空爆禁了', '禁了吧', '又來']),
    (re.compile(r'\bgg\b|good game|hao wan|好玩', re.I), ['gg', 'good game', '打得還行']),
    (re.compile(r'medic|jiu|救|扶|醫療|xue', re.I), ['來了', '醫療兵在路上', '撐住']),
    (re.compile(r'push|chong|tui|衝|推|上', re.I), ['衝了', '跟我上', '走']),
    (re.compile(r'thx|thank|xie|xiexie|謝', re.I), ['沒事', '客氣', '小意思']),
    (re.compile(r'ni\s*shi\s*shui|who|你是誰|nss', re.I), ['我是你隊友', '你猜', '？']),
    (re.compile(r'[?？]'), ['怎麼了', '？', '啥']),
]
FALLBACK = ['收到', '了解', '哈哈', '？', '...', '嗯', '+1', '你說什麼']
ECHO = ['「{m}」？', '{m}？', '你說 {m}？']

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def log(msg):
    try:
        with open(os.path.join(ROOT, 'player_chat.log'), 'a', encoding='utf-8') as f:
            f.write(time.strftime('[%H:%M:%S] ') + msg + '\n')
    except Exception:
        pass

class Scanner:
    def __init__(self):
        self.records = {}
        self.seen = set()
        self.q = queue.Queue()
        self.busy = False
        self.poll_t = 0.0
        self.scan_t = 0.0
        self.k32 = ctypes.WinDLL('kernel32', use_last_error=True)
        self.k32.OpenProcess.restype = wt.HANDLE

    def pid(self, ctx):
        try:
            import sys
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            if root not in sys.path:
                sys.path.insert(0, root)
            import winproc
            pids = winproc.game_pids() if hasattr(winproc, 'game_pids') else winproc.find_pids('BF1OFFLINE.exe')
            if pids:
                return int(pids[0])
        except Exception:
            pass
        try:
            files = [os.path.join(ctx.reports, n) for n in os.listdir(ctx.reports)
                     if n.startswith('bots_') and n.endswith('.json')]
            j = json.load(open(max(files, key=os.path.getmtime), encoding='utf-8'))
            return int(j.get('pid', 0))
        except Exception:
            return 0

    def _scan_region(self, h, start, end, budget=6 << 20):
        out = []
        sig = (0xBFFC00A0).to_bytes(8, 'little')
        pos = start
        while pos < end and budget > 0:
            n = min(1 << 20, end - pos, budget)
            buf = ctypes.create_string_buffer(n)
            got = ctypes.c_size_t()
            if not self.k32.ReadProcessMemory(h, ctypes.c_void_p(pos), buf, n, ctypes.byref(got)) or got.value < 0x50:
                pos += n
                budget -= n
                continue
            data = buf.raw[:got.value]
            budget -= got.value
            search = 0
            while True:
                j = data.find(sig, search)
                if j < 0:
                    break
                search = j + 8
                i = j - 0x18
                if i < 0 or i + 0x50 > len(data):
                    continue
                if int.from_bytes(data[i + 0x38:i + 0x3C], 'little') != 2:
                    continue
                txt = data[i + 0x40:i + 0x140].split(b'\x00')[0]
                if not (3 <= len(txt) <= 80):
                    continue
                okp = False
                for o in (0x08, 0x10, 0x20, 0x28, 0x30):
                    v = int.from_bytes(data[i + o:i + o + 8], 'little')
                    if 0x10000 < v < 0x7FFFFFFFFFFF:
                        okp = True
                        break
                if not okp:
                    continue
                try:
                    s = txt.decode('utf-8')
                except UnicodeDecodeError:
                    continue
                if s.isprintable():
                    out.append((pos + i, s))
            pos += got.value
        return out

    def full_scan(self, ctx):
        import numpy as np
        pid = self.pid(ctx)
        if not pid:
            log('no game pid')
            return
        k32 = self.k32
        h = k32.OpenProcess(0x0410, False, pid)
        if not h:
            log('open process failed')
            return
        try:
            class MBI(ctypes.Structure):
                _fields_ = [('BaseAddress', ctypes.c_ulonglong), ('AllocationBase', ctypes.c_ulonglong),
                            ('AllocationProtect', wt.DWORD), ('a1', wt.DWORD), ('RegionSize', ctypes.c_ulonglong),
                            ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD), ('a2', wt.DWORD)]
            addr = 0; CHUNK = 32 << 20; mbi = MBI()
            while addr < 0x7FFFFFFF0000:
                if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
                    break
                base, size = mbi.BaseAddress, mbi.RegionSize
                if mbi.State == 0x1000 and (mbi.Protect & 0xFF) in (0x01, 0x02, 0x04, 0x08, 0x20, 0x40, 0x80) and size:
                    off = 0
                    while off < size:
                        n = min(CHUNK, size - off)
                        buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
                        if k32.ReadProcessMemory(h, ctypes.c_void_p(base + off), buf, n, ctypes.byref(got)) and got.value >= 0x50:
                            data = buf.raw[:got.value]
                            self.sentinel_hits = getattr(self, 'sentinel_hits', 0)
                            a = np.frombuffer(data[:len(data) // 8 * 8], dtype=np.uint64)
                            idx = np.nonzero(a == 0xBFFC00A0)[0]
                            self.sentinel_hits += len(idx)
                            for i in idx:
                                qpos = int(i) * 8
                                p2 = qpos - 0x18          # 记录基址 = 签名 - 0x18
                                if p2 < 0 or p2 + 0x50 > len(data):
                                    continue
                                if int.from_bytes(data[p2 + 0x38:p2 + 0x3C], 'little') != 2:
                                    continue
                                txt = data[p2 + 0x40:p2 + 0x140].split(b'\x00')[0]
                                okp = False
                                for o in (0x08, 0x10, 0x20, 0x28, 0x30):
                                    v = int.from_bytes(data[p2 + o:p2 + o + 8], 'little')
                                    if 0x10000 < v < 0x7FFFFFFFFFFF:
                                        okp = True
                                        break
                                if not okp:
                                    continue
                                if not (3 <= len(txt) <= 80):
                                    continue
                                try:
                                    s = txt.decode('utf-8')
                                except UnicodeDecodeError:
                                    continue
                                if not s.isprintable():
                                    continue
                                self.records[base + off + p2] = s
                                self.seen.add(s)
                        off += n
                        time.sleep(0.001)
                nxt = base + size
                addr = nxt if nxt > addr else addr + 0x1000
        finally:
            k32.CloseHandle(h)
        log('full scan done, sentinel_hits=%d records=%d: %s' % (getattr(self, 'sentinel_hits', 0), len(self.records), list(self.records.values())[:8]))

    def thread_scan(self, ctx):
        try:
            self.full_scan(ctx)
        except Exception as e:
            log('scan error %r' % e)
        self.busy = False

    def incremental(self, ctx):
        pid = self.pid(ctx)
        if not pid or not self.records:
            return
        h = self.k32.OpenProcess(0x0410, False, pid)
        if not h:
            return
        try:
            bases = sorted(self.records.keys())
            regions = set()
            for a in bases:
                regions.add((max(0, (a & ~0xFFFFF) - 0x100000), (a & ~0xFFFFF) + 0x300000))
            for start, end in regions:
                for addr, s in self._scan_region(h, start, end):
                    if addr in self.records:
                        old = self.records[addr]
                        if s != old:
                            self.records[addr] = s
                            if s not in self.seen:
                                self.seen.add(s); self.q.put(s)
                    else:
                        self.records[addr] = s
                        if s not in self.seen:
                            self.seen.add(s); self.q.put(s)
            log('incremental records=%d queue=%d' % (len(self.records), self.q.qsize()))
        finally:
            self.k32.CloseHandle(h)

def reply_to(ctx, msg):
    if not ctx.cfg.get('_in_match', True):
        return
    reply = None
    for pat, pool in REPLIES:
        if pat.search(msg):
            reply = ctx.rnd.choice(pool)
            break
    if reply is None:
        r = ctx.rnd.random()
        short = msg.strip()[:14]
        if r < 0.25 and short:
            reply = ctx.rnd.choice(ECHO).format(m=short)
        elif r < 0.55:
            reply = ctx.rnd.choice(FALLBACK)
        else:
            try:
                from bf1_lines import gen_line
                idx = ctx.rnd.choice(list(ctx.app.name_map.keys()) or [0])
                reply = gen_line(ctx.rnd, ctx.personality(idx))
            except Exception:
                reply = ctx.rnd.choice(FALLBACK)
    log('player said %r -> reply %r' % (msg, reply))
    # 70% 概率回；延迟 3~9 秒，偶尔更久
    if ctx.rnd.random() > 0.7:
        log('skip reply (30%% chance)')
        return
    delay = ctx.rnd.uniform(3.0, 9.0)
    if ctx.rnd.random() < 0.15:
        delay = ctx.rnd.uniform(10.0, 16.0)
    _pending_replies.append({'due': time.time() + delay,
                             'name': ctx.rnd.choice(ctx.names), 'text': reply})

def on_start(ctx):
    sc = Scanner()
    ctx.cfg['_pc_scanner'] = sc
    try:
        ctx.subscribe('player_input', lambda text: reply_to(ctx, text))
    except Exception:
        pass
    sc.busy = True
    threading.Thread(target=sc.thread_scan, args=(ctx,), daemon=True).start()

def on_tick(ctx):
    now = time.time()
    if _pending_replies:
        keep = []
        for item in _pending_replies:
            if item['due'] <= now:
                ctx.say(item['name'], item['text'], 'team')
            else:
                keep.append(item)
        _pending_replies[:] = keep
    sc = ctx.cfg.get('_pc_scanner')
    if not sc:
        return
    now = time.time()
    # 全扫描未完成则等待
    if sc.busy:
        return
    if now - getattr(sc, 'poll_t', 0) < 2.0:
        return
    sc.poll_t = now
    # 每 5 秒增量扫描
    if now - sc.scan_t > 5.0 and sc.records:
        sc.scan_t = now
        try:
            sc.incremental(ctx)
        except Exception as e:
            log('incr error %r' % e)
    # 处理回复
    while True:
        try:
            msg = sc.q.get_nowait()
        except queue.Empty:
            break
        reply_to(ctx, msg)
