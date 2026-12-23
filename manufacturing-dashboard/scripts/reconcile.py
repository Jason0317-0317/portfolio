"""產生 docs/validation.md：以 pandas 算出的對帳值，以及 README 引用的分析數字。"""
from pathlib import Path

import metrics as m
from render_preview import fmt

ROOT = Path(__file__).resolve().parent.parent
BIKE, PART = (("類別", ("自行車",)),), (("類別", ("零組件", "自製零件")),)
DAILY = ["本月入庫目標", "本月完工數量", "本月入庫量", "本月報廢率", "本月時間進度", "在製數量", "本月目標達成率"]
HISTORY = ["工單數", "投入數量", "入庫量", "報廢率", "準時完工率", "平均延遲天數", "工序準時率"]
SHOP = ["上月工時", "本月工時", "本月工序數", "本月工序準時率"]
WIP = ["逾期在製工單數", "逾期在製數量", "未逾期在製工單數", "未逾期在製數量", "在製工單數"]


def findings():
    wo = m.load()[0]
    wo = wo[wo["完工日"] <= m.AS_OF]
    routed = wo[wo["途程類型"] == "有途程"]
    lead = (routed["完工日"] - routed["開工日"]).dt.days
    big = wo["訂單數量"] > 1000
    return {
        "有途程工單準時率": (routed["延遲天數"] <= 0).mean(), "無途程工單準時率": (wo[wo["途程類型"] == "無途程"]["延遲天數"] <= 0).mean(),
        "交期天數種類": sorted((wo["到期日"] - wo["開工日"]).dt.days.unique().tolist()),
        "有途程平均製造天數": lead.mean(), "有途程製造天數第 80 百分位": lead.quantile(0.8), "交期改 20 天的準時率": (lead <= 20).mean(),
        "大批量(>1000)工單占比": big.mean(), "大批量報廢量占比": wo.loc[big, "報廢數量"].sum() / wo["報廢數量"].sum(),
        "大批量投入數量占比": wo.loc[big, "訂單數量"].sum() / wo["訂單數量"].sum(), "有報廢的工單占比": (wo["報廢數量"] > 0).mean(),
    }


if __name__ == "__main__":
    past = m.Ctx(tuple(m.load()[2].query("已發生 == 1")["日期"]))
    out = [f"# 對帳表\n\n以 pandas 獨立計算，用來核對 Power BI 的結果。基準日 {m.AS_OF:%Y/%m/%d}，目標成長率 {m.GROWTH:.0%}。\n"]
    now = lambda *w: m.Ctx(None, w)
    shops = ("組裝", "成形焊接", "表面處理")
    for title, names, heads, ctxs in (
            ("生產日報表", DAILY, ("成車", "零件"), (now(*BIKE), now(*PART))),
            ("歷史資料（未選年月）", HISTORY, ("成車", "零件"), (m.Ctx(past.dates, BIKE), m.Ctx(past.dates, PART))),
            ("製程日報表", SHOP, shops, [now(("製程", s)) for s in shops]),
            ("在製工單彙總表（總計列）", WIP, ("總計",), (now(),))):
        out.append(f"\n## {title}\n\n| 量值 | {' | '.join(heads)} |\n|---|{'---:|' * len(heads)}\n" + "".join(
            f"| {n} | {' | '.join(fmt(n, m.evaluate(n, c)) for c in ctxs)} |\n" for n in names))
    out.append("\n## 分析數字\n\n| 項目 | 數值 |\n|---|---:|\n")
    for k, v in findings().items():
        out.append(f"| {k} | {v if isinstance(v, list) else f'{v:.1f}' if v > 1 else f'{v:.1%}'} |\n")
    (ROOT / "docs/validation.md").write_text("".join(out), encoding="utf-8")
    print("".join(out))
