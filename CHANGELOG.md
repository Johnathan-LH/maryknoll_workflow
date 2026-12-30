# 更新記錄 / Changelog

每次功能更新在此記錄版本、日期、變更、相容性和驗證。公開 repo 只保存工作流程式、文件及虛構測試，禁止保存學生資料或打印成品。

## v1.1.0 — 2026-12-30

### 新增
- `maryknoll-print/scripts/personalize_pdf.py`：本機名單驗證、繁體中文字型嵌入，每頁直接加入班別／學號／姓名；使用已核實的空白姓名欄、上方空白區或保留標頭空間（不遮住原教材內容）。
- `run_print.py` 新增 `--recipients-file`、`--prepare-only`、`--sides`、`--stamp-box`、`--font`；批次亦支援個人化。
- A4 合併成一項列印工作，強制一份；未核實單面時用雙面安全分頁，奇數頁於不同學生之間加空白頁。Booklet 每位學生分開成冊。
- 原本普通列印、Ricoh 及 PaperCut 共享賬戶對應保留。個人化模式省略全頁預覽截圖、避免姓名出現在 job 紀錄，完成後清理自己產生的暫存 PDF。
- 新增 Python 依賴說明、虛構名單測試、公開 repo 忽略實際 PDF 及本機名單檔。

### 驗證
- T61 Windows、現有 Python 執行 `python -m unittest discover -v`：12/12 通過（中文字型真嵌入、原檔雜湊不變、雙面分頁、booklet 分離、錯誤名單及份數/帳戶阻擋、普通列印相容性）。
- `--prepare-only` 用虛構名單成功生成及渲染兩頁文件；沒有真實學生資料、沒有提交實體印表機工作。實際打印的紙張與共享賬戶仍須在首次使用時核對。

## v1.0.0 — 2026-12-30

- 建立 Maryknoll Workflows 庫及首個 `maryknoll-print` 工作流；Chrome PDF → Ricoh Windows 列印偏好 → PaperCut 共享賬戶。
- 新增班別／預設／賬戶對照、批次與一鍵模式、停止位置及取消測試；保留列印記錄。
