#!/usr/bin/env python3
"""run_print.py — 一鍵跑完整個瑪利諾列印流程（Chrome PDF → Ricoh 設定 → PaperCut 共享賬戶）。

用法：
  python run_print.py "<pdf 完整路徑>" --preset A4 --copies 1 --account Maths272
  python run_print.py "<pdf>" --preset "2C BOOKLET MATH" --account "Maths27/Maths272"
  python run_print.py "<pdf>" --preset Booklet --copies 33 --account CLI21 --cancel   # 測試：揀完賬戶按「取消」唔真印
  python run_print.py "<pdf>" --preset A4 --stop ricoh                              # 只去到列印喜好設定揀完 preset 就停

選項：
  --preset   快捷設定 preset 名（見 PRESETS；必須提供）
  --copies   手動設份數（唔講＝用 preset 本身份數；booklet / 2A 要講）
  --account  PaperCut 共享賬戶（可用簡寫：Maths272、CLI13、Maths27/Maths272…）
  --stop     ricoh = 停在列印喜好設定（未按確定）；popup = 停在 PaperCut 彈窗（未揀賬戶）；預設行到最後
  --cancel   測試模式：揀完賬戶後按「取消」而唔係「打印」
  --shots    截圖輸出資料夾（預設 %TEMP%\\maryknoll-print-shots）
"""
import argparse
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import print_flow as pf  # noqa: E402

SYS_DIALOG = "Google Chrome - 列印"
RICOH = "列印喜好設定"
POPUP = "打印任务通知"

# 相對「列印喜好設定」視窗左上角（802×636），2026-12-30 實測
PRESETS = {
    "原廠預設值": (297, 140),
    "A4": (428, 140),
    "Booklet": (555, 140),
    "A5 必做": (683, 140),
    "2C BOOKLET MATH": (297, 228),
    "1C CL 31ppl": (428, 228),
    "1D CL 33ppl": (555, 228),
    "3D CL 33ppl": (683, 228),
    "3C CL 32ppl": (297, 320),
    "2D MATH 31ppl": (428, 320),
    "2C MATH 24ppl": (555, 320),
}
RICOH_TAB_QUICK = (55, 49)
RICOH_SPINBOX = (272, 505)
RICOH_OK = (565, 603)

# PaperCut「打印任务通知」相對視窗左上角（448×327）
POPUP_RADIO_SHARED = (60, 244)
POPUP_DROPDOWN = (277, 263)
POPUP_PRINT = (363, 305)
POPUP_CANCEL = (416, 305)

ACCOUNTS = [
    "Admin-MATHS", "Admin-CLI", "Admin-EXAM", "Admin-STA-ALLT", "Admin-STEAM",
    "CLI13", "CLI14", "CLI15", "CLI21", "CLI25", "CLI33", "CLI34", "CLI35",
    "Maths24", "Maths25", "Maths27/Maths272",
]
ALIASES = {
    "1C": "CLI13", "1D": "CLI14", "2A": "CLI21", "3C": "CLI33", "3D": "CLI34",
    "2D": "Maths24", "2C": "Maths27/Maths272",
    "CLI15": "CLI15", "CLI25": "CLI25", "CLI35": "CLI35", "Maths25": "Maths25",
}


def resolve_account(name):
    n = name.strip().replace("\\", "/").replace(" ", "")
    if n in ALIASES:
        n = ALIASES[n]
    low = {a.lower(): a for a in ACCOUNTS}
    if n.lower() in low:
        return low[n.lower()]
    # 容許簡寫：Maths272、Maths27、CLI13
    for a in ACCOUNTS:
        tail = a.split("/")[-1].lower()
        if n.lower() == tail or n.lower() == a.lower().replace("/", ""):
            return a
    raise SystemExit("找唔到共享賬戶: %r（可用：%s）" % (name, ", ".join(ACCOUNTS)))


def wait_window(substr, timeout=10.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        w = pf.find_window(substr)
        if w:
            return w
        time.sleep(0.25)
    return None


def wait_gone(substr, timeout=10.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if not pf.find_window(substr):
            return True
        time.sleep(0.25)
    return False


def press(vk, times=1, delay=0.07):
    for _ in range(times):
        pf.u.keybd_event(vk, 0, 0, 0)
        time.sleep(0.03)
        pf.u.keybd_event(vk, 0, 2, 0)
        time.sleep(delay)


def type_digits(text):
    for ch in text:
        vk = ord(ch)
        pf.u.keybd_event(vk, 0, 0, 0)
        time.sleep(0.03)
        pf.u.keybd_event(vk, 0, 2, 0)
        time.sleep(0.05)


def shot_crop(path, rect, pad=10):
    from PIL import ImageGrab
    im = ImageGrab.grab(all_screens=True)
    x0, y0, x1, y1 = rect
    im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad))).save(path)
    print("SHOT", path)


def main():
    ap = argparse.ArgumentParser(description="一鍵瑪利諾列印流程")
    ap.add_argument("pdf")
    ap.add_argument("--preset", required=True, help="快捷設定 preset 名，例如 A4 / Booklet / 2C BOOKLET MATH / 1C CL 31ppl")
    ap.add_argument("--copies", type=int, default=0, help="手動份數（0＝唔改，用 preset 自帶）")
    ap.add_argument("--account", default="", help="PaperCut 共享賬戶，例如 Maths272、CLI13、Maths27/Maths272")
    ap.add_argument("--stop", choices=["ricoh", "popup", "end"], default="end")
    ap.add_argument("--cancel", action="store_true", help="測試：揀完賬戶按取消")
    ap.add_argument("--shots", default="")
    ap.add_argument("--load-wait", type=float, default=1.8)
    ap.add_argument("--preview-wait", type=float, default=2.6)
    a = ap.parse_args()

    if a.preset not in PRESETS:
        raise SystemExit("未知 preset: %r（可用：%s）" % (a.preset, "、".join(PRESETS)))
    if not os.path.exists(a.pdf):
        raise SystemExit("檔案唔存在: %s" % a.pdf)
    if a.stop == "end" and not a.cancel and not a.account:
        raise SystemExit("要 --account 先可以行到最後（或加 --stop ricoh/popup）")

    shots = a.shots or os.path.join(tempfile.gettempdir(), "maryknoll-print-shots")
    os.makedirs(shots, exist_ok=True)
    tag = time.strftime("%H%M%S")

    # 1. 開 PDF
    subprocess.Popen([pf.CHROME, a.pdf])
    base = os.path.basename(a.pdf)
    w = wait_window(base, 15) or wait_window(os.path.splitext(base)[0], 3)
    if not w:
        raise SystemExit("Chrome 搵唔到已開啟的 PDF 分頁")
    pf.focus(w["hwnd"])
    time.sleep(a.load_wait)

    # 2. Ctrl+P 預覽
    pf.send_combo("ctrl+p")
    time.sleep(a.preview_wait)
    shot_crop(os.path.join(shots, "1_preview_%s.png" % tag), (0, 0, 1920, 1080), pad=0)

    # 3. Ctrl+Shift+P 系統對話框
    pf.send_combo("ctrl+shift+p")
    sysw = wait_window(SYS_DIALOG, 12)
    if not sysw:
        raise SystemExit("等唔到系統列印對話框（Google Chrome - 列印）")
    time.sleep(2.0)  # 等對話框內容（「其他設定」連結）載入完成

    # 4. 其他設定 → Ricoh 列印喜好設定（失敗會重試）
    ric = None
    for _ in range(4):
        pf.focus(sysw["hwnd"])
        time.sleep(0.4)
        pf.click(sysw["rect"][0] + 63, sysw["rect"][1] + 439)
        ric = wait_window(RICOH, 3)
        if ric:
            break
    if not ric:
        raise SystemExit("等唔到「列印喜好設定」視窗")
    time.sleep(0.5)

    # 5. 快捷設定 tab + 點 preset
    pf.focus(ric["hwnd"])
    time.sleep(0.3)
    pf.click(ric["rect"][0] + RICOH_TAB_QUICK[0], ric["rect"][1] + RICOH_TAB_QUICK[1])
    time.sleep(0.5)
    px, py = PRESETS[a.preset]
    pf.click(ric["rect"][0] + px, ric["rect"][1] + py)
    time.sleep(0.7)

    # 6. 份數
    if a.copies > 0:
        pf.click(ric["rect"][0] + RICOH_SPINBOX[0], ric["rect"][1] + RICOH_SPINBOX[1])
        time.sleep(0.3)
        pf.send_combo("ctrl+a")
        time.sleep(0.15)
        type_digits(str(a.copies))
        time.sleep(0.25)
        pf.send_combo("tab")
        time.sleep(0.35)

    shot_crop(os.path.join(shots, "2_ricoh_%s.png" % tag), ric["rect"])
    if a.stop == "ricoh":
        print("STOP at 列印喜好設定（未按確定）")
        return

    # 7. 確定
    pf.click(ric["rect"][0] + RICOH_OK[0], ric["rect"][1] + RICOH_OK[1])
    wait_gone(RICOH, 8)
    time.sleep(0.6)

    # 8. 系統對話框「列印」
    sysw = pf.find_window(SYS_DIALOG)
    if not sysw:
        raise SystemExit("確定之後搵唔返系統列印對話框")
    pf.focus(sysw["hwnd"])
    time.sleep(0.3)
    pf.click(sysw["rect"][0] + 536, sysw["rect"][1] + 690)

    # 9. PaperCut 彈窗
    pop = wait_window(POPUP, 15)
    if not pop:
        raise SystemExit("等唔到 PaperCut「打印任务通知」彈窗")
    time.sleep(0.6)
    pf.focus(pop["hwnd"])
    time.sleep(0.4)

    if a.stop == "popup":
        shot_crop(os.path.join(shots, "3_popup_%s.png" % tag), pop["rect"])
        print("STOP at PaperCut 彈窗（未揀賬戶）")
        return

    # 10. 向共享賬戶收費 + 打開下拉 + 鍵盤揀賬戶
    acct = resolve_account(a.account)
    idx = ACCOUNTS.index(acct) + 1  # 第 0 項係佔位「选择收费的共享账户...」
    pf.click(pop["rect"][0] + POPUP_RADIO_SHARED[0], pop["rect"][1] + POPUP_RADIO_SHARED[1])
    time.sleep(0.5)
    pf.click(pop["rect"][0] + POPUP_DROPDOWN[0], pop["rect"][1] + POPUP_DROPDOWN[1])
    time.sleep(1.0)
    press(0x28, idx, 0.06)   # Down × idx
    time.sleep(0.2)
    press(0x0D, 1)           # Enter
    time.sleep(0.7)
    shot_crop(os.path.join(shots, "4_account_%s.png" % tag), pop["rect"])

    # 11. 打印 / 取消
    if a.cancel:
        pf.click(pop["rect"][0] + POPUP_CANCEL[0], pop["rect"][1] + POPUP_CANCEL[1])
        ok = wait_gone(POPUP, 8)
        print("CANCELLED (test mode) account=%s closed=%s" % (acct, ok))
    else:
        pf.click(pop["rect"][0] + POPUP_PRINT[0], pop["rect"][1] + POPUP_PRINT[1])
        ok = wait_gone(POPUP, 10)
        print("SUBMITTED account=%s preset=%s copies=%s closed=%s" % (acct, a.preset, a.copies or "(preset default)", ok))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        print("ERROR:", type(e).__name__, e, file=sys.stderr)
        sys.exit(1)
