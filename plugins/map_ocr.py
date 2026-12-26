# -*- coding: utf-8 -*-
"""地图名 OCR：读右上角「亞眠 | 征服」，存到 cfg['_map']"""
import ctypes, ctypes.wintypes as wt, threading, time, os, asyncio

PLUGIN = {'name': 'map_ocr'}
_ctx = {'c': None}
u32 = ctypes.WinDLL('user32', use_last_error=True)
g32 = ctypes.WinDLL('gdi32', use_last_error=True)
u32.FindWindowW.restype = wt.HWND
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
u32.PrintWindow.argtypes = [wt.HWND, wt.HDC, wt.UINT]

def _grab(path):
    hwnd = u32.FindWindowW(None, 'Battlefield™ 1')
    if not hwnd:
        return False
    r = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right-r.left, r.bottom-r.top
    if w < 800 or h < 400:
        return False
    from PIL import ImageGrab, ImageOps
    r = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r))
    img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom)).convert('L')
    crop = img.crop((int(w-560), 30, w, 100))
    crop = ImageOps.invert(crop.point(lambda v: 255 if v > 170 else 0))
    crop = crop.resize((crop.width*3, crop.height*3), Image.LANCZOS)
    crop.save(path)
    return True

async def _loop():
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.graphics.imaging import BitmapDecoder
    from winsdk.windows.storage import StorageFile
    from winsdk.windows.globalization import Language
    engine = OcrEngine.try_create_from_language(Language('zh-Hans')) or OcrEngine.try_create_from_user_profile_languages()
    tmp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'map_ocr.png')
    while True:
        try:
            if _grab(tmp):
                f = await StorageFile.get_file_from_path_async(tmp)
                s = await f.open_read_async()
                d = await BitmapDecoder.create_async(s)
                bmp = await d.get_software_bitmap_async()
                res = await engine.recognize_async(bmp)
                text = (res.text or '').replace(' ', '')
                ctx = _ctx['c']
                if ctx is not None and text:
                    ctx.cfg['_mode'] = 'ops' if ('行動' in text or '行动' in text) else 'conquest'
                    ctx.cfg['_map_text'] = text
                    ALIAS = {'格拉巴山':'蒙特格拉帕','法歐堡':'法歐堡','法奧堡壘':'法歐堡','阿米昂':'亞眠',
                             '阿爾貢':'阿爾貢森林','斯卡爾':'聖康坦疤痕','蘇伊士':'蘇伊士','阿奇貝':'阿奇貝',
                             '沃爾加':'沃爾加河畔','舞廳':'舞廳','斷裂':'斷裂','廢墟':'廢墟','帕斯尚爾':'帕斯尚爾',
                             '卡波雷托':'卡波雷托','阿爾比恩':'阿爾比恩','赫爾戈蘭':'赫爾戈蘭灣','索姆':'索姆河'}
                    names = list(ALIAS.keys()) + ['亞眠','阿爾貢森林','蘇瓦松','凡爾登高地','西奈沙漠','蒙特格拉帕',
                             '聖康坦疤痕','加利西亞','沃爾加河畔','察里津','阿爾比恩','赫爾戈蘭灣','索姆河',
                             '帕斯尚爾','卡波雷托','布魯姆','河口']
                    for name in names:
                        if name in text:
                            name = ALIAS.get(name, name)
                            if ctx.cfg.get('_map') != name:
                                ctx.cfg['_map'] = name
                                try:
                                    root2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                                    with open(os.path.join(root2, 'map.txt'), 'w', encoding='utf-8') as fh2:
                                        fh2.write(name)
                                except Exception:
                                    pass
                                try:
                                    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                                    with open(os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as f:
                                        f.write(time.strftime('[%H:%M:%S] ') + 'map_ocr: %s (text=%r)\n' % (name, text))
                                except Exception:
                                    pass
                            break
        except Exception:
            pass
        await asyncio.sleep(0.8)

def _thread():
    try:
        asyncio.run(_loop())
    except Exception:
        pass

def on_start(ctx):
    _ctx['c'] = ctx
    threading.Thread(target=_thread, daemon=True).start()