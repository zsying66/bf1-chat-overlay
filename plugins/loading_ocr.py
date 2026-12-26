# -*- coding: utf-8 -*-
"""加载界面地图识别：读屏幕中央的大字地图名，作为"新对局开始"信号"""
import ctypes, ctypes.wintypes as wt, threading, time, os, asyncio

PLUGIN = {'name': 'loading_ocr'}
_ctx = {'c': None}
u32 = ctypes.WinDLL('user32', use_last_error=True)
u32.FindWindowW.restype = wt.HWND
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]

MAPS = ['格拉巴山', '蒙特格拉帕', '阿爾貢森林', '亞眠', '西奈沙漠', '蘇瓦松', '凡爾登高地',
        '法奧堡壘', '聖康坦疤痕', '尼維爾之夜', '加利西亞', '沃爾加河畔', '察里津',
        '阿爾比恩', '赫爾戈蘭灣', '索姆河', '帕斯尚爾', '卡波雷托', '阿奇巴巴', '布魯姆',
        '河口', '攻佔托爾', '托爾', '蘇伊士', '舞廳']
ALIAS = {'格拉巴山': '蒙特格拉帕'}

async def _loop():
    from PIL import Image, ImageGrab, ImageOps
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.graphics.imaging import BitmapDecoder
    from winsdk.windows.storage import StorageFile
    from winsdk.windows.globalization import Language
    engine = OcrEngine.try_create_from_language(Language('zh-Hans')) or OcrEngine.try_create_from_user_profile_languages()
    tmp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'loading_ocr.png')
    last = ''
    while True:
        try:
            hwnd = u32.FindWindowW(None, 'Battlefield™ 1')
            if hwnd:
                r = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r))
                img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom)).convert('L')
                w, h = img.size
                crop = img.crop((int(w*0.25), int(h*0.32), int(w*0.75), int(h*0.58)))
                crop = ImageOps.invert(crop.point(lambda v: 255 if v > 170 else 0))
                crop = crop.resize((crop.width*2, crop.height*2), Image.LANCZOS)
                crop.save(tmp)
                f = await StorageFile.get_file_from_path_async(tmp)
                s = await f.open_read_async()
                d = await BitmapDecoder.create_async(s)
                bmp = await d.get_software_bitmap_async()
                res = await engine.recognize_async(bmp)
                text = (res.text or '').replace(' ', '')
                ctx = _ctx['c']
                if ctx is not None and text and len(text) <= 20 and '指揮' not in text and '座標' not in text and '連' not in text:
                    for m in MAPS:
                        if m in text:
                            name = ALIAS.get(m, m)
                            if name != last or time.time() - ctx.cfg.get('_new_match_ts', 0) > 120:
                                ctx.cfg['_map'] = name
                                ctx.cfg['_new_match_ts'] = time.time()
                                ctx.cfg['_faction'] = None
                                ctx.cfg['_hq_name'] = '戰區指揮部'
                                try:
                                    root2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                                    with open(os.path.join(root2, 'map.txt'), 'w', encoding='utf-8') as fh:
                                        fh.write(name)
                                except Exception:
                                    pass
                                last = name
                                try:
                                    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                                    with open(os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as fh:
                                        fh.write(time.strftime('[%H:%M:%S] ') + 'loading_ocr: %s (text=%r)\n' % (name, text))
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