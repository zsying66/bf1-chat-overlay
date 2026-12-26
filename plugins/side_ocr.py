# -*- coding: utf-8 -*-
"""阵营 OCR：读左上角「進攻方 / 防守方」和剩余营数"""
import ctypes, ctypes.wintypes as wt, threading, time, os, re, asyncio

PLUGIN = {'name': 'side_ocr'}
_ctx = {'c': None}
_state = {}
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
    from PIL import Image, ImageGrab, ImageOps
    r = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r))
    img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom))
    crop = img.crop((120, 35, 470, 125))
    crop = crop.resize((crop.width*4, crop.height*4), Image.LANCZOS)
    crop.save(path)
    try:
        cc = img.crop((int(w*0.40), 60, int(w*0.62), 100)).convert('L')
        cc = ImageOps.invert(cc.point(lambda v: 255 if v > 165 else 0))
        cc = cc.resize((cc.width*3, cc.height*3), Image.LANCZOS)
        cc.save(path.replace('.png', '_c.png'))
    except Exception:
        pass
    return True

def _match_nation(text):
    if not text:
        return None
    if '大利' in text or '意大利' in text:
        return '義軍'
    if '意志' in text or '德' in text:
        return '德軍'
    if '帝國' in text and '意' in text and '大利' not in text:
        return '德軍'
    if '匈' in text or '奧' in text:
        return '奧匈'
    if '法蘭' in text or '法國' in text:
        return '法軍'
    if '美利' in text or '合眾' in text or '美國' in text:
        return '美軍'
    if '鄂圖' in text or '土耳其' in text:
        return '鄂圖曼'
    if '大英' in text or '英國' in text or '英' in text:
        return '英軍'
    if '俄羅斯' in text or '俄' in text:
        return '俄軍'
    if '蘇' in text or '紅軍' in text:
        return '紅軍'
    if '塞爾' in text:
        return '塞軍'
    if '保加利' in text:
        return '保軍'
    return None

def _bar_side(img):
    """按顶部兵力条颜色判断攻防：蓝=进攻，红=防守"""
    try:
        from PIL import Image
        im = img.convert('RGB')
        w, h = im.size
        box = (int(w*0.38), int(h*0.02), int(w*0.62), int(h*0.075))
        bar = im.crop(box)
        px = bar.load()
        bw, bh = bar.size
        blue = red = 0
        for y in range(0, bh, 2):
            for x in range(0, bw, 2):
                r, g, b = px[x, y]
                if b > 110 and b > r + 45 and b > g + 25:
                    blue += 1
                elif r > 110 and r > b + 45 and r > g + 45:
                    red += 1
        if blue > 80 and blue > red * 1.4:
            return 'atk'
        if red > 80 and red > blue * 1.4:
            return 'def'
    except Exception:
        pass
    return None

async def _loop():
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.graphics.imaging import BitmapDecoder
    from winsdk.windows.storage import StorageFile
    from winsdk.windows.globalization import Language
    engine = OcrEngine.try_create_from_language(Language('zh-Hans')) or OcrEngine.try_create_from_user_profile_languages()
    tmp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'side_ocr.png')
    while True:
        try:
            if _grab(tmp):
                f = await StorageFile.get_file_from_path_async(tmp)
                s = await f.open_read_async()
                d = await BitmapDecoder.create_async(s)
                bmp = await d.get_software_bitmap_async()
                res = await engine.recognize_async(bmp)
                text = (res.text or '').replace(' ', '')
                ctxt = ''
                try:
                    cp = tmp.replace('.png', '_c.png')
                    if os.path.exists(cp):
                        cf = await StorageFile.get_file_from_path_async(cp)
                        cs = await cf.open_read_async()
                        cd = await BitmapDecoder.create_async(cs)
                        cb = await cd.get_software_bitmap_async()
                        cres = await engine.recognize_async(cb)
                        ctxt = (cres.text or '').replace(' ', '')
                except Exception:
                    ctxt = ''
                if any(k in ctxt for k in ('攻下', '清除', '推進', '奪取', '進攻')):
                    _state['center_side'] = 'atk'
                elif any(k in ctxt for k in ('防守', '守住', '防禦', '堅守')):
                    _state['center_side'] = 'def'
                ctx = _ctx['c']
                try:
                    if time.time() - _state.get('log_t', 0) > 5:
                        _state['log_t'] = time.time()
                        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                        with open(os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as fh:
                            fh.write(time.strftime('[%H:%M:%S] ') + 'side_text: %r center=%r\n' % (text, ctxt))
                except Exception:
                    pass
                if ctx is not None and text:
                    side = None
                    if '進攻方' in text or '进攻方' in text or '攻下' in text or '進攻' in text:
                        side = 'atk'
                    elif '防守方' in text or '防守' in text or '守住' in text:
                        side = 'def'
                    junk = any(k in text for k in ('指揮', '座標', '報告', '請求', '士兵', '上等兵',
                                                   '列兵', '下士', '中士', '上尉', '中尉', '連隊',
                                                   '司令部', '統帥部', '·', '：', ':', '，', '。'))
                    _m = None if junk else _match_nation(text)
                    if _m:
                        if _state.get('cand') == _m:
                            _state['cand_hits'] = _state.get('cand_hits', 0) + 1
                        else:
                            _state['cand'] = _m
                            _state['cand_hits'] = 1
                    if _m and _state.get('cand_hits', 0) >= 2 and ctx.cfg.get('_faction') != _m:
                        ctx.cfg['_faction'] = _m
                        try:
                            root3 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                            with open(os.path.join(root3, 'faction.txt'), 'w', encoding='utf-8') as fh3:
                                fh3.write(_m)
                            with open(os.path.join(root3, 'overlay.log'), 'a', encoding='utf-8') as fh3:
                                fh3.write(time.strftime('[%H:%M:%S] ') + 'faction_ocr: %s (%r)\n' % (_m, text))
                        except Exception:
                            pass
                    if side is None and _state.get('center_side'):
                        side = _state['center_side']
                    if side is None:
                        # 颜色兜底：顶部兵力条偏红=防守，偏蓝=进攻
                        try:
                            from PIL import ImageGrab
                            r2 = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r2))
                            bar = ImageGrab.grab(bbox=(r2.left, r2.top, r2.right, r2.top+90)).convert('RGB')
                            bw, bh = bar.size
                            rb = bl = 0
                            px = bar.load()
                            for yy in range(20, min(80, bh), 2):
                                for xx in range(int(bw*0.36), int(bw*0.52), 3):
                                    rr, gg, bb2 = px[xx, yy]
                                    if rr > bb2 + 40 and rr > 90:
                                        rb += 1
                                    elif bb2 > rr + 40 and bb2 > 90:
                                        bl += 1
                            if rb > bl * 1.5 and rb > 40:
                                side = 'def'
                            elif bl > rb * 1.5 and bl > 40:
                                side = 'atk'
                        except Exception:
                            pass
                    if side and time.time() - float(ctx.cfg.get('_side_ts') or 0) < 15:
                        side = None
                    if False and side and ctx.cfg.get('_side') != side:
                        ctx.cfg['_side'] = side
                        try:
                            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                            with open(os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as f:
                                f.write(time.strftime('[%H:%M:%S] ') + 'side_ocr: %s (%r)\n' % (side, text))
                        except Exception:
                            pass
                    m = re.search(r'營數(\d+)', text) or re.search(r'营数(\d+)', text)
                    if m:
                        ctx.cfg['_battalions'] = int(m.group(1))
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