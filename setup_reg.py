# -*- coding: utf-8 -*-
"""写开机自启注册表：HKCU\...\Run\BF1ChatOverlayWatcher -> pythonw watcher.py"""
import os, sys, winreg

ROOT = os.path.dirname(os.path.abspath(__file__))
watcher = os.path.join(ROOT, 'watcher.py')

exe = sys.executable
if exe.lower().endswith('python.exe'):
    pyw = exe[:-10] + 'pythonw.exe'
    if os.path.exists(pyw):
        exe = pyw

cmd = '"%s" "%s"' % (exe, watcher)
key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                     r'Software\Microsoft\Windows\CurrentVersion\Run',
                     0, winreg.KEY_SET_VALUE)
winreg.SetValueEx(key, 'BF1ChatOverlayWatcher', 0, winreg.REG_SZ, cmd)
winreg.CloseKey(key)
print('startup:', cmd)
