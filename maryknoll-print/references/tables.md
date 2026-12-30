# 對照資料（classes / presets / 共享賬戶）

最後更新：2026-12-30（由用戶確認）

## 1. 班別 → 科目 → 人數 → Ricoh preset → PaperCut 賬戶

| 班 | 科目 | 人數 | A4 preset | Booklet preset | PaperCut 賬戶 |
|---|---|---|---|---|---|
| 1C | 電腦 CL | 31 | `1C CL 31ppl` | `Booklet` + 份數 31 | `CLI13` |
| 1D | 電腦 CL | 33 | `1D CL 33ppl` | `Booklet` + 份數 33 | `CLI14` |
| 2A | 電腦 CL | 33 | 無 → `A4` + 份數 33 | `Booklet` + 份數 33 | `CLI21` |
| 2C | 數學 MATH | 24 | `2C MATH 24ppl` | `2C BOOKLET MATH` | `Maths27/Maths272` |
| 2D | 數學 MATH | 31 | `2D MATH 31ppl` | `Booklet` + 份數 31 | `Maths24` |
| 3C | 電腦 CL | 32 | `3C CL 32ppl` | `Booklet` + 份數 32 | `CLI33` |
| 3D | 電腦 CL | 33 | `3D CL 33ppl` | `Booklet` + 份數 33 | `CLI34` |

- 7 班，合共 217 人。
- 科目：電腦 CL = 1C、1D、2A、3C、3D（5 班，162 人）；數學 MATH = 2C、2D（2 班，55 人）。**2A 是電腦，不是數學。**
- 用戶確認過：booklet 冇為每班設專用 preset，所以非 2C 的班要「Booklet preset + 份數＝該班人數」。

## 2. Ricoh「快捷設定」全部 preset（共 11 個，3 行）

| 位置 | 名稱 | 用途 |
|---|---|---|
| 第 1 行第 1 個 | `原廠預設值` | 唔用 |
| 第 1 行第 2 個 | `A4` | 少量 A4 列印必點；2A A4 都用佢再改份數 |
| 第 1 行第 3 個 | `Booklet` | 通用 booklet（配合手動份數） |
| 第 1 行第 4 個 | `A5 必做` | 用戶自訂（內容不詳，勿亂用） |
| 第 2 行第 1 個 | `2C BOOKLET MATH` | 2C 數學 booklet（24 份） |
| 第 2 行第 2 個 | `1C CL 31ppl` | 1C 電腦 A4 |
| 第 2 行第 3 個 | `1D CL 33ppl` | 1D 電腦 A4 |
| 第 2 行第 4 個 | `3D CL 33ppl` | 3D 電腦 A4 |
| 第 3 行第 1 個 | `3C CL 32ppl` | 3C 電腦 A4 |
| 第 3 行第 2 個 | `2D MATH 31ppl` | 2D 數學 A4 |
| 第 3 行第 3 個 | `2C MATH 24ppl` | 2C 數學 A4 |

## 3. PaperCut 共享賬戶（下拉清單順序，共 16 個）

```
1  Admin-MATHS
2  Admin-CLI
3  Admin-EXAM
4  Admin-STA-ALLT
5  Admin-STEAM
6  CLI13          1C 電腦
7  CLI14          1D 電腦
8  CLI15          中一全年級
9  CLI21          2A 電腦
10 CLI25          中二全年級
11 CLI33          3C 電腦
12 CLI34          3D 電腦
13 CLI35          中三全年級
14 Maths24        2D 數學
15 Maths25        整個中二（數學）
16 Maths27/Maths272   2C 數學（分組：父帳戶 Maths27 / 子帳戶 Maths272）
```

命名規則（用戶確認）：
- 尾數 **5 = 全年級**（CLI15 中一、CLI25 中二、CLI35 中三、Maths25 整個中二）。
- CLI + 兩位數 = 年級 + 班（A=1、C=3、D=4）：13=1C、14=1D、21=2A、33=3C、34=3D。
- Maths24 = 2D；Maths272 = 2C（因分組，清單顯示為 `Maths27/Maths272`）。
- `Admin-*`：MATHS 數學科組、CLI 電腦科組、EXAM 考試、STA-ALLT 全體教職員、STEAM STEAM 組。

## 4. 常見指令 → 做法

| 用戶講 | preset | 份數 | 共享賬戶 |
|---|---|---|---|
| 「印 2C 數學 booklet」 | `2C BOOKLET MATH` | 24（核對） | `Maths27/Maths272` |
| 「印 2D 數學 booklet」 | `Booklet` | 31 | `Maths24` |
| 「印 1C 數學 Ex2.1 A4」（少量） | `A4` | 1（或講明份數） | 未講 → 問用戶（多數係科組／班別賬戶） |
| 「印 2A CL booklet」 | `Booklet` | 33 | `CLI21` |
| 「印 1C CL booklet」 | `Booklet` | 31 | `CLI13` |

> 份數：用戶講「多印幾份」（例如欠交補印）→ 份數＝欠交人數，preset 仍用該班 preset 或 `A4`，份數手動改。
