---
name: maryknoll-print
description: 瑪利諾中學教師的影印／列印工作流（Windows 桌面自動化）。當用戶說「印／打印／列印」G:\我的雲端硬碟\!Maryknoll 內 MATH（數學）或 ICT 的檔案，或說「印 booklet」、要 A4 少量列印、要查某班要印幾份、要揀 PaperCut 共享賬戶時使用。流程：Chrome 開 PDF → Ctrl+P → Ctrl+Shift+P → 系統列印對話框「其他設定」→ Ricoh「列印喜好設定」快捷設定揀 preset 及份數 → 確定 → 列印 → PaperCut「打印任务通知」揀「向共享账户收费」+ 對應共享賬戶 → 列印。
agent_created: true
---

# 瑪利諾中學列印工作流

## 鐵律（每次都必須遵守）

- **不要移動、改名或刪除任何檔案**（用戶會對同一份檔案打印很多次，`!exe` 內的檔案要保留）。
- 固定用 mono 印表機：`Ricoh_Printer_Mono`（系統對話框顯示 `printserver\Ricoh_Printer_Mono`）。唔好用 Color。
- 到達 Ricoh「列印喜好設定」後，**一定要在「快捷設定」分頁點一個 preset**，唔可以乜都唔點：
  - 只印少量 A4 → 點 `A4`。
  - 班別 A4 → 點該班 preset。
  - Booklet → 2C 用 `2C BOOKLET MATH`；其他班用 `Booklet`。
- 最後 PaperCut 彈窗必須揀 **「向共享账户收费」**，再揀正確共享賬戶；**絕不可用「向我的个人账户收费」**。
- 用戶叫「打印」＝ 完成整個流程（包括 PaperCut 揀賬戶後按「列印」）。只有用戶明確話「停在……」「畀我睇先」才中途停低。
- 每個 dialog 動作前後用截圖核對；唔肯定就停低問用戶，唔好亂按。

## 班別對照表（2026-12-30 用戶確認）

| 班 | 科目 | 人數 | Ricoh 快捷設定 preset | PaperCut 共享賬戶 |
|---|---|---|---|---|
| 1C | 電腦 CL | 31 | `1C CL 31ppl` | `CLI13` |
| 1D | 電腦 CL | 33 | `1D CL 33ppl` | `CLI14` |
| 2A | 電腦 CL | 33 | **無 preset** → `A4`／`Booklet` + 手動設份數 33 | `CLI21` |
| 2C | 數學 MATH | 24 | `2C MATH 24ppl`；booklet → `2C BOOKLET MATH` | `Maths27/Maths272` |
| 2D | 數學 MATH | 31 | `2D MATH 31ppl` | `Maths24` |
| 3C | 電腦 CL | 32 | `3C CL 32ppl` | `CLI33` |
| 3D | 電腦 CL | 33 | `3D CL 33ppl` | `CLI34` |

- 7 班共 217 人。電腦 CL：1C、1D、2A、3C、3D；數學 MATH：2C、2D（**2A 是電腦，不是數學**）。
- 通用 preset：`原廠預設值`、`A4`、`Booklet`、`A5 必做`。
- 全年級賬戶：`CLI15`（中一）、`CLI25`（中二）、`CLI35`（中三）、`Maths25`（整個中二）。完整賬戶清單見 `references/tables.md`。
- 份數：A4 班別 preset 已包該班人數（揀完要核對份數＝人數，唔啱就手動改）；booklet 份數＝該班人數。

## 檔案位置

- 數學：`G:\我的雲端硬碟\!Maryknoll\MATH\`（待印檔案多在 `MATH\!exe\`；PDF、doc 等）
- ICT：`G:\我的雲端硬碟\!Maryknoll\ICT\`（按 F1/F2/F3 等分資料夾）
- 用戶講「數學 ex1.1」→ 在 `MATH\!exe\` 找檔名含 `Ex1.1` 的 PDF（例：`Ex1.1 (8, 10, 12, 19, 21).pdf`）。

## 一鍵模式（首選，約 30 秒一個 job）

```bash
# 首選：用班別簡寫，自動對應 preset／份數／賬戶
python scripts/run_print.py "<已核實學生版 PDF>" --class 3D                  # 預設 auto：按原 PDF 頁數
python scripts/run_print.py "<pdf 完整路徑>" --class 2C --type booklet
python scripts/run_print.py "<pdf 完整路徑>" --class 2C --type a4 --copies 4     # 欠交補印（指定份數）
python scripts/run_print.py "<pdf 完整路徑>" --class 1C --type a4               # 全班 A4
# 舊式：直接指定
python scripts/run_print.py "<pdf>" --preset A4 --copies 1 --account Maths272
# 批次
python scripts/run_print.py --batch jobs.json
```

- **班別簡寫規則**（`--class` + `--type`）：
  - 未指定 `--type`／`--preset`（或指定 `--type auto`）讀取已核實的學生版原 PDF 頁數：1–2 頁 A4，3 頁以上 Booklet。特別情況以明確 `--type a4`／`--type booklet` 或手動 preset 覆蓋；auto 不可同時指定 preset。PDF 加密、零頁或不能讀取即停，不猜頁數。
  - `--type a4` 唔加 `--copies` → 用該班 A4 preset（1C/1D/2C/2D/3C/3D）；2A 冇 preset → 自動用 `A4` + 份數 33。
  - `--type a4 --copies N` → **用通用 `A4` preset + 手動份數 N**（少量 A4 必點 A4，用戶指示）。
  - `--type booklet` 唔加 `--copies` → 2C 用 `2C BOOKLET MATH`；其他班用 `Booklet` + 份數＝該班人數。
  - `--type booklet --copies N` → 用 `Booklet` + 份數 N。
  - 賬戶自動跟班別（2C→`Maths27/Maths272`、2D→`Maths24`、1C→`CLI13`、1D→`CLI14`、2A→`CLI21`、3C→`CLI33`、3D→`CLI34`）；亦可 `--account` 覆蓋。
- 會自動完成：開 PDF → Ctrl+P → Ctrl+Shift+P → 其他設定 → 快捷設定分頁 → 點 preset → 設份數 → 確定 → 列印 → PaperCut 彈窗 → 點「向共享账户收费」→ 快速辨認已選共享賬戶；若已知，按差值 Up/Down；未知則 Home 歸位再定位 → 核實實際賬戶、共享模式及「打印」掣藍色外框→ 按打印。
- **安全機制**：
  - 開跑前檢查：若「打印任务通知」「列印喜好設定」「Google Chrome - 列印」仍開住（上一個 job 未完成）→ 即停並報錯，唔會誤用舊彈窗。
  - 座標按視窗實際尺寸比例換算（基準 802×636／448×327／866×741），改顯示縮放都啱。
  - 按打印前確認實際賬戶和班別一致、共享模式選中、打印掣藍色外框啟用。任何一項未能核實即停低報錯，保留原彈窗，不重新提交。
- **批次**：`jobs.json` = `{"jobs":[{"pdf":"...","class":"2C","type":"a4","copies":4}, ...]}`；每個 job 可覆蓋 class/type/preset/copies/account；失敗即停；完成印 `SUMMARY n/n done`。
- 核對截圖（預設 `%TEMP%\maryknoll-print-shots\`，自動只留最新 40 張）：`1_preview`、`2_ricoh`（preset＋份數；⚠️ 改咗份數後 preset 格可能唔再反白，要睇左邊「目前設定」同預覽圖）、`3_popup`（揀之前）、`4_account`（揀之後）。**完成後必須查看 `2_ricoh` 同 `4_account` 兩張圖確認無錯**。
- 紀錄：每次 job 自動 append 一行 JSONL 到 `%LOCALAPPDATA%\maryknoll-print\print-log.jsonl`（時間、pdf、班別、preset、份數、賬戶、結果）；可用 `--log` 改路徑。
- 測試／唔想真印：加 `--cancel`（揀完賬戶按「取消」）；只去到某一步：`--stop ricoh`（列印喜好設定，未按確定）或 `--stop popup`（PaperCut 彈窗，未揀賬戶）。
- 成功輸出：`RESULT {... "result": "SUBMITTED" ...}`；`CANCELLED`＝測試模式。
- 若 `run_print.py` 中途報錯（例如等唔到視窗），用下面「逐步模式」接手；視窗可能仍開住，先睇 `wins`。



## PaperCut 快速選賬戶及防誤收費（v1.1.1）

- PaperCut 可能保留上次選項，不能假設每次都在清單第一項。新腳本先用本機 account label 指紋判斷目前賬戶：若已正確，不打開下拉；若認得另一已選賬戶，用相對 Up/Down 次數；認不得就 Home 歸位再按清單索引。
- 提交前只裁切賬戶文字，用本機指紋匹配；未見過的賬戶以 Windows 離線 OCR 精確匹配（不作模糊猜測）。確認所得賬戶必須與預期完全一致，且選中了共享 radio、按鈕啟用；如辨認到不同賬戶，只從該已核實位置修正一次；未能核實就停止，不按打印。指紋快取只保存雜湊及已核實共享賬戶代碼於本機 `%LOCALAPPDATA%\maryknoll-print\account-fingerprints.json`，不包含學生資料、不上 GitHub。
- 若首次 OCR 辨認不到而停低，檢查當前 PaperCut 彈窗、選擇正確賬戶，核對文件頁數後完成現有工作，不能直接重跑造成雙重打印。不要為了加速停用精確賬戶核對。首次使用有現場打印驗證需求時，依照使用者指示驗證。

## 個人化欠交補印（v1.1.0，2026-12-30）

當用戶要求欠交補印並印出班別、學號和姓名，必須先從當前原生 Google Sheets 成績簿唯讀核實同一班、同一作業的真正欠交者（舊 `.xlsx` 只係 Backup 歷史紀錄，不可當現行資料）（0 分算已評分；未上課、未布置、待確認、退學者不印）。以班別＋學號核對，名單使用本機私有暫存 JSON，**不要將學生姓名、學號、名單、個人化 PDF 或含學生資料的截圖加入此公開 repo**。現行名單與文件匹配由 agent 依最新情況核實；下列固定全班 preset 的人數只是預設參考，不是欠交人數。

### 現行成績來源及學生版核對（v1.1.2）

- 先透過已授權的 Google Drive／Sheets 連接查「七班功課總覽」私有文件，按班別及學期開啟當前原生 Google Sheets 成績簿（以 MIME type `application/vnd.google-apps.spreadsheet` 及當前來源確認）。舊 Excel 在 Backup，只留作歷史參考。總覽的欠交數是索引，真正名單必須由當前來源核實；成績簿唯讀，不因打印而修改。
- 按實際具名作業、在籍名單及學生列核實，0 分是已評分；未布置、未上課、退學、未知公式或錯誤、不能確認的組別／教材版本不得推定欠交。明確指定學生補印（不一定欠交）則只核對指定班別學號及姓名。只在本機短暫產生 recipients JSON；不將 Drive/Sheets 私有連結、ID、學生資料、令牌、真實輸出或截圖放進公開 repo。
- 核實實際學生版 PDF 的頁數與內容，排除教師答案、參考答案及評分準則；混合版本只可抽取已核實學生頁面到另一份學生版，不改原教材。不能確認學生版就不打印。
- `--type auto` 依「單位學生原稿」的頁數判斷，並非合併後總頁數。Booklet 應保留正常 A4 原稿頁序（不自行拼 A3）；逐人獨立 PDF、每個 job 一份，由 Ricoh Booklet 預設負責紙張、雙面拼頁及釘裝。若預設未經現場驗證，核對 Ricoh 設定與實體成品。

本機 JSON 格式（僅虛構例子；實際名單只存在本機暫存）：

```json
{"recipients":[{"class":"2C","number":901,"name":"測試甲"},{"class":"2C","number":902,"name":"測試乙"}]}
```

```bash
# 先生成供本機核對，不啟動 Chrome 或打印機（指定未存在的新輸出資料夾）
python scripts/run_print.py "<學生版PDF>" --class 2C --type a4 --recipients-file "<本機暫存名單.json>" --sides simplex --prepare-only "<新本機輸出資料夾>"
# 已確認 A4 preset 為單面，正式補印
python scripts/run_print.py "<學生版PDF>" --class 2C --type a4 --recipients-file "<本機暫存名單.json>" --sides simplex
# 不確定單雙面用預設 duplex；奇數頁只在不同學生之間加空白頁以免共用一張紙
python scripts/run_print.py "<學生版PDF>" --class 2C --type a4 --recipients-file "<本機暫存名單.json>"
# v1.1.2：預設 auto；先確認學生版原稿，再由頁數選 A4/Booklet
python scripts/run_print.py "<學生版PDF>" --class 3D --recipients-file "<本機暫存名單.json>"
# booklet 每位學生一個獨立 job，不能合併成一冊
python scripts/run_print.py "<學生版PDF>" --class 2C --type booklet --recipients-file "<本機暫存名單.json>"
```

- 依照 `--type`（可省略，預設 `auto`）自動用通用 A4 / Booklet、對應班別共享賬戶；**每個產生的 PDF 強制只印 1 份**，不要加原先欠交人數的 `--copies N`（N>1 會拒絕）。A4 合併所有學生；booklet 每人一冊，故逐 job 處理 PaperCut。
- 每頁嵌入可選取的班別、學號、姓名文字；使用本機可嵌入的繁體中文字型，缺字／PDF 加密／重複學號／班別錯誤即停止。原教材不修改。若有確認可容納整段文字的原姓名空白欄，可指定 `--stamp-box X Y W H`（頁面可見區左上角原點，pt）；腳本只在實際渲染空白且文字放得下時使用，否則選上方空白位置或留出38pt標頭，原內容等比縮放、不遮題。
- 批次 JSON 的 job 可有 `recipients_file`（絕對本機路徑）、`sides`、`stamp_box`、`font`；未指定 recipients_file 的普通列印工作流程不變。可用 `--font` 選本機可嵌入 TrueType 字型。
- 個人化模式不儲存含姓名的全頁預覽截圖；只保存 Ricoh/PaperCut 對話框的精確裁切，勿將截圖或實際 PDF 上傳。列印紀錄只含一般檔名、班別、賬戶、份數及人數，沒有名字和學號。成功提交／取消後嘗試關閉該唯一暫存 PDF 分頁並清理自己產生的 PDF；停止在中途或錯誤時檔案可能保留在本機，先處理原工作不要重印。Agent 完成後亦須清理自己建立的本機暫存名單（絕不可刪除原 Excel 或原 PDF）。
- `--prepare-only` 產物留於指定本機新資料夾；只在合適私有環境檢閱，完成後清理。依賴 `pypdf`、`reportlab`、`pypdfium2`、`Pillow`，需有可嵌入中文字型。未具依賴時依 requirements-personalize.txt 安裝後再執行。
- 離線測試：在 scripts 資料夾執行 `python -m unittest discover -v`。測試只使用虛構姓名，不會打印。實體 Ricoh / PaperCut 運作仍要在第一次真實列印時核對。


## 逐步模式（備用；run 失敗或版面有變時用）

1. **開檔**：`python scripts/print_flow.py open "<pdf 完整路徑>"`（用 Chrome 開；會開新分頁）。等 3–4 秒，截圖確認 PDF 載入。
2. **列印預覽**：`python scripts/print_flow.py key ctrl+p`，等 2–3 秒，截圖確認目的地係 `Ricoh_Printer_Mono`。
3. **系統列印對話框**：`python scripts/print_flow.py key ctrl+shift+p`，等 2–3 秒，應出現 `Google Chrome - 列印` 視窗（class `ApplicationFrameWindow`），印表機 `Ricoh_Printer_Mono`。⚠️ 視窗出現後要再等約 2 秒先好點「其他設定」（內容未載入完點咗會無反應）。
4. **開 Ricoh 設定頁**：`python scripts/print_flow.py clickwin "Google Chrome - 列印" 63 439`（即「其他設定」連結）。等 1–2 秒，出現 `列印喜好設定` 視窗（802×636）。
5. **揀 preset**：在 `列印喜好設定` 視窗按 `references/ui-map.md` 的座標點擊目標 preset（預設打開就是「快捷設定」分頁）。截圖確認左邊「目前設定」及反白正確。
6. **設份數**（如需要）：在「份數」輸入框改成班人數（booklet 或 2A）。截圖確認。
7. **確定**：`列印喜好設定` 按「確定」→ 返回系統對話框。
8. **列印**：系統對話框按「列印」。
9. **PaperCut 彈窗**：等 2–4 秒，出現 `打印任务通知`（`pc-client.exe`）。確認文件名、打印機、頁數。
10. **揀共享賬戶**：確保選中「向共享账户收费」→ 打開「账户」下拉 → 捲動／點選對應賬戶 → 截圖確認賬戶名顯示正確 → 按「列印」（揀咗賬戶後才會啟用）。完成後彈窗消失，工作進入佇列。

細節座標、視窗標題、下拉清單順序、常見陷阱：見 `references/ui-map.md`。
完整賬戶／preset 資料：見 `references/tables.md`。

## 批次打印

- 逐個檔案重複上面 1–10 步（每個 PDF 一個 job、一個 PaperCut 彈窗）。
- 每個 job 的 preset／份數／賬戶按該檔所屬班別決定；唔清楚就問。
- 完成後回報每個檔案的：班別、preset、份數、共享賬戶、頁數（彈窗顯示）。

## 常見出錯

- WorkBuddy 視窗每次 tool call 會搶前台：腳本會先 `SetForegroundWindow` 再操作；若焦點唔啱，重新執行該步。
- Chrome 列印預覽係同一個 Chrome 視窗內；`Ctrl+Shift+P` 彈出的系統對話框才是獨立視窗 `Google Chrome - 列印`。
- `列印喜好設定` 關閉／確定後，系統對話框仍在；唔好重複按 `Ctrl+Shift+P`。
- 見 `列印喜好設定` 出現「登錄目前設定…」灰掉（preset 已改）係正常。
