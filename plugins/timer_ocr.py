# -*- coding: utf-8 -*-
"""计时器 OCR：读顶部中央 MM:SS，存 cfg['_time_left']"""
import ctypes, ctypes.wintypes as wt, threading, time, os, re, asyncio

PLUGIN = {'name': 'timer_ocr'}
_ctx = {'c': None}
u32 = ctypes.WinDLL('user32', use_last_error=True)
g32 = ctypes.WinDLL('gdi32', use_last_error=True)
u32.FindWindowW.restype = wt.HWND
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
u32.PrintWindow.argtypes = [wt.HWND, wt.HDC, wt.UINT]

def _grab(path):
    from PIL import ImageOps
    import game_capture
    img = game_capture.grab_game_image()
    if img is None:
        return False
    w, h = img.size
    img = img.convert('L')
    crop = img.crop((int(w*0.455), int(h*0.018), int(w*0.565), int(h*0.055)))
    crop = ImageOps.invert(crop.point(lambda v: 255 if v > 170 else 0))
    crop = crop.resize((crop.width*3, crop.height*3), Image.LANCZOS)
    crop.save(path)
    return True

async def _loop():
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.graphics.imaging import BitmapDecoder
    from winsdk.windows.storage import StorageFile
    from winsdk.windows.globalization import Language
    engine = OcrEngine.try_create_from_language(Language('en-US')) or OcrEngine.try_create_from_user_profile_languages()
    tmp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'timer_ocr.png')
    while True:
        try:
            if _grab(tmp):
                f = await StorageFile.get_file_from_path_async(tmp)
                s = await f.open_read_async()
                d = await BitmapDecoder.create_async(s)
                bmp = await d.get_software_bitmap_async()
                res = await engine.recognize_async(bmp)
                text = (res.text or '').replace(' ', '')
                m = re.search(r'(\d{1,2}):(\d{2})', text)
                ctx = _ctx['c']
                if ctx is not None and m:
                    val = int(m.group(1))*60 + int(m.group(2))
                    if ctx.cfg.get('_time_elapsed') != val:
                        ctx.cfg['_time_elapsed'] = val
                        ctx.cfg['_timer_ts'] = time.time()
                        try:
                            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                            with open(os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as f:
                                f.write(time.strftime('[%H:%M:%S] ') + 'timer_ocr: %d (%r)\n' % (val, text))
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
