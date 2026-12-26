# -*- coding: utf-8 -*-
"""读取游戏内聊天（OCR），让覆盖层 bot 接话/回怼。
只读屏幕，不往游戏里输入任何东西；没有游戏聊天区域时自动跳过。"""
import ctypes, ctypes.wintypes as wt, os, re, threading, time

PLUGIN = {'name': 'game_chat_ocr'}
u32 = ctypes.WinDLL('user32', use_last_error=True)
u32.FindWindowW.restype = wt.HWND
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
_ctx = {'c': None}
_state = {'seen': [], 'last': 0.0, 'png': 0.0}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REPLY_TRIGGERS = [
    (('空爆', 'kb', 'kong bao'), ['空爆禁了', '又在打空爆', '檢舉了']),
    (('輪椅', '司馬光', 'smg'), ['輪椅槍別叫', '司馬光罷了', '你也用啊']),
    (('湯哥', 'annihilator'), ['湯哥貼臉', '湯哥沒子彈了吧']),
    (('劉', '劉將軍', 'liu'), ['劉將軍三連', '打劉沒牛']),
    (('外掛', '掛', 'hack', '作弊'), ['檢舉了', '錄了', '等封吧']),
    (('踢', 'kick'), ['踢不動', '房主不在', '你踢啊']),
    (('noob', '菜', '送'), ['菜就多練', '你行你上', '別送了']),
]


def _cap():
    hwnd = u32.FindWindowW(None, 'Battlefield™ 1')
    if not hwnd or u32.GetForegroundWindow() != hwnd:
        return None
    r = wt.RECT()
    u32.GetWindowRect(hwnd, ctypes.byref(r))
    if r.right - r.left < 800:
        return None
    from PIL import ImageGrab
    try:
        return ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom)).convert('RGB')
    except Exception:
        return None


def _loop():
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.graphics.imaging import BitmapDecoder
    from winsdk.windows.storage import StorageFile
    from winsdk.windows.globalization import Language
    try:
        eng = OcrEngine.try_create_from_language(Language('zh-Hant')) or OcrEngine.try_create_from_user_profile_languages()
    except Exception:
        return
    tmp = os.path.join(ROOT, 'game_chat.png')
    while True:
        time.sleep(2.0)
        ctx = _ctx['c']
        if ctx is None or not ctx.cfg.get('read_game_chat', True):
            continue
        if not ctx.cfg.get('_in_match', True):
            continue
        im = _cap()
        if im is None:
            continue
        try:
            w, h = im.size
            crop = im.crop((int(w * 0.005), int(h * 0.50), int(w * 0.36), int(h * 0.74)))
            crop = crop.resize((int(crop.width * 2), int(crop.height * 2)))
            crop.save(tmp)
            import asyncio

            async def run():
                sf = await StorageFile.get_file_from_path_async(tmp)
                s = await sf.open_read_async()
                d = await BitmapDecoder.create_async(s)
                b = await d.get_software_bitmap_async()
                return await eng.recognize_async(b)

            res = asyncio.run(run())
            text = res.text or ''
        except Exception:
            continue
        lines = [x.strip() for x in text.splitlines() if x.strip()]
        for line in lines[-8:]:
            if line in _state['seen']:
                continue
            _state['seen'].append(line)
            if len(_state['seen']) > 40:
                del _state['seen'][0]
            low = line.lower()
            for keys, replies in REPLY_TRIGGERS:
                if any(k in low or k in line for k in keys):
                    if time.time() - _state['last'] < 12:
                        break
                    _state['last'] = time.time()
                    ids = list(ctx.app.name_map.keys()) or [0]
                    idx = ctx.rnd.choice(ids)
                    ctx.say(ctx.name_of(idx), ctx.rnd.choice(replies), 'team')
                    break


def on_start(ctx):
    _ctx['c'] = ctx
    threading.Thread(target=_loop, daemon=True).start()
