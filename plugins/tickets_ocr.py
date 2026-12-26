# -*- coding: utf-8 -*-
"""营兵力 OCR：读顶部「II 150」的兵力数字，存 cfg['_battalion_tickets']"""
import ctypes, ctypes.wintypes as wt, threading, time, os, re, asyncio

PLUGIN = {'name': 'tickets_ocr'}
_ctx = {'c': None}
u32 = ctypes.WinDLL('user32', use_last_error=True)
g32 = ctypes.WinDLL('gdi32', use_last_error=True)
u32.FindWindowW.restype = wt.HWND
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
u32.PrintWindow.argtypes = [wt.HWND, wt.HDC, wt.UINT]

def _grab(path):
    # PrintWindow 对 Direct3D 游戏窗口返回全黑图；改用 DPI 感知的桌面截屏。
    from PIL import Image
    import game_capture
    img = game_capture.grab_game_image()
    if img is None:
        return False
    w, h = img.size
    crop = img.crop((int(w*0.40), int(h*0.015), int(w*0.55), int(h*0.052)))
    crop = crop.resize((crop.width*3, crop.height*3), Image.LANCZOS)
    crop.save(path)
    return True

_state = {}

async def _loop():
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.graphics.imaging import BitmapDecoder
    from winsdk.windows.storage import StorageFile
    from winsdk.windows.globalization import Language
    engine = OcrEngine.try_create_from_language(Language('en-US')) or OcrEngine.try_create_from_user_profile_languages()
    tmp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tickets_ocr.png')
    while True:
        try:
            if _grab(tmp):
                f = await StorageFile.get_file_from_path_async(tmp)
                s = await f.open_read_async()
                d = await BitmapDecoder.create_async(s)
                bmp = await d.get_software_bitmap_async()
                res = await engine.recognize_async(bmp)
                text = (res.text or '').replace(' ', '')
                try:
                    if time.time() - _state.get('log_t', 0) > 10:
                        _state['log_t'] = time.time()
                        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                        with open(os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as fh:
                            fh.write(time.strftime('[%H:%M:%S] ') + 'tk_text: %r\n' % text)
                except Exception:
                    pass
                nums = re.findall(r'\d{1,4}', text)
                ctx = _ctx['c']
                if ctx is not None and nums:
                    v = int(nums[0])
                    prev = ctx.cfg.get('_battalion_tickets')
                    if isinstance(prev, int):
                        if v < 5 and prev > 15:
                            continue
                        if abs(v - prev) > 60 and v not in (150, 100):
                            continue
                    ctx.cfg['_tickets_ts'] = time.time()
                    if ctx.cfg.get('_battalion_tickets') != v:
                        ctx.cfg['_battalion_tickets'] = v
                        try:
                            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                            with open(os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as f:
                                f.write(time.strftime('[%H:%M:%S] ') + 'tickets_ocr: %d (%r)\n' % (v, text))
                        except Exception:
                            pass
        except Exception:
            pass
        await asyncio.sleep(1.0)

def _thread():
    try:
        asyncio.run(_loop())
    except Exception:
        pass

def on_start(ctx):
    _ctx['c'] = ctx
    threading.Thread(target=_thread, daemon=True).start()
