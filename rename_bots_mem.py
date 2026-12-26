# -*- coding: utf-8 -*-
"""修改局内 bot 名（内存写入，实验功能）。
用法：
  python rename_bots_mem.py scan               # 扫描游戏进程里所有 BF1Bot_XX 字符串
  python rename_bots_mem.py rename 名字1 名字2 ...   # 按编号 01.. 替换（ASCII，等长覆盖）

原理：BF1Bot_NN 的呼号在游戏内存里是普通字符串，显示时直接用这块缓冲区。
      只要把同名缓冲区覆盖成新名字即可（只改字符串，不动逻辑）。
注意：
  - 只在离线模式自用；游戏重启后失效，需重新执行；
  - 新名字默认截断/补齐到原字符串长度，过长的名字会被截；
  - 写入失败或名字太长会导致显示异常，建议先 scan 再试。
"""
import ctypes, ctypes.wintypes as wt, json, re, sys, os, time

PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
PROCESS_VM_OPERATION = 0x0008
PROCESS_QUERY_INFORMATION = 0x0400

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.OpenProcess.restype = wt.HANDLE
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.CloseHandle.argtypes = [wt.HANDLE]
k32.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
psapi = ctypes.WinDLL('psapi', use_last_error=True)
psapi.EnumProcesses.argtypes = [ctypes.POINTER(wt.DWORD), wt.DWORD, ctypes.POINTER(wt.DWORD)]
psapi.EnumProcesses.restype = wt.BOOL


class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wt.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]


def enum_pids():
    arr = (wt.DWORD * 4096)()
    need = wt.DWORD()
    psapi.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(need))
    return list(arr[:need.value // 4])


def image_name(pid):
    h = k32.OpenProcess(PROCESS_QUERY_INFORMATION, False, pid)
    if not h:
        return None
    try:
        buf = ctypes.create_unicode_buffer(512)
        n = wt.DWORD(512)
        k32.QueryFullProcessImageNameW = k32.QueryFullProcessImageNameW
        if ctypes.windll.kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
            return buf.value
    finally:
        k32.CloseHandle(h)
    return None


def find_game_pid():
    names = ('bf1_no_drm.exe', 'BF1OFFLINE.exe', 'bf1.exe', 'BF1.exe')
    for pid in enum_pids():
        img = image_name(pid)
        if img and os.path.basename(img).lower() in [n.lower() for n in names]:
            return pid, img
    return None, None


def scan_memory(pid, pattern=b'BF1Bot_'):
    h = k32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, pid)
    if not h:
        raise OSError('cannot open process %d (err %d)' % (pid, ctypes.get_last_error()))
    hits = []
    addr = 0
    mbi = MEMORY_BASIC_INFORMATION()
    MAX = 0x7FFFFFFF0000
    scanned = 0
    CHUNK = 4 * 1024 * 1024
    while addr < MAX:
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base = mbi.BaseAddress or 0
        size = mbi.RegionSize or 0
        readable = (mbi.State == 0x1000) and (mbi.Protect & 0xFF) in (0x02, 0x04, 0x08, 0x20, 0x40, 0x80)
        if readable and size:
            off = 0
            while off < size:
                n = min(CHUNK, size - off)
                buf = ctypes.create_string_buffer(n)
                got = ctypes.c_size_t(0)
                if k32.ReadProcessMemory(h, ctypes.c_void_p(base + off), buf, n, ctypes.byref(got)) and got.value:
                    data = buf.raw[:got.value]
                    scanned += len(data)
                    for pat, enc in ((pattern, 'ascii'), (pattern.decode('ascii').encode('utf-16-le'), 'utf16')):
                        st = 0
                        while True:
                            i = data.find(pat, st)
                            if i < 0:
                                break
                            j = i
                            if enc == 'ascii':
                                while j < len(data) and 32 <= data[j] < 127 and j - i < 24:
                                    j += 1
                                s = data[i:j].decode('ascii', 'ignore')
                            else:
                                s = data[i:i + 24].decode('utf-16le', 'ignore').split('\x00')[0]
                            if re.match(r'^BF1Bot_\d{1,3}', s):
                                hits.append((base + off + i, s))
                            st = i + 1
                off += n
        addr = base + (size or 0x1000)
    k32.CloseHandle(h)
    print('scanned %.1f MB, hits=%d' % (scanned / 1048576.0, len(hits)))
    return hits


def write_name(pid, addr, new_name):
    h = k32.OpenProcess(PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_VM_OPERATION | PROCESS_QUERY_INFORMATION, False, pid)
    if not h:
        raise OSError('cannot open process for write')
    try:
        # read old name to know buffer length
        buf = ctypes.create_string_buffer(64)
        got = ctypes.c_size_t(0)
        k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, 64, ctypes.byref(got))
        old = buf.raw[:got.value].split(b'\x00')[0].decode('ascii', 'ignore')
        ln = len(old)
        b = new_name.encode('utf-8')[:ln]
        while b:
            try:
                s2 = b.decode('utf-8'); break
            except Exception:
                b = b[:-1]
        raw = b + b' ' * (ln - len(b))
        ok = k32.WriteProcessMemory(h, ctypes.c_void_p(addr), raw, ln, None)
        return ok, old, raw.decode()
    finally:
        k32.CloseHandle(h)


def main():
    args = sys.argv[1:]
    pid, img = find_game_pid()
    if not pid:
        print('找不到游戏进程 (bf1_no_drm.exe / BF1OFFLINE.exe)')
        return 2
    print('进程: pid=%d exe=%s' % (pid, img))
    hits = scan_memory(pid)
    print('找到 %d 处 BF1Bot_ 字符串' % len(hits))
    uniq = {}
    for a, s in hits:
        uniq.setdefault(s, []).append(a)
    for s in sorted(uniq)[:15]:
        print('  %-12s x%d @ %s' % (s, len(uniq[s]), ', '.join(hex(x) for x in uniq[s][:3])))
    if args and args[0] == 'rename':
        names = args[1:]
        if not names:
            print('需要提供新名字列表')
            return 3
        okc = 0
        for idx, (a, s) in enumerate(hits):
            m = re.search(r'(\d+)$', s)
            n = int(m.group(1)) if m else idx + 1
            new = names[(n - 1) % len(names)] if n >= 1 else names[0]
            ok, old, used = write_name(pid, a, new)
            if ok:
                okc += 1
        print('已写入 %d/%d 处' % (okc, len(hits)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
