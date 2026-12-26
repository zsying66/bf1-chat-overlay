# -*- coding: utf-8 -*-
"""安装自检：检查 Python 版本、依赖、文件完整性、配置与游戏进程"""
import os
import sys
import json
import importlib

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
OK = '[OK]  '
BAD = '[!]   '


def check_python():
    v = sys.version_info
    if v.major == 3 and v.minor >= 10:
        print(OK, 'Python', '%d.%d.%d' % (v.major, v.minor, v.micro))
        return True
    print(BAD, 'Python 版本过低（需要 3.10+），当前 %d.%d' % (v.major, v.minor))
    return False


def check_deps():
    all_ok = True
    for mod, pkg in (('PIL', 'pillow'), ('winsdk', 'winsdk'), ('pypinyin', 'pypinyin')):
        try:
            importlib.import_module(mod)
            print(OK, '依赖', pkg)
        except Exception:
            print(BAD, '缺少依赖', pkg, '→ 运行: python -m pip install', pkg)
            all_ok = False
    try:
        import tkinter as _tk
        _probe = _tk.Tk()
        _probe.withdraw()
        _probe.destroy()
        print(OK, '依赖 tkinter')
    except Exception as e:
        print(BAD, '缺少依赖 tkinter（界面框架）:', e)
        all_ok = False
    try:
        import winsdk.windows.media.ocr
        import winsdk.windows.graphics.imaging
        import winsdk.windows.storage
        print(OK, '依赖 winsdk OCR 组件')
    except Exception as e:
        print(BAD, 'winsdk OCR 组件不完整:', e)
        all_ok = False
    try:
        import numpy
        print(OK, '依赖 numpy', getattr(numpy, '__version__', ''))
    except Exception as e:
        print(BAD, '缺少依赖 numpy（玩家聊天全文扫描需要）:', e)
        all_ok = False
    try:
        import game_capture
        print(OK, '依赖 game_capture（桌面截屏）')
    except Exception as e:
        print(BAD, '缺少文件或依赖 game_capture:', e)
        all_ok = False
    return all_ok


def check_files():
    need = ['overlay.py', 'launcher.py', 'watcher.py', 'winproc.py', 'config.json', 'plugins']
    all_ok = True
    for name in need:
        if os.path.exists(os.path.join(ROOT, name)):
            print(OK, '文件', name)
        else:
            print(BAD, '缺少文件', name)
            all_ok = False
    pdir = os.path.join(ROOT, 'plugins')
    if os.path.isdir(pdir):
        n = len([f for f in os.listdir(pdir) if f.endswith('.py')])
        print(OK, '插件', n, '个')
    return all_ok


def check_config():
    try:
        cfg = json.load(open(os.path.join(ROOT, 'config.json'), encoding='utf-8'))
        print(OK, '配置可读取：模式=%s，字号=%s' % (cfg.get('chat_mode', '?'), cfg.get('font_size', '?')))
        return True
    except Exception as e:
        print(BAD, '配置损坏：', e)
        return False


def check_reports():
    try:
        import json as _json
        cfg = _json.load(open(os.path.join(ROOT, 'config.json'), encoding='utf-8'))
    except Exception:
        cfg = {}
    g = cfg.get('game_dir') or ''
    cands = [g] if g else []
    if not cands:
        try:
            import winproc
            for pid in (winproc.game_pids() if hasattr(winproc, 'game_pids') else winproc.find_pids('BF1OFFLINE.exe')):
                exe = winproc.exe_path(pid)
                if exe:
                    cands.append(os.path.dirname(exe))
        except Exception:
            pass
    cands += [r'D:\Steam\steamapps\common\Battlefield 1', r'D:\战地1离线']
    for c in cands:
        rp = os.path.join(c, 'reports')
        if os.path.isdir(rp):
            print(OK, '游戏目录：', c)
            return True
    print(BAD, '没找到 reports 目录（名字/击杀播报会退化为通用名字）')
    return True


def check_framework():
    g = ''
    try:
        import json as _json
        cfg = _json.load(open(os.path.join(ROOT, 'config.json'), encoding='utf-8'))
        g = cfg.get('game_dir') or ''
    except Exception:
        pass
    if not g:
        for c in (r'D:\Steam\steamapps\common\Battlefield 1', r'D:\steam\steamapps\common\Battlefield 1', r'D:\战地1离线'):
            if os.path.isdir(c):
                g = c
                break
    if not g:
        print(BAD, '未定位游戏目录，无法检查框架版本')
        return True
    ver = '?'
    vf = os.path.join(g, 'bf1bot_patch_version.txt')
    try:
        ver = open(vf, encoding='utf-8').read().strip().splitlines()[0]
    except Exception:
        pass
    print(OK, '离线框架：', ver)
    brain = ''
    for c in (os.path.join(g, 'brain', 'bin', 'bf1_ai_brain.dll'), r'D:\战地1离线\更智能\brain\bin\bf1_ai_brain.dll'):
        if os.path.exists(c):
            brain = c
            break
    if brain:
        print(OK, 'AI 大脑 DLL：', brain)
    else:
        print(BAD, '没找到 bf1_ai_brain.dll（brain_state / native_events 会自动停用，不影响聊天）')
    rp = os.path.join(g, 'reports')
    if os.path.isdir(rp):
        try:
            import time as _t
            fs = [os.path.join(rp, f) for f in os.listdir(rp)]
            newest = max(fs, key=os.path.getmtime) if fs else None
            if newest:
                age = (_t.time() - os.path.getmtime(newest)) / 60.0
                print(OK, 'reports 最新文件：%s（%.0f 分钟前）' % (os.path.basename(newest), age))
        except Exception:
            pass
    return True


def check_game():
    try:
        import winproc
        if winproc.game_running():
            print(OK, '检测到 BF1 游戏正在运行')
        else:
            print(OK, '游戏未运行（启动游戏后覆盖层会自动出现）')
        return True
    except Exception as e:
        print(BAD, '进程检测失败：', e)
        return False


def main():
    print('==== BF1 聊天覆盖层 自检 ====')
    print('目录:', ROOT)
    results = [check_python(), check_deps(), check_files(), check_config(), check_framework(), check_reports(), check_game()]
    print('==== 结果：%s ====' % ('全部通过' if all(results) else '存在问题，请按上面的提示处理'))
    if not ('--yes' in sys.argv or '/y' in sys.argv or '-y' in sys.argv):
        input('按回车退出...')


if __name__ == '__main__':
    main()
