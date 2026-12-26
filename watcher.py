# -*- coding: utf-8 -*-
"""随游戏自动启动/停止覆盖层（只处理"游戏状态变化"，不误杀手动启动的覆盖层）"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winproc

ROOT = os.path.dirname(os.path.abspath(__file__))
OVERLAY = os.path.join(ROOT, 'overlay.py')
PIDFILE = os.path.join(ROOT, 'overlay.pid')
WPID = os.path.join(ROOT, 'watcher.pid')


def _pythonw_exe():
    exe = sys.executable
    if exe.lower().endswith('python.exe'):
        cand = exe[:-10] + 'pythonw.exe'
        if os.path.exists(cand):
            return cand
    return exe

def log(msg):
    try:
        with open(os.path.join(ROOT, 'watcher.log'), 'a', encoding='utf-8') as f:
            f.write(time.strftime('[%H:%M:%S] ') + msg + '\n')
    except Exception:
        pass

def overlay_pid():
    try:
        pid = int(open(PIDFILE).read().strip())
        if not winproc.pid_alive(pid):
            return None
        exe = winproc.exe_path(pid) or ''
        if os.path.basename(exe).lower().startswith('python'):
            return pid
        return None
    except Exception:
        return None

injected = {}
_last_spawn = 0.0

def main():
    global _last_spawn
    with open(WPID, 'w') as f:
        f.write(str(os.getpid()))
    prev = winproc.game_running()
    while True:
        try:
            cfg = json.load(open(os.path.join(ROOT, 'config.json'), encoding='utf-8'))
        except Exception:
            cfg = {}
        if not cfg.get('auto_start', False):
            break
        game = winproc.game_running()
        pid = overlay_pid()
        log('poll game=%s overlay=%s' % (game, pid))
        if game and not pid and time.time() - _last_spawn > 8:
            _last_spawn = time.time()
            subprocess.Popen([_pythonw_exe(), OVERLAY], cwd=ROOT, close_fds=True)
            log('spawn overlay (pid file was missing or stale)')
            try:
                gpid = winproc.game_pids()
                gpid = gpid[0] if gpid else 0
                thr = os.path.join(ROOT, 'brain_throttle.dll')
                inj = os.path.join(ROOT, 'inject.py')
                thr_on = True
                try:
                    import re as _re
                    ini = open(os.path.join(ROOT, 'throttle.ini'), encoding='utf-8').read()
                    m2 = _re.search(r'interval_ms\s*=\s*(\d+)', ini)
                    thr_on = bool(m2) and int(m2.group(1)) > 0
                except Exception:
                    thr_on = False
                if not thr_on:
                    log('throttle disabled (interval_ms=0), skip inject')
                if thr_on and gpid and gpid != injected.get('thr') and os.path.exists(thr) and os.path.exists(inj):
                    injected['thr'] = gpid
                    subprocess.Popen([_pythonw_exe(), inj, thr], cwd=ROOT, close_fds=True)
                    log('inject throttle pid=%d' % gpid)
            except Exception as e:
                log('throttle inject failed: %s' % e)
            time.sleep(2)
            pass
        elif prev and not game and pid:
            # 仅在"游戏从运行变退出"时关闭覆盖层
            winproc.kill_pid(pid)
        prev = game
        time.sleep(3)
    try:
        os.remove(WPID)
    except Exception:
        pass

if __name__ == '__main__':
    main()
