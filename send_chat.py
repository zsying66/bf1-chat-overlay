# -*- coding: utf-8 -*-
"""把一句话发送到游戏内聊天框（模拟键盘输入）。

用法：
    python send_chat.py "要发送的文字"
    python send_chat.py --key enter "要发送的文字"     # 默认 enter
    python send_chat.py --key k "队聊"

注意：
- 会先把游戏窗口切到前台，并模拟按键；发送期间请不要操作键鼠。
- 部分服务器/反作弊可能拦截模拟输入，本工具只用于离线版自用。
- 只在游戏窗口存在时工作，失败会打印原因。
"""
import ctypes
import ctypes.wintypes as wt
import sys
import time

u32 = ctypes.WinDLL('user32', use_last_error=True)
u32.FindWindowW.restype = wt.HWND

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

VK = {'enter': 0x0D, 'return': 0x0D, 'k': 0x4B, 'y': 0x59, 't': 0x54, 'j': 0x4A}


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wt.WORD), ('wScan', wt.WORD), ('dwFlags', wt.DWORD),
                ('time', wt.DWORD), ('dwExtraInfo', ctypes.POINTER(wt.ULONG))]


class INPUT(ctypes.Structure):
    class _I(ctypes.Union):
        _fields_ = [('ki', KEYBDINPUT)]
    _anonymous_ = ('i',)
    _fields_ = [('type', wt.DWORD), ('i', _I)]


def _send(inp):
    u32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def tap_key(vk):
    down = INPUT(type=INPUT_KEYBOARD)
    down.ki = KEYBDINPUT(wVk=vk, wScan=0, dwFlags=0, time=0, dwExtraInfo=None)
    _send(down)
    time.sleep(0.03)
    up = INPUT(type=INPUT_KEYBOARD)
    up.ki = KEYBDINPUT(wVk=vk, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=None)
    _send(up)


def type_text(text):
    for ch in text:
        code = ord(ch)
        down = INPUT(type=INPUT_KEYBOARD)
        down.ki = KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE, time=0, dwExtraInfo=None)
        _send(down)
        up = INPUT(type=INPUT_KEYBOARD)
        up.ki = KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=None)
        _send(up)
        time.sleep(0.012)


def main():
    args = sys.argv[1:]
    key = 'enter'
    if args and args[0] == '--key':
        key = args[1].lower()
        args = args[2:]
    text = ' '.join(args).strip()
    if not text:
        print('用法: python send_chat.py [--key enter] "文字"')
        return 2
    hwnd = u32.FindWindowW(None, 'Battlefield™ 1') or u32.FindWindowW(None, 'Battlefield 1')
    if not hwnd:
        print('找不到游戏窗口')
        return 3
    u32.SetForegroundWindow(hwnd)
    time.sleep(0.35)
    vk = VK.get(key, 0x0D)
    tap_key(vk)          # 打开聊天
    time.sleep(0.25)
    type_text(text)
    time.sleep(0.08)
    tap_key(0x0D)        # 发送
    print('已发送:', text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
