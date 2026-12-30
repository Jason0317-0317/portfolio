[English](README.en.md) | 中文

# 製造業生產績效儀表板（Power BI）

用微軟公開的 AdventureWorks 資料，建立從工單、工序到報廢與交期的生產管理儀表板。回答三個現場每天會問的問題：**這個月做得到嗎？哪裡在延遲？報廢出在哪？**

![零件生產日報表](docs/images/part_daily.png)

> 圖片由 [`scripts/render_preview.py`](scripts/render_preview.py) 讀取報表定義檔並以 pandas 計算後繪製，外觀與 Power BI Desktop 會略有差異。

## 主要發現

資料範圍為 2022 年 6 月至 2025 年 5 月 16 日，共 69,431 張完工工單。

1. **延遲全部來自有途程的工單。** 需要經過工作站的工單準時率只有 46.7%；沒有途程的工單則是 100%。
2. **交期設定是可能原因。** 每張工單的交期都是開工後 11 天，但有途程的工單平均要 15.5 天才完工。若交期改為 20 天，以同一批歷史資料回算，準時率會是 82.7%。這只代表承諾變得實際，並不表示生產變快。
3. **報廢集中在大批量工單。** 超過 1,000 件的工單只占 1.1%，卻占報廢量的 82.2%；它們也占投入量的 72.7%，所以優先從這些工單改善，影響最大。

AdventureWorks 是示範用的虛構資料，以上結論用來展示分析方法，不代表真實工廠。

## 報表頁面

共 12 頁。

| 頁面 | 用途 |
|---|---|
| [零件生產日報表](docs/images/part_daily.png) | 本月目標、累積進度與近 7 日明細 |
| [零件歷史資料](docs/images/part_history.png) | 依年月查詢產量、準時率與報廢原因（由按鈕進入） |
| [成車生產日報表](docs/images/bike_daily.png) | 同零件日報，對象為自行車成車 |
| [成車歷史資料](docs/images/bike_history.png) | 同零件歷史資料（由按鈕進入） |
| [組裝日報表](docs/images/assembly.png) | 組裝工作站的工時、工序準時率與成車組裝明細 |
| [成形焊接日報表](docs/images/forming.png) | 成形、焊接工作站的工時與工序準時率 |
| [表面處理日報表](docs/images/finishing.png) | 拋光、塗裝工作站的工時與工序準時率 |
| [在製工單彙總表](docs/images/wip.png) | 基準日的在製工單，區分逾期與未逾期 |
| [投產工單彙總表](docs/images/released.png) | 近 6 個月投產量，依途程類型與產品子類別展開 |
| [延遲工單統計](docs/images/late.png) | 延遲工單的月趨勢與延遲天數區間 |
| [延遲工單明細](docs/images/late_detail.png) | 近 7 日延遲完工的工單清單（由按鈕進入） |
| [報廢工單統計](docs/images/scrap.png) | 近 12 個月報廢工單與原因明細 |

![零件歷史資料](docs/images/part_history.png)

![成形焊接日報表](docs/images/forming.png)

![在製工單彙總表](docs/images/wip.png)

![延遲工單統計](docs/images/late.png)

## 資料模型

```mermaid
erDiagram
    日期 ||--o{ 工單 : "完工日（作用中）；開工日、到期日（非作用中）"
    產品 ||--o{ 工單 : 產品ID
    報廢原因 ||--o{ 工單 : 報廢原因ID
    延遲區間 ||--o{ 工單 : 延遲區間
    日期 ||--o{ 工序 : 實際完工日
    產品 ||--o{ 工序 : 產品ID
    工作站 ||--o{ 工序 : 工作站ID
```

兩張事實表（工單 72,591 筆、工序 67,131 筆）共用日期與產品維度。

## 設計重點

- **基準日參數**：範例資料停在 2025 年，因此用 `AsOfDate` 取代 `TODAY()`。改一個參數，所有「本月」「近 7 日」都會跟著移動。
- **多重日期**：產量依完工日計算，投產量以 `USERELATIONSHIP` 切換到開工日，在製品則取基準日當天已開工、未完工的工單。
- **目標規則透明**：資料沒有生產目標，因此以近 12 個月平均入庫量加 10% 計算，成長率可由參數調整。
- **知道資料的限制**：原始資料的計畫成本與實際成本完全相同，每個工作站的單次工時也固定，所以沒有做成本差異或效率分析，避免得出沒有意義的數字。
- **可驗證**：每個數值量值都用 pandas 獨立重算，[對帳表](docs/validation.md)可用來核對 Power BI 的結果。

46 個量值的完整公式見 [docs/measures.md](docs/measures.md)。

## 開啟方式

1. 下載專案，用 Power BI Desktop 開啟 `pbip/ManufacturingDashboard.pbip`（較舊的版本需先啟用 PBIP、PBIR、TMDL 預覽功能）。
2. 在「轉換資料 → 編輯參數」將 `DataFolder` 改為本機 `data/model` 資料夾的完整路徑，結尾不加反斜線。
3. 按「重新整理」。

重新產生資料與執行測試：

```bash
pip install -r requirements.txt
```

```bash
python scripts/prepare_data.py
```

```bash
pytest -q
```

## 專案結構

```text
pbip/       Power BI 專案（PBIR 報表、TMDL 語意模型）
data/raw/   AdventureWorks 原始檔
data/model/ 星型模型 CSV
scripts/    資料處理、指標計算、對帳與預覽圖
tests/      資料品質、欄位參照與指標測試
docs/       量值說明、對帳表、圖片
```

## 資料來源

[AdventureWorks](https://github.com/microsoft/sql-server-samples/tree/master/samples/databases/adventure-works)，Microsoft Corporation，MIT 授權（見 [`data/raw/LICENSE-AdventureWorks.txt`](data/raw/LICENSE-AdventureWorks.txt)）。產品類別、工作站與報廢原因的中文名稱為本專案自行翻譯。

開發過程使用 AI 輔助。
