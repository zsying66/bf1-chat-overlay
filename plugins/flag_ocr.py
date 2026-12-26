# -*- coding: utf-8 -*-
"""旗点播报 OCR：读游戏底部中央的占领/丢失播报，转成聊天"""
import ctypes, ctypes.wintypes as wt, threading, time, os, re, asyncio

PLUGIN = {'name': 'flag_ocr'}
_ctx = {'c': None}
_state = {'last': 0.0}
u32 = ctypes.WinDLL('user32', use_last_error=True)
g32 = ctypes.WinDLL('gdi32', use_last_error=True)
u32.FindWindowW.restype = wt.HWND
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
u32.PrintWindow.argtypes = [wt.HWND, wt.HDC, wt.UINT]

def _grab(path):
    import game_capture
    img = game_capture.grab_game_image()
    if img is None:
        return False
    w, h = img.size
    # 底部中央区域
    crop = img.crop((int(w*0.25), int(h*0.68), int(w*0.75), int(h*0.86)))
    crop.save(path)
    return True

async def _ocr_loop():
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.graphics.imaging import BitmapDecoder
    from winsdk.windows.storage import StorageFile
    from winsdk.windows.globalization import Language
    engine = OcrEngine.try_create_from_language(Language('zh-Hans')) or OcrEngine.try_create_from_user_profile_languages()
    tmp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'flag_ocr.png')
    while True:
        try:
            if _grab(tmp):
                f = await StorageFile.get_file_from_path_async(tmp)
                s = await f.open_read_async()
                d = await BitmapDecoder.create_async(s)
                bmp = await d.get_software_bitmap_async()
                res = await engine.recognize_async(bmp)
                text = res.text
                ctx = _ctx['c']
                if ctx is not None and text:
                    now = time.time()
                    if now - _state['last'] > 6:
                        m = re.search(r'(失去了|拿下了|佔領了)\s*([A-E])', text)
                        if m:
                            _state['last'] = now
                            act, flag = m.group(1), m.group(2)
                            ids = list(ctx.app.name_map.keys()) or [0]
                            i = ctx.rnd.choice(ids)
                            if act == '失去了':
                                line = ctx.rnd.choice(['%s 點丟了' % flag, '快回 %s' % flag, '%s 沒了' % flag])
                            else:
                                line = ctx.rnd.choice(['%s 拿下了' % flag, '好 %s' % flag, '壓 %s' % flag])
                            ctx.say(ctx.name_of(i), line, 'team')
        except Exception:
            pass
        await asyncio.sleep(4.0)

def _thread():
    try:
        asyncio.run(_ocr_loop())
    except Exception:
        pass

def on_start(ctx):
    _ctx['c'] = ctx
    t = threading.Thread(target=_thread, daemon=True)
    t.start()
