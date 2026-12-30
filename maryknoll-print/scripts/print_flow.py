#!/usr/bin/env python3
"""print_flow.py — 瑪利諾列印流程的視窗操作小工具（Windows，純標準庫；shot 需要 Pillow）。

用法：
  python print_flow.py wins                          # 列出所有可見視窗（hwnd, pid, rect, class, title）
  python print_flow.py rect "視窗標題子字串"           # 顯示某視窗的 rect
  python print_flow.py focus "視窗標題子字串"          # 把該視窗拉到前台
  python print_flow.py fg                             # 顯示目前前台視窗
  python print_flow.py open "C:\\path\\to\\file.pdf"  # 用 Chrome 開檔（新分頁）
  python print_flow.py key ctrl+p                     # 向目前前台視窗送按鍵組合
  python print_flow.py keywin "pdf" ctrl+p            # 先 focus 標題含 "pdf" 的視窗，再送按鍵
  python print_flow.py click 1000 548                 # 螢幕絕對座標點擊
  python print_flow.py clickwin "打印任务通知" 251 269  # 相對視窗左上角 (dx, dy) 點擊
  python print_flow.py scroll 1000 620 5              # 在 (x, y) 捲動，正數向下、負數向上
  python print_flow.py shot out.png [x0 y0 x1 y1]     # 全螢幕截圖（可選 crop）
  python print_flow.py wait 2.5

按鍵組合寫法：ctrl+p、ctrl+shift+p、ctrl+a、alt+down、esc、enter、tab、space、down、up、left、right、f4、數字或字母。
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import subprocess
import sys
import time

u = ctypes.windll.user32
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

VK = {
    "ctrl": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B,
    "esc": 0x1B, "enter": 0x0D, "tab": 0x09, "space": 0x20,
    "backspace": 0x08, "delete": 0x2E, "home": 0x24, "end": 0x23,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "f4": 0x73, "f5": 0x74,
}
EXTENDED = {"left", "up", "right", "down", "home", "end", "delete"}


def _enum_windows():
    out = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def cb(h, _l):
        if u.IsWindowVisible(h):
            n = u.GetWindowTextLengthW(h)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(h, buf, n + 1)
                if buf.value:
                    r = wt.RECT()
                    u.GetWindowRect(h, ctypes.byref(r))
                    if r.right > r.left and r.bottom > r.top:
                        pid = wt.DWORD()
                        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
                        cls = ctypes.create_unicode_buffer(256)
                        u.GetClassNameW(h, cls, 256)
                        out.append({
                            "hwnd": h, "pid": pid.value, "title": buf.value,
                            "cls": cls.value, "rect": (r.left, r.top, r.right, r.bottom),
                        })
        return True

    u.EnumWindows(EnumProc(cb), 0)
    return out


def find_window(substr, exact=False):
    for w in _enum_windows():
        if (w["title"] == substr) if exact else (substr in w["title"]):
            return w
    return None


def focus(hwnd):
    u.keybd_event(0x12, 0, 0, 0)
    u.keybd_event(0x12, 0, 2, 0)
    try:
        u.ShowWindow(hwnd, 5)
    except Exception:
        pass
    u.SetForegroundWindow(hwnd)
    time.sleep(0.35)
    return u.GetForegroundWindow() == hwnd


def _vk(token):
    t = token.strip().lower()
    if t in VK:
        return VK[t], t in EXTENDED
    if len(t) == 1:
        return ord(t.upper()), False
    raise SystemExit("未知按鍵: %r" % token)


def send_combo(combo):
    parts = [p for p in combo.lower().split("+") if p]
    mods, keys = parts[:-1], parts[-1:]
    for m in mods:
        code, _ = _vk(m)
        u.keybd_event(code, 0, 0, 0)
        time.sleep(0.03)
    for k in keys:
        code, ext = _vk(k)
        flag = 0x0001 if ext else 0
        u.keybd_event(code, 0, flag, 0)
        time.sleep(0.04)
        u.keybd_event(code, 0, flag | 0x0002, 0)
    for m in reversed(mods):
        code, _ = _vk(m)
        u.keybd_event(code, 0, 0x0002, 0)
    time.sleep(0.05)


def click(x, y):
    u.SetCursorPos(int(x), int(y))
    time.sleep(0.15)
    u.mouse_event(0x0002, 0, 0, 0, 0)
    time.sleep(0.06)
    u.mouse_event(0x0004, 0, 0, 0, 0)


def scroll(x, y, notches):
    u.SetCursorPos(int(x), int(y))
    time.sleep(0.15)
    delta = -120 if notches > 0 else 120
    for _ in range(abs(int(notches))):
        u.mouse_event(0x0800, 0, 0, ctypes.c_uint(delta).value, 0)
        time.sleep(0.12)


def shot(path, crop=None):
    from PIL import ImageGrab
    im = ImageGrab.grab(all_screens=True)
    if crop:
        im = im.crop(tuple(crop))
    im.save(path)
    print("saved", path, im.size)


def main():
    ap = argparse.ArgumentParser(description="瑪利諾列印流程視窗工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("wins")
    sub.add_parser("fg")
    p = sub.add_parser("rect"); p.add_argument("title")
    p = sub.add_parser("focus"); p.add_argument("title")
    p = sub.add_parser("open"); p.add_argument("path")
    p = sub.add_parser("key"); p.add_argument("combo")
    p = sub.add_parser("keywin"); p.add_argument("title"); p.add_argument("combo")
    p = sub.add_parser("click"); p.add_argument("x", type=int); p.add_argument("y", type=int)
    p = sub.add_parser("clickwin"); p.add_argument("title"); p.add_argument("dx", type=int); p.add_argument("dy", type=int)
    p = sub.add_parser("scroll"); p.add_argument("x", type=int); p.add_argument("y", type=int); p.add_argument("n", type=int)
    p = sub.add_parser("shot"); p.add_argument("out"); p.add_argument("crop", nargs="*", type=int)
    p = sub.add_parser("wait"); p.add_argument("sec", type=float)

    a = ap.parse_args()

    if a.cmd == "wins":
        for w in _enum_windows():
            print(w["hwnd"], w["pid"], w["rect"], w["cls"], "|", w["title"][:90])
    elif a.cmd == "fg":
        h = u.GetForegroundWindow()
        buf = ctypes.create_unicode_buffer(256)
        u.GetWindowTextW(h, buf, 256)
        print(h, buf.value)
    elif a.cmd == "rect":
        w = find_window(a.title)
        print(w if w else "not found")
    elif a.cmd == "focus":
        w = find_window(a.title)
        if not w:
            raise SystemExit("視窗找不到: %r" % a.title)
        print("focused" if focus(w["hwnd"]) else "focus requested (verify with fg)")
    elif a.cmd == "open":
        subprocess.Popen([CHROME, a.path])
        print("opened", a.path)
    elif a.cmd == "key":
        send_combo(a.combo)
    elif a.cmd == "keywin":
        w = find_window(a.title)
        if not w:
            raise SystemExit("視窗找不到: %r" % a.title)
        focus(w["hwnd"])
        send_combo(a.combo)
    elif a.cmd == "click":
        click(a.x, a.y)
    elif a.cmd == "clickwin":
        w = find_window(a.title)
        if not w:
            raise SystemExit("視窗找不到: %r" % a.title)
        focus(w["hwnd"])
        click(w["rect"][0] + a.dx, w["rect"][1] + a.dy)
        print("clicked", w["title"], "at", (w["rect"][0] + a.dx, w["rect"][1] + a.dy))
    elif a.cmd == "scroll":
        scroll(a.x, a.y, a.n)
    elif a.cmd == "shot":
        shot(a.out, a.crop if a.crop else None)
    elif a.cmd == "wait":
        time.sleep(a.sec)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        print("ERROR:", type(e).__name__, e, file=sys.stderr)
        sys.exit(1)
