# 作品集

## [製造業生產績效儀表板](manufacturing-dashboard/)

Power BI｜DAX｜Power Query｜Python

[![零件生產日報表](manufacturing-dashboard/docs/images/part_daily.png)](manufacturing-dashboard/)

以微軟公開的 AdventureWorks 資料建立 12 頁生產管理報表，涵蓋生產進度、工作站績效、在製與延遲工單、報廢分析。

- 星型模型：兩張事實表、41 個 DAX 量值，以基準日參數控制所有「本月」計算
- 發現需經過工作站的工單準時率只有 46.7%：交期一律設 11 天，實際平均需要 15.5 天
- 1.1% 的大批量工單占了 82.2% 的報廢量
- 以 pandas 獨立重算量值並附對帳表，資料與報表欄位有自動測試

[專案說明](manufacturing-dashboard/README.md)｜[量值公式](manufacturing-dashboard/docs/measures.md)｜[對帳表](manufacturing-dashboard/docs/validation.md)
