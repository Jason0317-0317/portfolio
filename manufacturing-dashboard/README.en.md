English | [中文](README.md)

# Manufacturing Performance Dashboard (Power BI)

A production management dashboard built on Microsoft's public AdventureWorks data, from work orders and operations to scrap and delivery. It answers three questions the shop floor asks every day: **Will we hit this month's target? Where are the delays? Where does scrap come from?**

![Daily parts production report](docs/images/part_daily.png)

> The report interface is in Chinese. Images are drawn by [`scripts/render_preview.py`](scripts/render_preview.py), which reads the report definition files and calculates the values in pandas. They differ slightly from Power BI Desktop.

## Key findings

The data runs from June 2022 to May 16, 2025 and includes 69,431 completed work orders.

1. **All delays come from orders with a routing.** Only 46.7% of orders that pass through a workstation finish on time, compared with 100% of orders without a routing.
2. **The due date rule is a likely cause.** Every order is due 11 days after it starts, but routed orders take 15.5 days on average. Applying a 20-day due date to the same historical data gives an on-time rate of 82.7%. That would make the promise realistic. It would not make production faster.
3. **Scrap is concentrated in large orders.** Orders above 1,000 units are only 1.1% of orders but account for 82.2% of scrapped units. They are also 72.7% of input volume, so improving them first has the largest effect.

AdventureWorks is fictional sample data. These findings demonstrate the analysis and do not describe a real factory.

## Report pages

The report has 12 pages.

| Page | Purpose |
|---|---|
| [Daily parts production](docs/images/part_daily.png) | Monthly target, cumulative progress and the last 7 days |
| [Parts history](docs/images/part_history.png) | Output, on-time rate and scrap reasons by year and month (opened from a button) |
| [Daily bike production](docs/images/bike_daily.png) | Same as daily parts production, for finished bikes |
| [Bike history](docs/images/bike_history.png) | Same as parts history, for finished bikes (opened from a button) |
| [Daily assembly](docs/images/assembly.png) | Hours and on-time operation rate at assembly stations, with bike assembly details |
| [Daily forming and welding](docs/images/forming.png) | Hours and on-time operation rate at forming and welding stations |
| [Daily finishing](docs/images/finishing.png) | Hours and on-time operation rate at polishing and painting stations |
| [Work in progress summary](docs/images/wip.png) | Open orders on the as-of date, split into overdue and not overdue |
| [Released order summary](docs/images/released.png) | Quantity released in the last 6 months, by routing type and product subcategory |
| [Late order statistics](docs/images/late.png) | Monthly trend of late orders, by number of days late |
| [Late order details](docs/images/late_detail.png) | Orders completed late in the last 7 days (opened from a button) |
| [Scrap statistics](docs/images/scrap.png) | Orders with scrap in the last 12 months, with reasons |

![Parts history](docs/images/part_history.png)

![Daily forming and welding report](docs/images/forming.png)

![Work in progress summary](docs/images/wip.png)

![Late order statistics](docs/images/late.png)

## Data model

```mermaid
erDiagram
    Date ||--o{ WorkOrder : "completion date (active), start and due dates (inactive)"
    Product ||--o{ WorkOrder : "product ID"
    ScrapReason ||--o{ WorkOrder : "scrap reason ID"
    DelayBand ||--o{ WorkOrder : "delay band"
    Date ||--o{ Operation : "actual completion date"
    Product ||--o{ Operation : "product ID"
    Workstation ||--o{ Operation : "workstation ID"
```

The two fact tables, work orders (72,591 rows) and operations (67,131 rows), share the date and product dimensions. Table, column and measure names in the Power BI model are in Chinese.

## Design decisions

- **As-of date parameter:** The sample data ends in 2025, so `AsOfDate` replaces `TODAY()`. Changing one parameter moves every "this month" and "last 7 days" calculation.
- **Multiple dates:** Output is counted by completion date. Released quantity switches to the start date with `USERELATIONSHIP`. Work in progress counts orders that had started but not finished on the as-of date.
- **Transparent targets:** The data has no production targets, so the monthly target is the average quantity received over the last 12 months plus 10%. The growth rate is a parameter.
- **Known data limits:** Planned and actual costs are identical in the source data, and each workstation has a fixed number of hours per operation. The report therefore leaves out cost variance and efficiency analysis, which would produce meaningless numbers.
- **Verifiable results:** Every numeric measure is recalculated independently in pandas. Use the [reconciliation table (in Chinese)](docs/validation.md) to check the Power BI results.

The formulas for all 46 measures are in [docs/measures.md (in Chinese)](docs/measures.md).

## How to open

1. Download the project and open `pbip/ManufacturingDashboard.pbip` in Power BI Desktop. Older versions need the PBIP, PBIR and TMDL preview features turned on.
2. Go to **Transform data > Edit parameters** and set `DataFolder` to the full path of your local `data/model` folder, without a trailing backslash.
3. Select **Refresh**.

To regenerate the data and run the tests:

```bash
pip install -r requirements.txt
```

```bash
python scripts/prepare_data.py
```

```bash
pytest -q
```

## Project structure

```text
pbip/       Power BI project (PBIR report, TMDL semantic model)
data/raw/   Original AdventureWorks files
data/model/ Star schema CSV files
scripts/    Data preparation, metrics, reconciliation and preview images
tests/      Data quality, field reference and metric tests
docs/       Measure reference, reconciliation table and images
```

## Data source

[AdventureWorks](https://github.com/microsoft/sql-server-samples/tree/master/samples/databases/adventure-works), Microsoft Corporation, MIT License (see [`data/raw/LICENSE-AdventureWorks.txt`](data/raw/LICENSE-AdventureWorks.txt)). The Chinese names for product categories, workstations and scrap reasons were translated for this project.

This project was developed with AI assistance.
