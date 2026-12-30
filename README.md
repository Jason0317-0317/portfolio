[English](README.en.md) | 中文

# 作品集

- [製造業生產績效儀表板](#製造業生產績效儀表板)
- [台積電財務分析儀表板](#台積電財務分析儀表板)

## [製造業生產績效儀表板](manufacturing-dashboard/)

Power BI｜DAX｜Power Query｜Python

[![零件生產日報表](manufacturing-dashboard/docs/images/part_daily.png)](manufacturing-dashboard/)

以微軟公開的 AdventureWorks 資料建立 12 頁生產管理報表，涵蓋生產進度、工作站績效、在製與延遲工單、報廢分析。

- 星型模型：兩張事實表、46 個 DAX 量值，以基準日參數控制所有「本月」計算
- 發現需經過工作站的工單準時率只有 46.7%：交期一律設 11 天，實際平均需要 15.5 天
- 1.1% 的大批量工單占了 82.2% 的報廢量
- 以 pandas 獨立重算量值並附對帳表，資料與報表欄位有自動測試

[專案說明](manufacturing-dashboard/README.md)｜[量值公式](manufacturing-dashboard/docs/measures.md)｜[對帳表](manufacturing-dashboard/docs/validation.md)

### 報表畫面

點圖可放大。圖片是依報表定義檔與資料繪製的預覽圖，與 Power BI Desktop 的顯示會略有差異。

<table>
<tr>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/part_history.png"><img src="manufacturing-dashboard/docs/images/part_history.png" alt="零件歷史資料"></a><br>零件歷史資料</td>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/bike_daily.png"><img src="manufacturing-dashboard/docs/images/bike_daily.png" alt="成車生產日報表"></a><br>成車生產日報表</td>
</tr>
<tr>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/bike_history.png"><img src="manufacturing-dashboard/docs/images/bike_history.png" alt="成車歷史資料"></a><br>成車歷史資料</td>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/assembly.png"><img src="manufacturing-dashboard/docs/images/assembly.png" alt="組裝日報表"></a><br>組裝日報表</td>
</tr>
<tr>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/forming.png"><img src="manufacturing-dashboard/docs/images/forming.png" alt="成形焊接日報表"></a><br>成形焊接日報表</td>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/finishing.png"><img src="manufacturing-dashboard/docs/images/finishing.png" alt="表面處理日報表"></a><br>表面處理日報表</td>
</tr>
<tr>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/wip.png"><img src="manufacturing-dashboard/docs/images/wip.png" alt="在製工單彙總表"></a><br>在製工單彙總表</td>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/late.png"><img src="manufacturing-dashboard/docs/images/late.png" alt="延遲工單統計"></a><br>延遲工單統計</td>
</tr>
<tr>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/late_detail.png"><img src="manufacturing-dashboard/docs/images/late_detail.png" alt="延遲工單明細"></a><br>延遲工單明細</td>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/scrap.png"><img src="manufacturing-dashboard/docs/images/scrap.png" alt="報廢工單統計"></a><br>報廢工單統計</td>
</tr>
<tr>
<td colspan="2" align="center"><a href="manufacturing-dashboard/docs/images/released.png"><img src="manufacturing-dashboard/docs/images/released.png" alt="投產工單彙總表"></a><br>投產工單彙總表</td>
</tr>
</table>

## [台積電財務分析儀表板](https://github.com/Jason0317-0317/tsmc-financial-dashboard)

Power BI｜DAX｜Power Query｜FinMind API

[![台積電月營收檢視](https://raw.githubusercontent.com/Jason0317-0317/tsmc-financial-dashboard/main/images/01-monthly-revenue.jpg)](https://github.com/Jason0317-0317/tsmc-financial-dashboard)

以 FinMind API 的公開資料建立單頁式財務儀表板，用左側導覽切換 9 個檢視，涵蓋月營收、股價評價、季度財報與年度表現。

- 以 Power Query 串接 7 個資料集，並把現金流量表的年初累計數換算成單季數字
- 建立 70 個 DAX 量值，涵蓋營收、獲利、評價、現金流量與股利
- 發現 2025 年營收成長 31.6%，EPS 成長 46.4%，獲利成長快於營收
- 每股現金股利從 2019 年的 9.5 元增加到 2025 年的 22 元，盈餘配發率則從 71.3% 降到 33.2%

[專案說明與全部截圖](https://github.com/Jason0317-0317/tsmc-financial-dashboard/blob/main/README.md)
