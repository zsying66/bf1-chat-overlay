# -*- coding: utf-8 -*-
"""卸载：只结束本插件的进程，删除自启动项"""
import os, sys, winreg

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import winproc


def kill_pid_file(name):
    p = os.path.join(ROOT, name)
    try:
        pid = int(open(p).read().strip())
        if winproc.pid_alive(pid):
            winproc.kill_pid(pid)
            print('已结束进程', pid)
        os.remove(p)
    except Exception:
        pass


def main():
    kill_pid_file('overlay.pid')
    kill_pid_file('watcher.pid')
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r'Software\Microsoft\Windows\CurrentVersion\Run',
                             0, winreg.KEY_SET_VALUE)
        winreg.DeleteValue(key, 'BF1ChatOverlayWatcher')
        winreg.CloseKey(key)
        print('已移除开机自启')
    except FileNotFoundError:
        print('自启动项不存在')
    except Exception as e:
        print('移除自启动失败：', e)


if __name__ == '__main__':
    main()
    print('卸载完成。插件文件夹可以自行删除。')
    if not ('--yes' in sys.argv or '/y' in sys.argv or '-y' in sys.argv):
        input('按回车退出...')
