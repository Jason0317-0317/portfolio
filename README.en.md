English | [中文](README.md)

# Portfolio

- [Manufacturing Performance Dashboard](#manufacturing-performance-dashboard)
- [TSMC Financial Dashboard](#tsmc-financial-dashboard)

## [Manufacturing Performance Dashboard](manufacturing-dashboard/README.en.md)

Power BI | DAX | Power Query | Python

[![Daily parts production report](manufacturing-dashboard/docs/images/part_daily.png)](manufacturing-dashboard/README.en.md)

A 12-page production report built on Microsoft's public AdventureWorks data. It covers production progress, workstation performance, work in progress, late orders and scrap.

- Star schema with two fact tables and 46 DAX measures. One as-of date parameter drives every month-to-date calculation.
- Only 46.7% of work orders that pass through a workstation finish on time. Every due date is set 11 days after the start, but these orders take 15.5 days on average.
- Orders above 1,000 units are 1.1% of all orders but account for 82.2% of scrapped units.
- Measures are recalculated independently in pandas and published in a reconciliation table. Automated tests cover the data and the fields used in the report.

[Project details](manufacturing-dashboard/README.en.md) | [DAX measures (in Chinese)](manufacturing-dashboard/docs/measures.md) | [Reconciliation table (in Chinese)](manufacturing-dashboard/docs/validation.md)

### Report pages

Click an image to enlarge it. The report interface is in Chinese. These previews are drawn from the report definition files and the data, so they differ slightly from Power BI Desktop.

<table>
<tr>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/part_history.png"><img src="manufacturing-dashboard/docs/images/part_history.png" alt="Parts history"></a><br>Parts history</td>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/bike_daily.png"><img src="manufacturing-dashboard/docs/images/bike_daily.png" alt="Daily bike production"></a><br>Daily bike production</td>
</tr>
<tr>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/bike_history.png"><img src="manufacturing-dashboard/docs/images/bike_history.png" alt="Bike history"></a><br>Bike history</td>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/assembly.png"><img src="manufacturing-dashboard/docs/images/assembly.png" alt="Daily assembly report"></a><br>Daily assembly report</td>
</tr>
<tr>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/forming.png"><img src="manufacturing-dashboard/docs/images/forming.png" alt="Daily forming and welding report"></a><br>Daily forming and welding report</td>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/finishing.png"><img src="manufacturing-dashboard/docs/images/finishing.png" alt="Daily finishing report"></a><br>Daily finishing report</td>
</tr>
<tr>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/wip.png"><img src="manufacturing-dashboard/docs/images/wip.png" alt="Work in progress summary"></a><br>Work in progress summary</td>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/late.png"><img src="manufacturing-dashboard/docs/images/late.png" alt="Late order statistics"></a><br>Late order statistics</td>
</tr>
<tr>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/late_detail.png"><img src="manufacturing-dashboard/docs/images/late_detail.png" alt="Late order details"></a><br>Late order details</td>
<td width="50%" align="center"><a href="manufacturing-dashboard/docs/images/scrap.png"><img src="manufacturing-dashboard/docs/images/scrap.png" alt="Scrap statistics"></a><br>Scrap statistics</td>
</tr>
<tr>
<td colspan="2" align="center"><a href="manufacturing-dashboard/docs/images/released.png"><img src="manufacturing-dashboard/docs/images/released.png" alt="Released order summary"></a><br>Released order summary</td>
</tr>
</table>

## [TSMC Financial Dashboard](https://github.com/Jason0317-0317/tsmc-financial-dashboard/blob/main/README.en.md)

Power BI | DAX | Power Query | FinMind API

[![TSMC monthly revenue view](https://raw.githubusercontent.com/Jason0317-0317/tsmc-financial-dashboard/main/images/01-monthly-revenue.jpg)](https://github.com/Jason0317-0317/tsmc-financial-dashboard/blob/main/README.en.md)

A single-page financial dashboard built on public data from the FinMind API. The left-hand menu switches between 9 views covering monthly revenue, share price and valuation, quarterly financial statements and annual performance. The report interface is in Chinese.

- Power Query connects to 7 datasets and converts year-to-date cash flow figures into single-quarter figures.
- 70 DAX measures cover revenue, profitability, valuation, cash flow and dividends.
- 2025 EPS grew 46.4% on 31.6% revenue growth, so earnings grew faster than revenue.
- Cash dividends per share rose from NT$9.5 for 2019 to NT$22 for 2025, while the payout ratio fell from 71.3% to 33.2%.

[Project details and all screenshots](https://github.com/Jason0317-0317/tsmc-financial-dashboard/blob/main/README.en.md)
