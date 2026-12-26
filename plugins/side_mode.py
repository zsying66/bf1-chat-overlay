# -*- coding: utf-8 -*-
"""攻防识别：优先读中央提示文字（防守該區域 / 攻下該區域），颜色仅作兜底"""
import ctypes, ctypes.wintypes as wt, os, re, threading, time

PLUGIN = {'name': 'side_mode'}
u32 = ctypes.WinDLL('user32', use_last_error=True)
u32.FindWindowW.restype = wt.HWND
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]

_ctx = {'c': None}
_state = {'t': 0.0, 'saved': 0.0}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CENTER_PNG = os.path.join(ROOT, 'side_center.png')


def _cap():
    hwnd = u32.FindWindowW(None, 'Battlefield™ 1')
    if not hwnd:
        return None
    from PIL import ImageGrab
    r = wt.RECT()
    u32.GetWindowRect(hwnd, ctypes.byref(r))
    if r.right - r.left < 800:
        return None
    try:
        return ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom)).convert('RGB')
    except Exception:
        return None


def _color_side(im):
    w, h = im.size
    bar = im.crop((int(w * 0.36), int(h * 0.015), int(w * 0.64), int(h * 0.08)))
    px = bar.load()
    bw, bh = bar.size
    blue = red = 0
    for y in range(0, bh, 3):
        for x in range(0, bw, 3):
            r, g, b = px[x, y]
            if b > 110 and b > r + 45 and b > g + 25:
                blue += 1
            elif r > 110 and r > b + 45 and r > g + 45:
                red += 1
    if blue > 60 and blue > red * 2.0:
        return 'atk'
    if red > 60 and red > blue * 2.0:
        return 'def'
    return None


def _apply(side, ctx, src):
    if not side or ctx is None:
        return
    if ctx.cfg.get('force_side'):
        return
    # 稳定性：连续两次同向才改，且两次改动至少间隔 25 秒
    if _state.get('cand') == side:
        _state['hits'] = _state.get('hits', 0) + 1
    else:
        _state['cand'] = side
        _state['hits'] = 1
    cur = ctx.cfg.get('_side')
    if side == cur:
        return
    if _state['hits'] < 2:
        return
    # 连续两次命中后尽快接受真实换边；不要用几十秒冷却把旧攻守角色留在屏幕上。
    if time.time() - float(ctx.cfg.get('_side_ts') or 0) < 5:
        return
    ctx.cfg['_side'] = side
    ctx.cfg['_side_src'] = src
    ctx.cfg['_side_ts'] = time.time()
    try:
        import os as _os
        root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
        with open(_os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as f:
            f.write(time.strftime('[%H:%M:%S] ') + 'side_change: %s (%s)\n' % (side, src))
    except Exception:
        pass


def _loop():
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.graphics.imaging import BitmapDecoder
    from winsdk.windows.storage import StorageFile
    from winsdk.windows.globalization import Language
    # 本机 OCR 只有 en-US / zh-Hans-CN；zh-Hant 会返回 None，随后每帧
    # recognize_async 静默失败，攻守方永远识别不出来。逐个尝试可用语言。
    eng = None
    for tag in ('zh-Hans-CN', 'zh-Hans', 'zh-Hant', 'en-US'):
        try:
            eng = OcrEngine.try_create_from_language(Language(tag))
        except Exception:
            eng = None
        if eng is not None:
            break
    if eng is None:
        return
    import asyncio

    async def ocr_file(path):
        sf = await StorageFile.get_file_from_path_async(path)
        s = await sf.open_read_async()
        d = await BitmapDecoder.create_async(s)
        b = await d.get_software_bitmap_async()
        r = await eng.recognize_async(b)
        return ''.join((r.text or '').split())

    while True:
        time.sleep(2.7)
        try:
            im = _cap()
            if im is None:
                continue
            ctx = _ctx['c']
            w, h = im.size
            # 战斗中左上角「進攻方/防守方」基地信息会消失，并被游戏原生聊天
            # 占用。改读顶部中央的大号目标指令：「攻擊各個目標」/「防守各個目標」。
            center = im.crop((int(w * 0.34), int(h * 0.02), int(w * 0.66), int(h * 0.16)))
            center = center.resize((center.width * 3, center.height * 3))
            center.save(CENTER_PNG)
            try:
                center_txt = asyncio.run(ocr_file(CENTER_PNG))
            except Exception:
                center_txt = ''
            side = None
            if any(k in center_txt for k in ('防守各個', '防守各个', '防守目標', '防守目标', '防守該', '防守该', '防禦', '防御', '守住', '保衛', '保卫')):
                side = 'def'
            elif any(k in center_txt for k in ('攻擊各個', '攻击各个', '攻擊目標', '攻击目标', '攻下', '攻佔', '攻占', '進攻', '进攻')):
                side = 'atk'
            left_txt = ''
            if side is None:
                left = im.crop((int(w * 0.04), int(h * 0.025), int(w * 0.30), int(h * 0.095)))
                left = left.resize((left.width * 4, left.height * 4))
                left_png = os.path.join(ROOT, 'side_left.png')
                left.save(left_png)
                try:
                    left_txt = asyncio.run(ocr_file(left_png))
                except Exception:
                    left_txt = ''
                # 部署界面左上角的明确身份（繁体/简体）
                if '防守方' in left_txt:
                    side = 'def'
                elif '進攻方' in left_txt or '进攻方' in left_txt:
                    side = 'atk'
            try:
                with open(os.path.join(ROOT, 'side_debug.txt'), 'w', encoding='utf-8') as f:
                    f.write(time.strftime('%H:%M:%S') + ' center=' + center_txt + ' | left=' + left_txt + ' | side=' + str(side) + '\n')
            except Exception:
                pass
            if side:
                # 先应用并确认角色，再刷新心跳。候选新方向只命中一次时不能
                # 用旧 _side 续命，否则换边/切界面瞬间仍会按旧角色说话。
                try:
                    ctx = _ctx['c']
                    if ctx is not None:
                        _apply(side, ctx, 'text:%s' % (center_txt or left_txt)[:16])
                        cur = ctx.cfg.get('force_side') or ctx.cfg.get('_side')
                        if cur == side or ctx.cfg.get('force_side'):
                            ctx.cfg['_side_seen'] = time.time()
                            ctx.cfg['_side_text'] = (center_txt or left_txt)[:24]
                        elif cur:
                            # 画面已经明确显示相反身份，但还需第二次确认：
                            # 立刻让对话暂停，绝不能继续用旧攻守身份发言。
                            ctx.cfg['_side_seen'] = 0
                except Exception:
                    pass

        except Exception:
            pass


def on_start(ctx):
    _ctx['c'] = ctx
    t = threading.Thread(target=_loop, daemon=True)
    t.start()
