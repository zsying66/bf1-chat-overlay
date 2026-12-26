# -*- coding: utf-8 -*-
"""自动清理 OCR 截图临时文件。
OCR 插件会把手游截图写到插件目录根下（如 side_ocr.png / game_chat.png），
它们每次覆盖同名文件，但退出后最后一张会留在磁盘上。
本插件定期删除“已经不再被写入”的旧截图，避免残留。
"""
import os, time

PLUGIN = {'name': 'ocr_cleanup'}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 只清理 OCR 自己生成的临时截图，不碰用户自己的图片
_PREFIXES = (
    'flag_ocr', 'game_chat', 'loading_ocr', 'map_ocr',
    'side_center', 'side_ocr', 'side_dbg', 'side_dbg2', 'side_dbg2_c', 'side_dbg_c',
    'tickets_ocr', 'timer_ocr', 'scoreboard_ocr', 'scoreboard_top',
)
_state = {'t': 0.0}


def _clean(age_sec, age_tick=False):
    now = time.time()
    removed = 0
    try:
        for fn in os.listdir(ROOT):
            low = fn.lower()
            if not low.endswith('.png'):
                continue
            if not any(low.startswith(p) for p in _PREFIXES):
                continue
            p = os.path.join(ROOT, fn)
            try:
                if now - os.path.getmtime(p) >= age_sec:
                    os.remove(p)
                    removed += 1
            except Exception:
                pass
    except Exception:
        pass
    return removed


def on_start(ctx):
    # 启动时清掉上次退出残留的截图（只清 3 秒前的，正在用的不会动）
    _clean(3)


def on_tick(ctx):
    if not ctx.cfg.get('clean_ocr_png', True):
        return
    now = time.time()
    if now - _state['t'] < 15:
        return
    _state['t'] = now
    # OCR 一般是几秒~十几秒覆盖一次；超过 25 秒没动的就是残留/已停止使用
    _clean(25)
