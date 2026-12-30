#!/usr/bin/env python3
"""run_print.py — 一鍵跑完整個瑪利諾列印流程（Chrome PDF → Ricoh 設定 → PaperCut 共享賬戶）。

單一 job：
  python run_print.py "<pdf>" --class 2C --type booklet                 # 2C 數學 booklet（自動 preset/份數/賬戶）
  python run_print.py "<pdf>" --class 2C --type a4 --copies 4           # 2C 數學 A4 印 4 份（欠交補印）
  python run_print.py "<pdf>" --preset A4 --copies 1 --account Maths272 # 舊式：直接指定
  python run_print.py "<pdf>" --class 1C --type booklet --cancel        # 測試：揀完賬戶按「取消」唔真印
  python run_print.py "<pdf>" --class 2C --type a4 --stop ricoh         # 只去到列印喜好設定（未按確定）
  python run_print.py "<pdf>" --class 2C --type a4 --stop popup         # 只去到 PaperCut 彈窗（未揀賬戶）

批次：
  python run_print.py --batch jobs.json
  jobs.json = {"jobs":[{"pdf":"...","class":"2C","type":"a4","copies":4}, ...]}
  每個 job 可用 class / type / preset / copies / account 覆蓋；--cancel 會套用到所有 job（測試）。

選項：
  --class    班別：1C 1D 2A 2C 2D 3C 3D（自動對應 preset／份數／共享賬戶，見 CLASSES）
  --type     auto | a4 | booklet（同 --class 一齊用；未指定 type/preset 自動按原 PDF 頁數選擇）
  --preset   直接指定快捷設定 preset 名（覆蓋 class/type 推導）
  --copies   手動份數（覆蓋預設；0＝唔改，用 preset 自帶）
  --account  PaperCut 共享賬戶（簡寫：Maths272、CLI13、2C、1C…）
  --stop     ricoh | popup | end
  --cancel   測試模式：揀完賬戶按「取消」唔按「打印」
  --batch    批次清單 JSON
  --shots    截圖資料夾（預設 %TEMP%\\maryknoll-print-shots；自動只保留最新 40 張）
  --log      紀錄檔（預設 %LOCALAPPDATA%\\maryknoll-print\\print-log.jsonl）

安全機制：
  - 開跑前 preflight：若「打印任务通知」「列印喜好設定」「Google Chrome - 列印」仍開住（上一個 job 未完成）→ 即停，唔會誤用舊彈窗。
  - 所有座標按視窗實際尺寸比例換算（基準 802×636 / 448×327 / 866×741），改縮放都啱。
  - 按「打印」前會檢查該掣有冇啟用（藍色外框）；未啟用＝賬戶未揀中 → 停低唔亂按。
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import print_flow as pf  # noqa: E402
import papercut_account as account_check  # noqa: E402

SYS_DIALOG = "Google Chrome - 列印"
RICOH = "列印喜好設定"
POPUP = "打印任务通知"

# 基準尺寸（1920×1080，100% 縮放時 GetWindowRect 量得）
SYS_BASE = (866, 741)
RICOH_BASE = (802, 636)
POPUP_BASE = (448, 327)

# 相對座標（基準尺寸）
SYS_MORE_SETTINGS = (63, 439)
SYS_PRINT = (536, 690)
SYS_CANCEL = (753, 692)
RICOH_TAB_QUICK = (55, 49)
RICOH_SPINBOX = (272, 505)
RICOH_OK = (565, 603)
RICOH_CANCEL = (645, 603)
POPUP_RADIO_SHARED = (60, 244)
POPUP_DROPDOWN = (277, 263)
POPUP_PRINT = (363, 305)
POPUP_CANCEL = (416, 305)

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

# 班別 → 科目／人數／preset／共享賬戶（2026-12-30 用戶確認）
CLASSES = {
    "1C": {"subject": "電腦 CL", "size": 31, "a4": "1C CL 31ppl", "booklet": "Booklet", "account": "CLI13"},
    "1D": {"subject": "電腦 CL", "size": 33, "a4": "1D CL 33ppl", "booklet": "Booklet", "account": "CLI14"},
    "2A": {"subject": "電腦 CL", "size": 33, "a4": "A4", "booklet": "Booklet", "account": "CLI21"},
    "2C": {"subject": "數學 MATH", "size": 24, "a4": "2C MATH 24ppl", "booklet": "2C BOOKLET MATH", "account": "Maths27/Maths272"},
    "2D": {"subject": "數學 MATH", "size": 31, "a4": "2D MATH 31ppl", "booklet": "Booklet", "account": "Maths24"},
    "3C": {"subject": "電腦 CL", "size": 32, "a4": "3C CL 32ppl", "booklet": "Booklet", "account": "CLI33"},
    "3D": {"subject": "電腦 CL", "size": 33, "a4": "3D CL 33ppl", "booklet": "Booklet", "account": "CLI34"},
}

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


class RunError(Exception):
    pass


# ---------- 基礎工具 ----------

def resolve_account(name):
    n = name.strip().replace("\\", "/").replace(" ", "")
    if n in ALIASES:
        n = ALIASES[n]
    low = {a.lower(): a for a in ACCOUNTS}
    if n.lower() in low:
        return low[n.lower()]
    for a in ACCOUNTS:
        tail = a.split("/")[-1].lower()
        if n.lower() == tail or n.lower() == a.lower().replace("/", ""):
            return a
    raise RunError("找唔到共享賬戶: %r（可用：%s）" % (name, ", ".join(ACCOUNTS)))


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


def at(rect, base, dxy):
    """把基準尺寸下的相對座標換算成實際螢幕座標（按視窗實際大小比例）。"""
    w = rect[2] - rect[0]
    h = rect[3] - rect[1]
    return int(round(rect[0] + dxy[0] * w / base[0])), int(round(rect[1] + dxy[1] * h / base[1]))


def click_at(rect, base, dxy):
    x, y = at(rect, base, dxy)
    pf.click(x, y)


def shot_crop(path, rect, pad=10):
    from PIL import ImageGrab
    im = ImageGrab.grab(all_screens=True)
    x0, y0, x1, y1 = rect
    im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad))).save(path)
    print("SHOT", path)


def prune_shots(shots_dir, keep=40):
    try:
        files = [os.path.join(shots_dir, f) for f in os.listdir(shots_dir)
                 if f.lower().endswith(".png") and not f.startswith("_")]
        files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        for p in files[keep:]:
            os.remove(p)
    except OSError:
        pass


def capture_popup(rect):
    from PIL import ImageGrab
    return ImageGrab.grab(all_screens=True).convert("RGB").crop(rect)


def choose_shared_account(pop, expected):
    """Use the remembered visible account when known; otherwise reset to Home.
    Verify the exact selected label and shared-account radio before allowing a click.
    """
    def same_job():
        w = pf.find_window(POPUP)
        if not w or w["hwnd"] != pop["hwnd"]:
            raise RunError("原 PaperCut 工作已不存在；不重新提交")
        return w

    w = same_job()
    pf.focus(w["hwnd"])
    click_at(w["rect"], POPUP_BASE, POPUP_RADIO_SHARED)
    time.sleep(0.25)
    image = capture_popup(w["rect"])
    if not account_check.shared_selected(image):
        raise RunError("未能核實共享賬戶模式；不打印")
    current = account_check.cached_account(image, account_check.read_cache(), ACCOUNTS)

    def navigate(from_account):
        w = same_job()
        action, count = account_check.navigation(from_account, expected, ACCOUNTS)
        if action == "delta" and count == 0:
            return
        pf.focus(w["hwnd"])
        click_at(w["rect"], POPUP_BASE, POPUP_DROPDOWN)
        time.sleep(0.3)
        if action == "home":
            press(0x24, 1, 0.06)  # Home resets the last-used selected item.
        if count:
            press(0x28 if count > 0 else 0x26, abs(count), 0.035)
        press(0x0D, 1, 0.08)
        time.sleep(0.25)

    navigate(current)
    image = capture_popup(same_job()["rect"])
    actual = account_check.recognize_account(image, ACCOUNTS)
    # Retry at most once, only from an independently recognized wrong account.
    if actual and actual != expected:
        navigate(actual)
        image = capture_popup(same_job()["rect"])
        actual = account_check.recognize_account(image, ACCOUNTS)
    if actual != expected:
        raise RunError("未能核實預期共享賬戶 %s；不打印，保留現有彈窗" % expected)
    if not account_check.shared_selected(image):
        raise RunError("核對時共享賬戶未選中；不打印")
    if not account_check.enabled_outline(image):
        time.sleep(0.25)
        image = capture_popup(same_job()["rect"])
        if (not account_check.enabled_outline(image) or
                not account_check.shared_selected(image) or
                account_check.recognize_account(image, ACCOUNTS) != expected):
            raise RunError("打印按鈕未啟用或賬戶狀態改變；不打印")
    return same_job()


# ---------- 單一 job ----------

def auto_print_type(pdf):
    """Use the verified student PDF's original logical page count, before stamping."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise RunError("自動頁數判斷需要 pypdf；安裝依賴或明確指定 --type a4/booklet") from None
    try:
        reader = PdfReader(pdf)
        if reader.is_encrypted:
            raise RunError("PDF 已加密；無法自動判斷頁數，未列印")
        count = len(reader.pages)
    except RunError:
        raise
    except Exception:
        raise RunError("PDF 無法讀取；未列印") from None
    if count < 1:
        raise RunError("PDF 沒有頁面；未列印")
    return "a4" if count <= 2 else "booklet"


def resolve_spec(spec, opts):
    """由 class/type/preset/copies/account 推導最終設定。"""
    pdf = spec.get("pdf")
    if not pdf:
        raise RunError("job 缺少 pdf")
    if not os.path.exists(pdf):
        raise RunError("檔案唔存在: %s" % pdf)

    cls = (spec.get("class") or "").upper() or None
    jtype = (spec.get("type") or "").lower() or None
    preset = spec.get("preset") or None
    copies = int(spec.get("copies") or 0)
    account = spec.get("account") or None

    if jtype == "auto" or (cls and jtype is None and not preset):
        if not cls or preset:
            raise RunError("自動頁數模式必須有班別，而且不可同時指定 preset")
        jtype = auto_print_type(pdf)

    if cls:
        if cls not in CLASSES:
            raise RunError("未知班別: %r（可用：%s）" % (cls, "、".join(CLASSES)))
        c = CLASSES[cls]
        if jtype == "booklet":
            if not preset:
                if copies:
                    # 指定份數（例如欠交補印）→ 用通用 Booklet + 手動份數
                    preset = "Booklet"
                else:
                    preset = c["booklet"]
                    if preset == "Booklet":
                        copies = c["size"]
        elif jtype in ("a4", None):
            if not preset:
                if copies:
                    # 指定份數（例如欠交補印）→ 一定要點通用 A4 preset + 手動份數（用戶指示）
                    preset = "A4"
                else:
                    preset = c["a4"]
                    if preset == "A4":
                        copies = c["size"]
        else:
            raise RunError("未知 type: %r（auto、a4 或 booklet）" % jtype)
        if not account:
            account = c["account"]
    elif jtype and not preset:
        raise RunError("用 --type 就要同時俾 --class（或直接俾 --preset）")

    if not preset:
        raise RunError("要 --class/--type 或 --preset")
    if preset not in PRESETS:
        raise RunError("未知 preset: %r（可用：%s）" % (preset, "、".join(PRESETS)))

    stop = spec.get("stop") or opts.stop
    cancel = bool(spec.get("cancel", opts.cancel))
    if stop == "end" and not cancel:
        if not account:
            raise RunError("要 --account（或 --class）先可以行到最後；或加 --stop ricoh/popup")
        account = resolve_account(account)
    elif account:
        account = resolve_account(account)

    return {"pdf": pdf, "preset": preset, "copies": copies, "account": account,
            "stop": stop, "cancel": cancel, "cls": cls, "type": jtype}


def expand_personalized(spec, opts, output_dir):
    """Prepare all recipient pages before any print dialog opens."""
    manifest = spec.get("recipients_file")
    if not manifest:
        return [spec]
    cls = str(spec.get("class") or "").upper()
    kind = str(spec.get("type") or spec.get("preset") or "auto").lower()
    if cls not in CLASSES or kind not in ("auto", "a4", "booklet"):
        raise RunError("個人化補印必須指定有效班別及 auto/a4/booklet")
    if kind == "auto":
        if spec.get("preset"):
            raise RunError("自動頁數模式不可同時指定 preset")
        kind = auto_print_type(spec["pdf"])
    if int(spec.get("copies") or 0) not in (0, 1):
        raise RunError("個人化文件已包含所有學生；不可指定多於1份")
    preset = "A4" if kind == "a4" else "Booklet"
    if spec.get("preset") not in (None, "", preset):
        raise RunError("個人化補印使用通用 A4 或 Booklet preset")
    account = CLASSES[cls]["account"]
    if spec.get("account") and resolve_account(spec["account"]) != account:
        raise RunError("個人化補印的共享賬戶與班別不同")
    # Force verified class account and exactly one copy per generated file.
    from personalize_pdf import load_recipients, build_jobs, PersonalizeError
    try:
        people = load_recipients(manifest, cls)
        files = build_jobs(spec["pdf"], people, output_dir, kind,
                           spec.get("sides") or "duplex", spec.get("font"),
                           spec.get("stamp_box"))
    except PersonalizeError as exc:
        raise RunError(str(exc)) from None
    out = []
    for path in files:
        item = dict(spec, pdf=str(path), preset=preset, copies=1, account=account,
                    **{"class": cls, "type": kind})
        # Do not carry the roster path or personal labels into job logs.
        item.pop("recipients_file", None)
        item["_personalized"] = True
        item["_recipient_count"] = len(people) if kind == "a4" else 1
        out.append(item)
    return out


def cleanup_personalized(job):
    """Only close/delete a generated local PDF once the job was submitted/cancelled."""
    if not job.get("_personalized"):
        return
    path = Path(job["pdf"])
    # The file title has a random token, so never close an unrelated user tab.
    w = pf.find_window(path.name) or pf.find_window(path.stem)
    if w:
        try:
            pf.focus(w["hwnd"])
            if pf.u.GetForegroundWindow() == w["hwnd"]:
                pf.send_combo("ctrl+w")
                wait_gone(path.stem, 3)
        except Exception:
            print("CLEANUP_WARN: 個人化分頁未能自動關閉")
    try:
        path.unlink()
    except OSError:
        print("CLEANUP_WARN: 本機個人化臨時檔需手動清理")
    try:
        path.parent.rmdir()
        path.parent.parent.rmdir()
    except OSError:
        pass


def run_job(spec, opts, shots, tag):
    r = resolve_spec(spec, opts)
    pdf, preset, copies, account = r["pdf"], r["preset"], r["copies"], r["account"]
    personal = bool(spec.get("_personalized"))
    result = {"pdf": "personalized.pdf" if personal else os.path.basename(pdf), "class": r["cls"], "type": r["type"],
              "preset": preset, "copies": copies, "account": account, "result": "?"}
    if personal:
        result["recipient_count"] = spec["_recipient_count"]

    # 1. 開 PDF
    subprocess.Popen([pf.CHROME, pdf])
    base = os.path.basename(pdf)
    w = wait_window(base, 15) or wait_window(os.path.splitext(base)[0], 3)
    if not w:
        raise RunError("Chrome 搵唔到已開啟的 PDF 分頁")
    pf.focus(w["hwnd"])
    time.sleep(opts.load_wait)

    # 2. Ctrl+P 預覽
    pf.send_combo("ctrl+p")
    time.sleep(opts.preview_wait)
    if not personal:
        shot_crop(os.path.join(shots, "1_preview_%s.png" % tag), (0, 0, 1920, 1080), pad=0)

    # 3. Ctrl+Shift+P 系統對話框
    pf.send_combo("ctrl+shift+p")
    sysw = wait_window(SYS_DIALOG, 12)
    if not sysw:
        raise RunError("等唔到系統列印對話框（Google Chrome - 列印）")
    time.sleep(2.0)  # 等對話框內容（「其他設定」連結）載入完成

    # 4. 其他設定 → Ricoh 列印喜好設定（失敗會重試）
    ric = None
    for _ in range(4):
        pf.focus(sysw["hwnd"])
        time.sleep(0.4)
        click_at(sysw["rect"], SYS_BASE, SYS_MORE_SETTINGS)
        ric = wait_window(RICOH, 3)
        if ric:
            break
    if not ric:
        raise RunError("等唔到「列印喜好設定」視窗")
    time.sleep(0.5)

    # 5. 快捷設定 tab + 點 preset
    pf.focus(ric["hwnd"])
    time.sleep(0.3)
    click_at(ric["rect"], RICOH_BASE, RICOH_TAB_QUICK)
    time.sleep(0.5)
    click_at(ric["rect"], RICOH_BASE, PRESETS[preset])
    time.sleep(0.7)

    # 6. 份數
    if copies > 0:
        click_at(ric["rect"], RICOH_BASE, RICOH_SPINBOX)
        time.sleep(0.3)
        pf.send_combo("ctrl+a")
        time.sleep(0.15)
        type_digits(str(copies))
        time.sleep(0.25)
        pf.send_combo("tab")
        time.sleep(0.35)

    shot_crop(os.path.join(shots, "2_ricoh_%s.png" % tag), ric["rect"], pad=0 if personal else 10)
    if r["stop"] == "ricoh":
        result["result"] = "STOPPED_AT_RICOH"
        return result

    # 7. 確定
    click_at(ric["rect"], RICOH_BASE, RICOH_OK)
    wait_gone(RICOH, 8)
    time.sleep(0.6)

    # 8. 系統對話框「列印」
    sysw = pf.find_window(SYS_DIALOG)
    if not sysw:
        raise RunError("確定之後搵唔返系統列印對話框")
    pf.focus(sysw["hwnd"])
    time.sleep(0.3)
    click_at(sysw["rect"], SYS_BASE, SYS_PRINT)

    # 9. PaperCut 彈窗
    pop = wait_window(POPUP, 15)
    if not pop:
        raise RunError("等唔到 PaperCut「打印任务通知」彈窗")
    time.sleep(0.6)
    pf.focus(pop["hwnd"])
    time.sleep(0.4)
    shot_crop(os.path.join(shots, "3_popup_%s.png" % tag), pop["rect"], pad=0 if personal else 10)
    if r["stop"] == "popup":
        result["result"] = "STOPPED_AT_POPUP"
        return result

    # 10. 快速選取及核實共享賬戶；避免記住上一次選項造成錯誤。
    pop = choose_shared_account(pop, account)
    shot_crop(os.path.join(shots, "4_account_%s.png" % tag), pop["rect"], pad=0 if personal else 10)

    # 11. 打印 / 取消
    if r["cancel"]:
        click_at(pop["rect"], POPUP_BASE, POPUP_CANCEL)
        ok = wait_gone(POPUP, 8)
        result["result"] = "CANCELLED" if ok else "CANCEL_FAILED"
        return result
    click_at(pop["rect"], POPUP_BASE, POPUP_PRINT)
    ok = wait_gone(POPUP, 10)
    result["result"] = "SUBMITTED" if ok else "ERROR_NOT_CLOSED"
    if not ok:
        raise RunError("按咗打印但彈窗冇關（closed=False）")
    return result


def preflight():
    for name in (POPUP, RICOH, SYS_DIALOG):
        w = pf.find_window(name)
        if w:
            raise RunError("發現未關閉嘅視窗「%s」— 可能上一個 job 未完成；請先人手處理再重跑" % w["title"])


def log_entry(path, entry):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError as e:
        print("LOG_WARN", e)


def main():
    ap = argparse.ArgumentParser(description="一鍵瑪利諾列印流程")
    ap.add_argument("pdf", nargs="?", default=None)
    ap.add_argument("--batch", default=None, help="批次清單 JSON")
    ap.add_argument("--class", dest="cls", default=None, help="班別 1C/1D/2A/2C/2D/3C/3D")
    ap.add_argument("--type", dest="jtype", default=None, choices=["auto", "a4", "booklet"], help="預設 auto（1–2 頁 A4，3 頁以上 Booklet）；可手動覆蓋")
    ap.add_argument("--preset", default=None)
    ap.add_argument("--copies", type=int, default=0)
    ap.add_argument("--account", default=None)
    ap.add_argument("--recipients-file", default=None, help="本機 UTF-8 欠交名單 JSON（個人化補印）")
    ap.add_argument("--sides", choices=["simplex", "duplex"], default="duplex", help="A4 分頁方式；未確認單面時用 duplex")
    ap.add_argument("--font", default=None, help="可嵌入的中文字型路徑（選填）")
    ap.add_argument("--stamp-box", nargs=4, type=float, default=None, metavar=("X", "Y", "W", "H"), help="已核實空白姓名欄，頁面左上原點，pt")
    ap.add_argument("--prepare-only", default=None, metavar="NEW_DIR", help="只生成個人化 PDF 到新資料夾，不啟動任何列印")
    ap.add_argument("--stop", choices=["ricoh", "popup", "end"], default="end")
    ap.add_argument("--cancel", action="store_true", help="測試：揀完賬戶按取消")
    ap.add_argument("--shots", default="")
    ap.add_argument("--log", default="")
    ap.add_argument("--load-wait", type=float, default=1.8)
    ap.add_argument("--preview-wait", type=float, default=2.6)
    opts = ap.parse_args()

    shots = opts.shots or os.path.join(tempfile.gettempdir(), "maryknoll-print-shots")
    os.makedirs(shots, exist_ok=True)
    logp = opts.log or os.path.join(os.environ.get("LOCALAPPDATA", tempfile.gettempdir()),
                                    "maryknoll-print", "print-log.jsonl")

    if opts.batch:
        if opts.recipients_file:
            raise RunError("批次模式的 recipients_file 必須逐個 job 指定")
        with open(opts.batch, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        jobs = data.get("jobs", data) if isinstance(data, dict) else data
        defaults = {k: getattr(opts, k) for k in ("cls", "jtype", "preset", "account", "stop", "cancel")}
        if opts.preset or opts.account or opts.copies:
            print("WARN: --batch 模式下頂層 --preset/--copies/--account 會被忽略，請寫喺每個 job")
        jobs = [dict(j) for j in jobs]
    else:
        if not opts.pdf:
            raise SystemExit("要俾 pdf 路徑，或用 --batch jobs.json")
        jobs = [{"pdf": opts.pdf, "class": opts.cls, "type": opts.jtype, "preset": opts.preset,
                 "copies": opts.copies, "account": opts.account, "stop": opts.stop, "cancel": opts.cancel,
                 "recipients_file": opts.recipients_file, "sides": opts.sides,
                 "font": opts.font, "stamp_box": opts.stamp_box}]

    has_personal = any(job.get("recipients_file") for job in jobs)
    if opts.prepare_only and (not jobs or not all(job.get("recipients_file") for job in jobs)):
        raise RunError("--prepare-only 需要每個 job 都有 recipients_file")
    if has_personal:
        if opts.prepare_only:
            root = Path(opts.prepare_only)
            try:
                root.mkdir(parents=True, exist_ok=False)
            except OSError:
                raise RunError("--prepare-only 必須指定未存在的新資料夾") from None
        else:
            root = Path(tempfile.mkdtemp(prefix="maryknoll-personalized-"))
        expanded = []
        try:
            for i, job in enumerate(jobs, 1):
                expanded.extend(expand_personalized(job, opts, root / ("job-%03d" % i)))
        except Exception:
            print("PREPARE_FAILED: 未提交任何列印；檢查本機臨時資料夾")
            raise
        jobs = expanded
        if opts.prepare_only:
            print("PREPARED", len(jobs), "job(s); no printer opened:", str(root))
            return
        if len(jobs) > 1 and any((j.get("stop") or opts.stop) != "end" for j in jobs):
            raise RunError("多份個人化工作不可停在中途；請使用 --prepare-only 或 --cancel")

    preflight()

    results = []
    try:
        for i, job in enumerate(jobs, 1):
            tag = time.strftime("%H%M%S") + ("_%d" % i if len(jobs) > 1 else "")
            print("=== JOB %d/%d: %s ===" % (i, len(jobs), os.path.basename(job.get("pdf", "?"))))
            res = run_job(job, opts, shots, tag)
            res["ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
            results.append(res)
            log_entry(logp, res)
            print("RESULT", json.dumps(res, ensure_ascii=False))
            if res["result"] in ("SUBMITTED", "CANCELLED"):
                cleanup_personalized(job)
            if res["result"] not in ("SUBMITTED", "CANCELLED", "STOPPED_AT_RICOH", "STOPPED_AT_POPUP"):
                raise RunError("job 結果異常: %s" % res["result"])
            if i < len(jobs):
                time.sleep(1.5)
    finally:
        prune_shots(shots)
    if has_personal and root.exists():
        print("NOTICE: 未完成或停在中途的個人化檔案只在本機暫存，完成後請清理。")
    print("=== SUMMARY %d/%d done ===" % (len(results), len(jobs)))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except RunError as e:
        print("ERROR:", e, file=sys.stderr)
        sys.exit(2)
    except Exception as e:  # noqa: BLE001
        print("ERROR:", type(e).__name__, e, file=sys.stderr)
        sys.exit(1)
