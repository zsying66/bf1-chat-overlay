# -*- coding: utf-8 -*-
"""国旗颜色识别（不隐藏窗口、不干扰游戏）"""
import ctypes, ctypes.wintypes as wt, time, os

PLUGIN = {'name': 'flag_faction'}
u32 = ctypes.WinDLL('user32', use_last_error=True)
u32.FindWindowW.restype = wt.HWND
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
_state = {'t': 0.0, 'log_t': 0.0}

def _cap():
    hwnd = u32.FindWindowW(None, 'Battlefield™ 1')
    if not hwnd or u32.GetForegroundWindow() != hwnd:
        return None
    r = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r))
    from PIL import ImageGrab
    try:
        return ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom))
    except Exception:
        return None

def _ratios(im):
    im = im.convert('RGB'); px = im.load(); w, h = im.size
    c = {'r': 0, 'g': 0, 'b': 0, 'w': 0, 'k': 0, 'y': 0}
    lb = lt = 0
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]; mx, mn = max(r, g, b), min(r, g, b)
            if mx < 50: c['k'] += 1
            elif mn > 195: c['w'] += 1
            elif r > 105 and r > g + 35 and r > b + 35:
                if g > 90 and b < 95: c['y'] += 1
                else: c['r'] += 1
            elif g > 85 and g > r + 25 and g > b + 25: c['g'] += 1
            elif b > 95 and b > r + 30 and b > g + 20: c['b'] += 1
            if x < w * 0.3:
                lt += 1
                if b > 95 and b > r + 30 and b > g + 20: lb += 1
    tot = max(w * h, 1)
    rt = {k: v * 100.0 / tot for k, v in c.items()}
    rt['left_blue'] = lb * 100.0 / max(lt, 1)
    return rt

def _guess(rt):
    r, g, b, w, k, y = rt['r'], rt['g'], rt['b'], rt['w'], rt['k'], rt['y']
    if b > 50 and r < 10 and k < 5 and y < 2:
        return None
    if g > 4 and r > 15: return '義軍'
    if y > 2.5 and r > 20 and b < 12: return '奧匈'
    if k > 14 and b < 8 and r > 8: return '德軍'
    if b > 15 and r > 25 and w > 12:
        return '法軍' if rt['left_blue'] > 40 else '英軍'
    if r > 25 and b < 6 and w > 8: return '鄂圖曼'
    if w > 30 and b < 10 and r > 5: return '俄軍'
    return None

def on_tick(ctx):
    now = time.time()
    if now - _state['t'] < 6.0:
        return
    _state['t'] = now
    img = _cap()
    if img is None:
        return
    w, h = img.size
    sx, sy = w / 1920.0, h / 1080.0
    imgr = img.convert('RGB'); px = imgr.load()
    y0, y1 = int(20*sy), int(60*sy)
    bmin, bmax, rmin, rmax = 10**9, -1, 10**9, -1
    for yy in range(y0, y1, 2):
        for xx in range(int(600*sx), int(1400*sx), 2):
            rr, gg, bb = px[xx, yy]
            if bb > 120 and bb > rr + 40 and bb > gg + 20:
                bmin = min(bmin, xx); bmax = max(bmax, xx)
            elif rr > 120 and rr > bb + 40 and rr > gg + 40:
                rmin = min(rmin, xx); rmax = max(rmax, xx)
    cands = []
    if bmin < 10**8:
        cands.append(('left', (max(0, bmin - 46), y0, max(1, bmin - 4), y1)))
    if rmax > 0:
        cands.append(('right', (rmax + 4, y0, rmax + 46, y1)))
    cands.append(('deploy', (int(100*sx), int(45*sy), int(160*sx), int(90*sy))))
    best = None
    info = []
    bars = {}
    for name, box in cands:
        rt = _ratios(img.crop(box))
        f = _guess(rt)
        info.append('%s=%s r%.0f g%.0f b%.0f w%.0f k%.0f y%.0f lb%.0f' % (
            name, f, rt['r'], rt['g'], rt['b'], rt['w'], rt['k'], rt['y'], rt['left_blue']))
        if f:
            bars[name] = f
            if not best:
                best = f
    if 'left' in bars:
        ctx.cfg['_bar_left'] = bars['left']
    if 'right' in bars:
        ctx.cfg['_bar_right'] = bars['right']
    if best:
        ctx.cfg['_icon_faction'] = best
    if now - _state['log_t'] > 15:
        _state['log_t'] = now
        try:
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            with open(os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as fh:
                fh.write(time.strftime('[%H:%M:%S] ') + 'flag_faction: ' + ' | '.join(info) + '\n')
        except Exception:
            pass