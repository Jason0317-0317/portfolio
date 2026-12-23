"""以 pandas 重算 DAX 量值，供預覽圖與對帳使用。名稱與語意模型中的量值一致。"""
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
AS_OF, GROWTH = pd.Timestamp("2025-05-16"), 0.10
M0 = AS_OF.replace(day=1)
M1 = M0 + pd.offsets.MonthEnd(0)
YEAR = pd.DateOffset(years=1)


@lru_cache
def load():
    r = lambda n, *dates: pd.read_csv(ROOT / f"data/model/{n}.csv", parse_dates=list(dates))
    product, station = r("dim_product"), r("dim_station")
    wo = r("fact_work_order", "開工日", "完工日", "到期日").merge(product, on="產品ID").merge(r("dim_scrap_reason"), on="報廢原因ID")
    op = r("fact_operation", "預計完工日", "實際開工日", "實際完工日").merge(station, on="工作站ID").merge(product, on="產品ID")
    d = r("dim_date", "日期")
    x = d["日期"]
    d["近7日"] = ((x > AS_OF - pd.Timedelta(days=7)) & (x <= AS_OF)).astype(int)
    d["本月"] = ((x >= M0) & (x <= M1)).astype(int)
    d["近6個月"] = ((x >= M0 - pd.DateOffset(months=5)) & (x <= AS_OF)).astype(int)
    d["近12個月"] = ((x >= M0 - pd.DateOffset(months=11)) & (x <= AS_OF)).astype(int)
    d["已發生"] = (x <= AS_OF).astype(int)
    return wo, op, d


@dataclass(frozen=True)
class Ctx:
    """篩選情境：dates 為所選日期（None 表示全部），where 為事實表或維度欄位條件。"""
    dates: tuple | None = None
    where: tuple = ()

    def rows(self, table, date_col, dates="ctx", **cond):
        f = load()[0 if table == "工單" else 1]
        mask = np.ones(len(f), bool)
        for c, v in self.where:
            if c in f:
                mask &= (f[c].isin(v) if isinstance(v, tuple) else f[c] == v).to_numpy()
        if dates == "ctx":
            dates = self.dates
            if dates is not None:
                mask &= f[date_col].isin(dates).to_numpy()
        elif dates is not None:
            mask &= f[date_col].between(*dates).to_numpy()
        return f[mask]

    def span(self):
        x = self.dates if self.dates is not None else tuple(load()[2]["日期"])
        return min(x), max(x)


div = lambda a, b: a / b if b else None
W = lambda c, dates="ctx", col="完工日": c.rows("工單", col, dates)
O = lambda c, dates="ctx": c.rows("工序", "實際完工日", dates)
MONTH, LAST_YEAR = (M0, AS_OF), (M0 - YEAR, (M0 - YEAR) + pd.offsets.MonthEnd(0))
PREV = (M0 - pd.DateOffset(months=1), M0 - pd.Timedelta(days=1))


def rate(f):
    return div((f["延遲天數"] <= 0).sum(), len(f))


def scrap(f):
    return div(f["報廢數量"].sum(), f["訂單數量"].sum())


def wip(c):
    f = W(c, None)
    return f[(f["開工日"] <= AS_OF) & (f["完工日"] > AS_OF)]


def due(c, lo=None, hi=None):
    """在製工單中，到期日落在 [lo, hi] 的部分（皆含）。"""
    f = wip(c)
    return f[(f["到期日"] >= (lo or f["到期日"].min())) & (f["到期日"] <= (hi or f["到期日"].max()))]


DAY = pd.Timedelta(days=1)


def target(c):
    """近 12 個完整月份的平均入庫量 × (1 + 目標成長率)。"""
    return W(c, (M0 - YEAR, M0 - pd.Timedelta(days=1)))["入庫數量"].sum() / 12 * (1 + GROWTH)


def to_date(c, fn):
    """月內累積：起點晚於基準日時回傳空白。"""
    lo, hi = c.span()
    return fn(min(hi, AS_OF)) if lo <= AS_OF else None


cum = lambda c: to_date(c, lambda x: W(c, (M0, x))["入庫數量"].sum())
MEASURES = {
    "入庫量": lambda c: W(c)["入庫數量"].sum(), "投入數量": lambda c: W(c)["訂單數量"].sum(), "報廢量": lambda c: W(c)["報廢數量"].sum(),
    "工單數": lambda c: len(W(c)), "報廢率": lambda c: scrap(W(c)), "準時完工率": lambda c: rate(W(c)),
    "延遲工單數": lambda c: (W(c)["延遲天數"] > 0).sum(),
    "平均延遲天數": lambda c: W(c).query("延遲天數 > 0")["延遲天數"].mean(),
    "投產工單數": lambda c: len(W(c, col="開工日")), "投產數量": lambda c: W(c, col="開工日")["訂單數量"].sum(),
    "在製工單數": lambda c: len(wip(c)), "在製數量": lambda c: wip(c)["訂單數量"].sum(),
    "逾期在製工單數": lambda c: len(due(c, None, AS_OF - DAY)), "逾期在製數量": lambda c: due(c, None, AS_OF - DAY)["訂單數量"].sum(),
    "未逾期在製工單數": lambda c: len(due(c, AS_OF)), "未逾期在製數量": lambda c: due(c, AS_OF)["訂單數量"].sum(),
    "七日內到期工單數": lambda c: len(due(c, AS_OF, AS_OF + 7 * DAY)), "七日後到期工單數": lambda c: len(due(c, AS_OF + 8 * DAY)),
    "本月完工數量": lambda c: W(c, MONTH)["訂單數量"].sum(), "報廢工單數": lambda c: (W(c)["報廢數量"] > 0).sum(),
    "與目標差異": lambda c: to_date(c, lambda x: W(c, (M0, x))["入庫數量"].sum() - target(c) * x.day / M1.day),
    "本月入庫量": lambda c: W(c, MONTH)["入庫數量"].sum(), "本月入庫目標": target,
    "本月目標達成率": lambda c: div(W(c, MONTH)["入庫數量"].sum(), target(c)), "本月報廢率": lambda c: scrap(W(c, MONTH)),
    "本月時間進度": lambda c: AS_OF.day / M1.day, "本月累積入庫": cum, "累積達成率": lambda c: None if cum(c) is None else div(cum(c), target(c)),
    "累積目標": lambda c: target(c) * c.span()[1].day / M1.day,
    "累積時間進度": lambda c: to_date(c, lambda x: x.day / M1.day),
    "去年同期累積進度": lambda c: to_date(c, lambda x: div(W(c, (M0 - YEAR, x - YEAR))["入庫數量"].sum(), W(c, LAST_YEAR)["入庫數量"].sum())),
    "加工成本": lambda c: O(c)["加工成本"].sum(),
    "工時": lambda c: O(c)["工時"].sum(), "工序數": lambda c: len(O(c)), "工序準時率": lambda c: rate(O(c)),
    "本月工時": lambda c: O(c, MONTH)["工時"].sum(), "上月工時": lambda c: O(c, PREV)["工時"].sum(),
    "本月工序數": lambda c: len(O(c, MONTH)), "本月工序準時率": lambda c: rate(O(c, MONTH)),
    "基準日": lambda c: f"{AS_OF:%Y/%m/%d}", "資料基準標題": lambda c: f"資料基準日：{AS_OF:%Y/%m/%d}",
}


def evaluate(name, ctx=Ctx()):
    v = MEASURES[name](ctx)
    return None if v is None or (not isinstance(v, str) and pd.isna(v)) else v
