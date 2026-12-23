# 量值說明

由語意模型整理而成。所有「本月」量值以參數 `AsOfDate` 為基準日。

## 工單

### 基準日

報表的「今天」。範例資料止於 2025 年，因此不使用 TODAY()。

```dax
MAX('報表參數'[基準日])
```

### 資料基準標題

```dax
"資料基準日：" & FORMAT([基準日], "yyyy/mm/dd")
```

### 工單數

依完工日計算。

```dax
COUNTROWS('工單')
```

### 投入數量

```dax
SUM('工單'[訂單數量])
```

### 入庫量

合格入庫數量，依完工日計算。

```dax
SUM('工單'[入庫數量])
```

### 投產工單數

改用開工日的非作用中關聯。

```dax
CALCULATE([工單數], USERELATIONSHIP('工單'[開工日], '日期'[日期]))
```

### 投產數量

改用開工日的非作用中關聯。

```dax
CALCULATE([投入數量], USERELATIONSHIP('工單'[開工日], '日期'[日期]))
```

### 在製工單數

基準日當天已開工、尚未完工。

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE(
        [工單數],
        REMOVEFILTERS('日期'),
        '工單'[開工日] <= AsOf,
        '工單'[完工日] > AsOf
    )
```

### 在製數量

基準日當天已開工、尚未完工。

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE(
        [投入數量],
        REMOVEFILTERS('日期'),
        '工單'[開工日] <= AsOf,
        '工單'[完工日] > AsOf
    )
```

### 逾期在製工單數

基準日當天仍在製，且已超過到期日。

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE([在製工單數], '工單'[到期日] < AsOf)
```

### 逾期在製數量

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE([在製數量], '工單'[到期日] < AsOf)
```

### 未逾期在製工單數

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE([在製工單數], '工單'[到期日] >= AsOf)
```

### 未逾期在製數量

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE([在製數量], '工單'[到期日] >= AsOf)
```

### 七日內到期工單數

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE(
        [在製工單數],
        '工單'[到期日] >= AsOf,
        '工單'[到期日] <= AsOf + 7
    )
```

### 七日後到期工單數

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE([在製工單數], '工單'[到期日] > AsOf + 7)
```

### 本月完工數量

本月完工工單的訂單數量，含報廢。

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE(
        [投入數量],
        REMOVEFILTERS('日期'),
        '日期'[日期] >= EOMONTH(AsOf, -1) + 1,
        '日期'[日期] <= AsOf
    )
```

### 本月入庫量

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE(
        [入庫量],
        REMOVEFILTERS('日期'),
        '日期'[日期] >= EOMONTH(AsOf, -1) + 1,
        '日期'[日期] <= AsOf
    )
```

### 本月入庫目標

近 12 個完整月份的平均入庫量，加上目標成長率。

```dax
VAR AsOf = [基準日]
VAR Growth = MAX('報表參數'[目標成長率])
VAR Last12Months =
    CALCULATE(
        [入庫量],
        REMOVEFILTERS('日期'),
        '日期'[日期] > EOMONTH(AsOf, -13),
        '日期'[日期] <= EOMONTH(AsOf, -1)
    )
RETURN
    DIVIDE(Last12Months, 12) * (1 + Growth)
```

### 本月目標達成率

```dax
DIVIDE([本月入庫量], [本月入庫目標])
```

### 本月時間進度

```dax
VAR AsOf = [基準日]
RETURN
    DIVIDE(DAY(AsOf), DAY(EOMONTH(AsOf, 0)))
```

### 本月報廢率

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE(
        [報廢率],
        REMOVEFILTERS('日期'),
        '日期'[日期] >= EOMONTH(AsOf, -1) + 1,
        '日期'[日期] <= AsOf
    )
```

### 本月累積入庫

基準日之後回傳空白，折線不會往後延伸。

```dax
VAR AsOf = [基準日]
VAR FirstDay = MIN('日期'[日期])
VAR LastDay = MIN(MAX('日期'[日期]), AsOf)
RETURN
    IF(
        FirstDay <= AsOf,
        CALCULATE(
            [入庫量],
            REMOVEFILTERS('日期'),
            '日期'[日期] > EOMONTH(AsOf, -1),
            '日期'[日期] <= LastDay
        )
    )
```

### 累積目標

目標依天數平均分攤。

```dax
VAR LastDay = MAX('日期'[日期])
RETURN
    [本月入庫目標] * DIVIDE(DAY(LastDay), DAY(EOMONTH(LastDay, 0)))
```

### 累積達成率

```dax
DIVIDE([本月累積入庫], [本月入庫目標])
```

### 累積時間進度

```dax
VAR AsOf = [基準日]
VAR FirstDay = MIN('日期'[日期])
VAR LastDay = MIN(MAX('日期'[日期]), AsOf)
RETURN
    IF(
        FirstDay <= AsOf,
        DIVIDE(DAY(LastDay), DAY(EOMONTH(AsOf, 0)))
    )
```

### 去年同期累積進度

去年同月到同一天為止，已完成當月入庫量的比例。

```dax
VAR AsOf = [基準日]
VAR FirstDay = MIN('日期'[日期])
VAR LastDay = MIN(MAX('日期'[日期]), AsOf)
RETURN
    IF(
        FirstDay <= AsOf,
        DIVIDE(
            CALCULATE(
                [入庫量],
                REMOVEFILTERS('日期'),
                '日期'[日期] > EOMONTH(AsOf, -13),
                '日期'[日期] <= EDATE(LastDay, -12)
            ),
            CALCULATE(
                [入庫量],
                REMOVEFILTERS('日期'),
                '日期'[日期] > EOMONTH(AsOf, -13),
                '日期'[日期] <= EOMONTH(AsOf, -12)
            )
        )
    )
```

### 與目標差異

累積入庫量減去同一天應達到的目標。

```dax
VAR AsOf = [基準日]
VAR FirstDay = MIN('日期'[日期])
VAR LastDay = MIN(MAX('日期'[日期]), AsOf)
RETURN
    IF(
        FirstDay <= AsOf,
        [本月累積入庫] - [本月入庫目標] * [累積時間進度]
    )
```

### 報廢量

```dax
SUM('工單'[報廢數量])
```

### 報廢率

```dax
DIVIDE([報廢量], [投入數量])
```

### 報廢工單數

```dax
CALCULATE([工單數], KEEPFILTERS('工單'[報廢數量] > 0))
```

### 準時完工率

完工日不晚於到期日視為準時。

```dax
DIVIDE(
    CALCULATE([工單數], KEEPFILTERS('工單'[延遲天數] <= 0)),
    [工單數]
)
```

### 延遲工單數

```dax
CALCULATE([工單數], KEEPFILTERS('工單'[延遲天數] > 0))
```

### 平均延遲天數

只計延遲工單。

```dax
CALCULATE(
    AVERAGE('工單'[延遲天數]),
    KEEPFILTERS('工單'[延遲天數] > 0)
)
```

## 工序

### 工時

```dax
SUM('工序'[工時])
```

### 加工成本

```dax
SUM('工序'[加工成本])
```

### 工序數

依實際完工日計算。

```dax
COUNTROWS('工序')
```

### 工序準時率

實際完工日不晚於預計完工日視為準時。

```dax
DIVIDE(
    CALCULATE([工序數], KEEPFILTERS('工序'[延遲天數] <= 0)),
    [工序數]
)
```

### 本月工時

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE(
        [工時],
        REMOVEFILTERS('日期'),
        '日期'[日期] >= EOMONTH(AsOf, -1) + 1,
        '日期'[日期] <= AsOf
    )
```

### 上月工時

完整的上一個月。

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE(
        [工時],
        REMOVEFILTERS('日期'),
        '日期'[日期] >= EOMONTH(AsOf, -2) + 1,
        '日期'[日期] <= EOMONTH(AsOf, -1)
    )
```

### 本月工序數

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE(
        [工序數],
        REMOVEFILTERS('日期'),
        '日期'[日期] >= EOMONTH(AsOf, -1) + 1,
        '日期'[日期] <= AsOf
    )
```

### 本月工序準時率

```dax
VAR AsOf = [基準日]
RETURN
    CALCULATE(
        [工序準時率],
        REMOVEFILTERS('日期'),
        '日期'[日期] >= EOMONTH(AsOf, -1) + 1,
        '日期'[日期] <= AsOf
    )
```
