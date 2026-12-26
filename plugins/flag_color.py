# -*- coding: utf-8 -*-
"""旗点颜色识别：从顶部旗点条读取 A~F 的归属（蓝=我方 红=敌方 白=中立）"""
import ctypes, ctypes.wintypes as wt, time

PLUGIN = {'name': 'flag_color'}
_state = {'t': 0.0, 'flags': None}
u32 = ctypes.WinDLL('user32', use_last_error=True)
g32 = ctypes.WinDLL('gdi32', use_last_error=True)
u32.FindWindowW.restype = wt.HWND
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
u32.PrintWindow.argtypes = [wt.HWND, wt.HDC, wt.UINT]

def _grab(w_expected=1920):
    # PrintWindow 对 Direct3D 返回全黑；从桌面截屏取顶部 120 行的 BGRA 数据。
    import game_capture
    img = game_capture.grab_game_image()
    if img is None:
        return None, 0
    w, h = img.size
    top = img.crop((0, 0, w, min(120, h))).convert('RGBA')
    return top.tobytes('raw', 'BGRA'), w

def on_tick(ctx):
    now = time.time()
    if now - _state['t'] < 3.0:
        return
    _state['t'] = now
    raw, w = _grab()
    if not raw:
        return
    # 动态检测旗点图标：扫描顶部条，按颜色簇确定数量与归属（兼容行动模式 3~7 个点）
    sx = w / 1920.0
    y0, y1 = 50, 96
    colored = []  # (x, code)
    for x in range(int(600*sx), int(1300*sx), 2):
        for y in range(y0, y1, 2):
            if x < 0 or x >= w:
                continue
            j = (y*w + x)*4
            b, g, r = raw[j], raw[j+1], raw[j+2]
            sat = max(r, g, b) - min(r, g, b)
            if sat < 45:
                continue
            if b > r + 30 and b > 70:
                colored.append((x, 1))
                break
            if r > b + 30 and r > 70:
                colored.append((x, 2))
                break
    flags = []
    if colored:
        groups = []
        cur = [colored[0]]
        for x, code in colored[1:]:
            if x - cur[-1][0] <= 10:
                cur.append((x, code))
            else:
                groups.append(cur); cur = [(x, code)]
        groups.append(cur)
        for g in groups:
            if len(g) < 5:
                continue
            codes = [c for _, c in g]
            flags.append(1 if codes.count(1) >= codes.count(2) else 2)
        if len(flags) > 7:
            flags = flags[:7]
    # 少于 3 个时保留旧值，避免误判
    if len(flags) < 3 and _state.get('flags'):
        flags = _state['flags']
    old = _state['flags']
    cand = _state.get('cand', [])
    if cand == flags:
        _state['stable'] = _state.get('stable', 0) + 1
    else:
        _state['cand'] = flags
        _state['stable'] = 0
    if _state.get('stable', 0) >= 1:
        _state['flags'] = flags
    ctx.cfg['_flags'] = _state.get('flags') or flags
    if len(flags) >= 2:
        ctx.cfg['_n_flags'] = len(flags)
    if old != flags:
        try:
            import os
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            with open(os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as f:
                f.write(time.strftime('[%H:%M:%S] ') + 'flags: %r\n' % flags)
        except Exception:
            pass
