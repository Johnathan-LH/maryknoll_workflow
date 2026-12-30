# Maryknoll Workflows

瑪利諾中學個人教學及行政工作流程的版本管理庫（公開分享版，供同事參考）。

## 工作流索引

| 工作流 | 用途 | 入口 |
| --- | --- | --- |
| `maryknoll-print` | Windows 文件列印、Ricoh 預設及 PaperCut 共享賬戶 | [SKILL.md](maryknoll-print/SKILL.md) |

每個工作流使用獨立資料夾，保留 `SKILL.md`、實際需要的 `scripts/` 和 `references/`，方便日後更新及回滾。

## 使用方式

先閱讀對應流程的 `SKILL.md`，再按當前指示和授權操作。列印流程適用於已連線的 Windows 電腦及已設定的印表機；若用戶要求停在列印介面，勿提交。實際列印前核對文件、份數、印表機及收費賬戶。

列印流程提供一鍵模式（約 30 秒／份）：

```bash
python maryknoll-print/scripts/run_print.py "<pdf 完整路徑>" --preset A4 --copies 4 --account Maths272
```

v1.1.2 預設按已核實學生版原 PDF 頁數選擇 A4（1–2 頁）／Ricoh Booklet（3 頁以上），明確 `--type a4`／`--type booklet` 可覆蓋。個人化模式保留每人獨立 Booklet，欠交名單以現行原生 Google Sheets 為準；不公開任何成績簿 ID 或學生資料。保留 v1.1.1 的 PaperCut 精確帳戶核對。

每次功能更新均在 [CHANGELOG.md](CHANGELOG.md) 記錄版本、變更及驗證結果。

詳細參數（`--cancel` 測試、`--stop ricoh|popup`、`--shots`）見 `maryknoll-print/SKILL.md`。

本庫為公開分享版本，方便同事參考及自行調整。內容包含本校（瑪利諾中學）的印表機名稱、Ricoh 快捷設定名稱、PaperCut 共享賬戶代碼及班別人數等校內資訊；請勿加入學生個資、密碼、API 金鑰或實際列印文件。此處存放的是 agent 工作流，而不是 GitHub Actions 自動執行任務。

不同電腦的路徑、印表機及賬戶可能不同，使用前請先核對 `references/tables.md` 及 `references/ui-map.md`，按自己環境調整。
