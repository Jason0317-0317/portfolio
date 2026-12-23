"""讀取 pbip 內的報表定義，以 pandas 計算結果繪製各頁示意圖（HTML）。

用法：python scripts/render_preview.py <輸出資料夾>
位置、配色、字級、標題、欄位與篩選都取自報表定義檔；細部外觀與 Power BI Desktop 會有些差異。
"""
import html
import json
import math
import sys
from pathlib import Path

import pandas as pd

import metrics as m

ROOT = Path(__file__).resolve().parent.parent
REPORT = next((ROOT / "pbip").glob("*.Report"))
THEME = json.loads(next(REPORT.glob("StaticResources/SharedResources/BaseThemes/*.json")).read_text())["dataColors"]
WO, OP, DATES = m.load()
CSV = lambda n, c: list(pd.read_csv(ROOT / f"data/model/{n}.csv")[c])
DIM = {"延遲區間": CSV("dim_delay_band", "延遲區間"), "工作站": CSV("dim_station", "工作站"), "報廢原因": CSV("dim_scrap_reason", "報廢原因"),
       "途程類型": ["有途程", "無途程"], "子類別": sorted(WO["子類別"].unique()), "類別": ["自行車", "零組件", "自製零件"], "製程": ["成形焊接", "表面處理", "組裝"]}
INK, GRID = "#252423", "#e1dfdd"
PX = 4 / 3  # pt -> px


def color(o, default=None):
    """讀取色碼或佈景主題色（含明暗百分比）。"""
    if o is None:
        return default
    e = o["solid"]["color"]["expr"]
    if "Literal" in e:
        return e["Literal"]["Value"].strip("'")
    if "ThemeDataColor" not in e:
        return default
    t = e["ThemeDataColor"]
    base = (["#FFFFFF", INK] + THEME)[t["ColorId"]]
    rgb, p = [int(base[i:i + 2], 16) for i in (1, 3, 5)], t["Percent"]
    return "#" + "".join(f"{round(c + (255 - c) * p if p > 0 else c * (1 + p)):02x}" for c in rgb)


def props(objects, group, selector=False):
    """合併同一群組的屬性；selector=False 時只取一般與 default 狀態。"""
    out = {}
    for e in (objects or {}).get(group, []):
        if e.get("selector", {}).get("id", "default") == "default" and "metadata" not in e.get("selector", {}):
            out.update(e["properties"])
    return out


def lit(p, name, default=None):
    v = p.get(name)
    if not isinstance(v, dict) or "Literal" not in v.get("expr", {}):
        return default
    v = v["expr"]["Literal"]["Value"]
    if v in ("true", "false"):
        return v == "true"
    return v.strip("'") if v.startswith("'") else float(v.rstrip("DLM"))


def rgba(c, transparency):
    return f"rgba({int(c[1:3], 16)},{int(c[3:5], 16)},{int(c[5:7], 16)},{1 - (transparency or 0) / 100:.2f})"


def field(p):
    kind = next(iter(p["field"]))
    return p["field"][kind]["Property"], p.get("displayName") or p["field"][kind]["Property"], kind


def fmt(name, v, short=False, pattern=None):
    if pattern and isinstance(v, pd.Timestamp):
        return f"{v.month}月{v.day}日"
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, pd.Timestamp):
        return f"{v:%Y/%m/%d}"
    if name.endswith(("率", "進度")):
        return f"{v:.2%}"
    if name == "平均延遲天數":
        return f"{v:.1f}"
    return f"{v / 1000:,.0f} 千" if short and abs(v) >= 10000 else f"{v}" if name.endswith("ID") else f"{v:,.0f}"


class Query:
    """把頁面與視覺效果的篩選轉為 metrics.Ctx。"""

    def __init__(self, filters):
        self.mask, self.allowed = pd.Series(True, DATES.index), {}
        for f in filters:
            c, cond = f["field"]["Column"]["Property"], f["filter"]["Where"][0]["Condition"]
            neg = "Not" in cond
            raw = [v[0]["Literal"]["Value"] for v in (cond["Not"]["Expression"] if neg else cond)["In"]["Values"]]
            if c in DATES:
                self.mask &= DATES[c].isin([int(v.rstrip("L")) for v in raw])
            else:
                vals = {v.strip("'") for v in raw}
                vals = set(DIM[c]) - vals if neg else vals
                self.allowed[c] = self.allowed.get(c, vals) & vals

    def values(self, c):
        if c == "工作站" and "製程" in self.allowed:
            return [s for s, g in zip(DIM["工作站"], CSV("dim_station", "製程")) if g in self.allowed["製程"]]
        return sorted(DATES.loc[self.mask, c].unique()) if c in DATES else [v for v in DIM[c] if c not in self.allowed or v in self.allowed[c]]

    def get(self, measure, keys=()):
        mask, where = self.mask, {k: tuple(v) for k, v in self.allowed.items()}
        for c, v in keys:
            if c in DATES:
                mask = mask & (DATES[c] == v)
            else:
                where[c] = v
        dates = None if mask.all() else tuple(DATES.loc[mask, "日期"])
        return None if dates == () else m.evaluate(measure, m.Ctx(dates, tuple(where.items())))

    def combos(self, cols):
        out = [()]
        for c in cols:
            out = [k + ((c, v),) for k in out for v in self.values(c)]
        return out


def label(v):
    return f"{v:%Y/%m/%d}" if isinstance(v, pd.Timestamp) else str(v)


def axis(lo, hi):
    span = (hi - lo) or 1
    base = 10 ** math.floor(math.log10(span))
    step = next(s * base for s in (0.1, 0.2, 0.5, 1, 2, 5, 10) if span / (s * base) <= 5)
    a, b = math.floor(lo / step), math.ceil(hi / step - 1e-9)
    return [step * i for i in range(a, b + 1)]


def svg(w, h, parts):
    return f'<svg width="{w:.0f}" height="{h:.0f}" viewBox="0 0 {w:.1f} {h:.1f}">{"".join(parts)}</svg>'


def text(x, y, s, anchor="middle", size=12, fill="#605E5C", weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size:.1f}" fill="{fill}" font-weight="{weight}">{html.escape(str(s))}</text>'


def chart_data(v, q):
    st = v["query"]["queryState"]
    cats, ys = [field(p)[0] for p in st["Category"]["projections"]], [field(p) for p in st["Y"]["projections"]]
    keys = q.combos(cats)
    if "Series" in st:
        sc = field(st["Series"]["projections"][0])[0]
        series = [(s, ys[0][0], [q.get(ys[0][0], k + ((sc, s),)) for k in keys]) for s in q.values(sc)]
    else:
        series = [(d, n, [q.get(n, k) for k in keys]) for n, d, _ in ys]
    # 沒有資料列的類別與數列，Power BI 不會顯示
    keep = [i for i in range(len(keys)) if any(xs[i] is not None and (xs[i] != 0 or n.endswith("率")) for _, n, xs in series)]
    series = [s for s in series if any(x is not None for x in s[2]) and (any(s[2]) or s[1].endswith(("率", "差異")))]
    sort = v["query"].get("sortDefinition", {}).get("sort", [{}])[0]
    if "Measure" in sort.get("field", {}):
        keep.sort(key=lambda i: -(series[0][2][i] or 0))
    return [keys[i] for i in keep], [(a, b, [xs[i] for i in keep]) for a, b, xs in series]


def draw_chart(v, w, h, q):
    kind, ob = v["visualType"], v.get("objects", {})
    keys, series = chart_data(v, q)
    lab, cax, vax, leg = (props(ob, g) for g in ("labels", "categoryAxis", "valueAxis", "legend"))
    show, ls = lit(lab, "show", False), lit(lab, "fontSize", 9) * PX
    cs, vs, gs = lit(cax, "fontSize", 9) * PX, lit(vax, "fontSize", 9) * PX, lit(leg, "fontSize", 9) * PX
    fill = color(props(ob, "dataPoint").get("fill"))
    hue = lambda i: fill if fill and len(series) == 1 else THEME[i]
    log, full = lit(vax, "logAxisScale", False), lit(lab, "labelDisplayUnits", 0) == 1
    refs = [p["queryRef"] for p in v["query"]["queryState"]["Y"]["projections"]]
    under = {e["selector"]["metadata"] for e in ob.get("labels", []) if "metadata" in e.get("selector", {}) and lit(e["properties"], "labelPosition") == "Under"}
    marker = props(ob, "lineStyles")
    shape, ms = lit(marker, "markerShape", "circle"), lit(marker, "markerSize", 5)
    out, y0, placed = [], 4, []
    if len(series) > 1:
        widths = [len(s[0]) * gs * (1 if any(ord(c) > 255 for c in s[0]) else .6) + gs * 2.2 for s in series]
        x = w / 2 - sum(widths) / 2
        for i, (s, *_) in enumerate(series):
            out.append((f'<rect x="{x}" y="{y0 + gs * .15}" width="{gs * .8}" height="{gs * .8}" fill="{hue(i)}"/>' if shape == "square" and marker
                        else f'<circle cx="{x + 5}" cy="{y0 + gs * .55}" r="{gs * .38}" fill="{hue(i)}"/>') + text(x + gs, y0 + gs, s, "start", gs))
            x += widths[i]
        y0 += gs * 1.6
    vals = [x for *_, xs in series for x in xs if x is not None] or [0, 1]
    top = max(vals) * (1.0 if kind.startswith("clusteredBar") else 1.12 if show else 1.03)
    ts = axis(min(0, min(vals)), max(top, 1e-9))
    names = [" ".join(label(val) for _, val in k) for k in keys]
    bold = 700 if lit(cax, "bold", False) else 400
    if kind == "clusteredBarChart":
        left, right = max(map(len, names)) * cs * .62 + 10, w - 46
        band = (h - y0 - 6) / len(keys)
        size = band * .8 / len(series)
        for i, n in enumerate(names):
            mid = y0 + band * (i + .5)
            out.append(text(left - 6, mid + cs * .35, n, "end", cs, INK, bold))
            for k, (_, mn, xs) in enumerate(series):
                y, ln = mid + (k - len(series) / 2) * size, (right - left) * (xs[i] or 0) / max(vals)
                out.append(f'<rect x="{left}" y="{y:.1f}" width="{ln:.1f}" height="{size - 1:.1f}" fill="{hue(k)}"/>')
                if show:
                    out.append(text(left + ln + 4, y + size / 2 + ls * .35, fmt(mn, xs[i]), "start", ls, weight=700))
        return svg(w, h, out)
    ax, name = lit(vax, "show", True), series[0][1]
    two = kind == "areaChart" or max(map(len, names)) > 5 and "報廢原因" in dict(keys[0])
    left, right, bottom = (46 if ax else 10), w - 12, h - cs * (2.7 if two else 1.7)
    py = lambda t: bottom - (bottom - y0 - 4) * (t - ts[0]) / (ts[-1] - ts[0])
    if log:  # 對數刻度：小於起點（含負值）的點畫在軸底
        lo, hi = lit(vax, "start"), lit(vax, "end")
        ts = [10 ** k for k in range(math.ceil(math.log10(lo)), math.floor(math.log10(hi)) + 1) if lo < 10 ** k < hi]
        py = lambda t: bottom - (bottom - y0 - 14) * math.log(max(t, lo) / lo) / math.log(hi / lo)
    for t in ts:
        if ax:
            out.append(f'<line x1="{left}" x2="{right}" y1="{py(t):.1f}" y2="{py(t):.1f}" stroke="{GRID}" stroke-dasharray="1 4" stroke-width="1.4"/>')
            out.append(text(left - 5, py(t) + vs * .35, (f"{t:.1%}" if ts[-1] < .05 else f"{t:.0%}") if name.endswith(("率", "進度")) else f"{t / 1000:,.0f} 千" if log and lit(vax, "labelDisplayUnits") == 1000 else fmt("", t, not log), "end", vs))
    band = (right - left) / len(keys)
    px = lambda i: left + band * (i + .5)
    every = 1 if two else max(1, math.ceil(max(map(len, names)) * cs * .62 / band))
    for i, n in enumerate(names):
        if two:
            parts = n.split(" ") if " " in n else [n[:4], n[4:]]
            out += [text(px(i), bottom + cs * (1.1 + 1.15 * k), s, size=min(cs, band / 4.6), fill=INK if bold == 700 else "#605E5C", weight=bold) for k, s in enumerate(parts)]
        elif i % every == 0:
            out.append(text(min(px(i), w - len(n) * cs * .28), bottom + cs * 1.25, n, size=cs))
    for k, (_, mn, xs) in enumerate(series):
        pts = [(px(i), py(x), x) for i, x in enumerate(xs) if x is not None]
        if kind == "clusteredColumnChart":
            size = min(band * .8 / len(series), 90)
            for x, y, val in pts:
                x += (k - len(series) / 2) * size
                out.append(f'<rect x="{x:.1f}" y="{min(y, py(0)):.1f}" width="{size - 1:.1f}" height="{abs(py(0) - y):.1f}" fill="{hue(k)}"/>')
                s = fmt(mn, val, True)
                half = len(s) * ls * .28
                if show and val and all(abs(x + size / 2 - a) > half + b or abs(y - 3 - c) > ls for a, b, c in placed):
                    placed.append((x + size / 2, half, y - 3))
                    out.append(text(x + size / 2, y - 3, s, size=ls))
            continue
        line = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts)
        if kind == "areaChart":
            out.append(f'<polygon points="{pts[0][0]},{bottom} {line} {pts[-1][0]},{bottom}" fill="{hue(k)}" opacity=".4"/>')
        out.append(f'<polyline points="{line}" fill="none" stroke="{hue(k)}" stroke-width="3" stroke-linejoin="round"/>')
        for i, (x, y, val) in enumerate(pts):
            if lit(marker, "showMarker", False):
                r = ms * .8
                turn = f' transform="rotate(45 {x:.1f} {y:.1f})"' if shape == "diamond" else ""
                out.append(f'<rect x="{x - r:.1f}" y="{y - r:.1f}" width="{2 * r}" height="{2 * r}" fill="{hue(k)}"{turn}/>')
            s, spots = fmt(mn, val, not full), (max(y - 7, y0 + ls * .4), y + ls * 1.6)
            for ly in (spots[::-1] if len(refs) == len(series) and refs[k] in under else spots) if show else ():
                half = len(s) * ls * .3
                if all(abs(x - a) > half + b or abs(ly - c) > ls for a, b, c in placed) and ly < bottom:
                    placed.append((x, half, ly))
                    out.append(text(x, ly, s, size=ls, weight=700 if lit(lab, "bold") else 400))
                    break
    return svg(w, h, out)


def draw_pie(v, w, h, q):
    ys = [field(p) for p in v["query"]["queryState"]["Y"]["projections"]]
    vals, size = [q.get(n) or 0 for n, *_ in ys], lit(props(v["objects"], "labels"), "fontSize", 9) * PX
    total, r, cx, cy, a, out = sum(vals), min(w, h) * .33, w / 2, h / 2, -math.pi / 2, []
    for i, ((_, d, _), x) in enumerate(zip(ys, vals)):
        if not x:
            continue
        b = a + 2 * math.pi * min(x / total, .99999)
        p = lambda t, k=1: (cx + r * k * math.cos(t), cy + r * k * math.sin(t))
        out.append(f'<path d="M{cx},{cy}L{p(a)[0]},{p(a)[1]}A{r},{r} 0 {int(b - a > math.pi)} 1 {p(b)[0]},{p(b)[1]}z" fill="{THEME[i]}" stroke="#fff"/>')
        x0, y0 = p((a + b) / 2, 1.12)
        end = "start" if x0 >= cx else "end"
        out.append(text(x0, y0, d.replace("工單數", ""), end, size, INK, 700) + text(x0, y0 + size * 1.2, f"{x:,} ({x / total:.1%})", end, size, INK, 700))
        a = b
    return svg(w, h, out)


def draw_gauge(v, w, h, q):
    ob, n = v.get("objects", {}), field(v["query"]["queryState"]["Y"]["projections"][0])[0]
    val, lp = q.get(n), props(ob, "labels")
    ends = lit(lp, "show", True)
    r = min(w / 2 - 60, h - (22 if ends else 10))
    t, base = r * .3, h - (20 if ends else 6)
    k = r - t / 2
    path, arc = f"M{w / 2 - k:.1f},{base}a{k:.1f},{k:.1f} 0 0 1 {2 * k:.1f},0", math.pi * k
    out = [f'<path d="{path}" fill="none" stroke="#f3f2f1" stroke-width="{t:.1f}"/>',
           f'<path d="{path}" fill="none" stroke="{color(props(ob, "dataPoint").get("fill"), THEME[0])}" stroke-width="{t:.1f}" stroke-dasharray="{arc * min(val or 0, 1):.1f} {arc * 2:.1f}"/>',
           text(w / 2, base - 4, fmt(n, val), size=min(r * .38, 40), fill="#605E5C", weight=300).replace("<text", '<text class="din"')]
    if ends:
        c, s = color(lp.get("color"), "#605E5C"), lit(lp, "fontSize", 9) * PX
        out += [text(w / 2 - k, base + s * 1.1, "0.00%", size=s, fill=c), text(w / 2 + k, base + s * 1.1, "100.00%", size=s, fill=c)]
    return svg(w, h, out)


def table_css(ob):
    g, val, head = props(ob, "grid"), props(ob, "values"), props(ob, "columnHeaders")
    return (f"font-size:{lit(val, 'fontSize', 10) * PX:.1f}px;font-weight:{700 if lit(val, 'bold') else 400};--pad:{lit(g, 'rowPadding', 3):.0f}px;"
            f"--line:{color(g.get('gridHorizontalColor'), GRID)};--head:{lit(head, 'fontSize', 10) * PX:.1f}px;--hw:{700 if lit(head, 'bold') else 400};"
            f"--v:{'1px' if lit(g, 'gridVertical') else '0'} solid {color(g.get('gridVerticalColor'), GRID)};--b:{color(g.get('outlineColor'), THEME[0])}")


def cell_style(ob, ref):
    for e in ob.get("columnFormatting", []):
        if e.get("selector", {}).get("metadata") == ref:
            p = e["properties"]
            bg = color(p.get("backColor"))
            return f"text-align:{str(lit(p, 'alignment', 'right')).lower().replace('auto', 'right')};" + (f"background:{bg};" if bg else "")
    return ""


def col_widths(cols, rows, forms):
    """依標題與內容長度分配欄寬（百分比）。"""
    size = lambda s: sum(1.75 if ord(c) > 255 else 1 for c in s) + 1.5
    need = [max([size(d)] + [size(fmt(n, r.get(n), pattern=forms[n])) for r in rows]) for n, d, _ in cols]
    return [round(100 * x / sum(need), 2) for x in need]


def draw_table(v, h, q):
    ob, ps = v.get("objects", {}), v["query"]["queryState"]["Values"]["projections"]
    cols, styles = [field(p) for p in ps], [cell_style(ob, p["queryRef"]) for p in ps]
    row = lit(props(ob, "values"), "fontSize", 10) * PX * 1.35 + 2 * lit(props(ob, "grid"), "rowPadding", 3)
    forms = {f[0]: p.get("format") for f, p in zip(cols, ps)}
    room, measures = int(h / row) - 1, [n for n, _, k in cols if k == "Measure"]
    if measures:
        keys = [n for n, _, k in cols if k == "Column"]
        frame = DATES.loc[q.mask, keys].drop_duplicates().sort_values(keys[0], ascending=False)
        rows, room = [], room + 2
        for rec in frame.to_dict("records"):
            got = {n: q.get(n, tuple(rec.items())) for n in measures}
            if any(got.values()):
                rows.append({**rec, **got})
            if len(rows) >= room:
                break
        total = {n: q.get(n) for n in measures} if lit(props(ob, "total"), "totals", True) else None
    else:
        f = WO[WO["完工日"].isin(DATES.loc[q.mask, "日期"])]
        for c, vals in q.allowed.items():
            f = f[f[c].isin(vals)]
        s = v["query"]["sortDefinition"]["sort"][0]
        f = f.sort_values([s["field"]["Column"]["Property"], "工單ID"], ascending=[s["direction"] == "Ascending", True])
        rows, total = f.head(room)[[n for n, *_ in cols]].to_dict("records"), None

    def tr(rec, tag="td"):
        cells = []
        for (n, _, k), st in zip(cols, styles):
            x = rec.get(n, "")
            red = "color:#f00;" if "報廢率" in n and isinstance(x, float) and x > .005 else ""
            num = "" if st or k == "Column" and isinstance(x, (str, pd.Timestamp)) else "text-align:right;"
            cells.append(f'<{tag} style="{st}{num}{red}">{html.escape(fmt(n, x, pattern=forms[n]))}</{tag}>')
        return "<tr>" + "".join(cells) + "</tr>"

    body = "".join(tr(r) for r in rows)
    head = "<tr>" + "".join(f'<th style="{s}">{d}</th>' for (_, d, _), s in zip(cols, styles)) + "</tr>"
    if not total:
        return f'<table class="z" style="{table_css(ob)}">{head}{body}</table>'
    foot = tr({**total, cols[0][0]: "總計"}).replace("<tr>", '<tr class="t">')
    over = (len(rows) + 2) * row > h - 4
    widths = "".join(f'<col style="width:{w}%">' for w in col_widths(cols, rows + [total], forms))
    top = f"height:{h - row - 6:.0f}px;overflow:hidden" if over else ""
    bar = f'<div class="bar" style="height:{h - row - 14:.0f}px"></div>' if over else ""
    grid = f'style="{table_css(ob)};table-layout:fixed;width:{"calc(100% - 12px)" if over else "100%"}"'
    return f'<div style="{top}"><table class="z" {grid}><colgroup>{widths}</colgroup>{head}{body}</table></div><table {grid}><colgroup>{widths}</colgroup>{foot}</table>{bar}'


def draw_pivot(v, h, q):
    ob, st = v.get("objects", {}), v["query"]["queryState"]
    rows = [field(p)[0] for p in st["Rows"]["projections"]]
    cols = [field(p)[0] for p in st.get("Columns", {"projections": []})["projections"]]
    ps = st["Values"]["projections"]
    vals, cs = [field(p) for p in ps], q.combos(cols)
    sub, tab = props(ob, "subTotals"), lit(props(ob, "general"), "layout", "Compact") == "Tabular"
    rsub, csub = lit(sub, "rowSubtotals", True), bool(cols) and lit(sub, "columnSubtotals", True)
    if csub:
        cs = cs + [()]
    styles = [cell_style(ob, p["queryRef"]) or "text-align:right;" for p in ps]
    lead = len(rows) if tab else 1
    heads = [label(k[-1][1]) if k else lit(sub, "columnSubtotalsLabel", "總計") for k in cs]
    span = 2 if len(vals) > 1 and cols else 1
    corner = "".join(f'<th rowspan="{span}">{r if tab else rows[0]}</th>' for r in rows[:lead])
    if cols:
        out = f"<tr>{corner}" + "".join(f'<th colspan="{len(vals)}">{x}</th>' for x in heads) + "</tr>"
        out += "<tr>" + "".join(f"<th>{d}</th>" for _ in cs for _, d, _ in vals) + "</tr>" if span == 2 else ""
    else:
        out = f"<tr>{corner}" + "".join(f"<th>{d}</th>" for _, d, _ in vals) + "</tr>"

    def line(names, key, cls=""):
        cells = [fmt(n, None if (x := q.get(n, key + c)) == 0 and not n.endswith("率") else x) for c in cs for n, *_ in vals]
        if not any(cells):
            return ""
        return f'<tr class="{cls}">' + "".join(f'<td class="h">{x}</td>' for x in names) + "".join(
            f'<td style="{styles[i % len(vals)]}">{c}</td>' for i, c in enumerate(cells)) + "</tr>"

    body = []
    first = q.values(rows[0])
    sort = v["query"].get("sortDefinition", {}).get("sort", [{}])[0]
    for a in first[::-1] if sort.get("direction") == "Descending" else first:
        if len(rows) == 1:
            body.append(line([label(a)], ((rows[0], a),)))
            continue
        if not tab:
            body.append(line([label(a)], ((rows[0], a),), "g"))
        fresh = True
        for b in q.values(rows[1]):
            r = line([label(a) if fresh else "", b] if tab else ["　　" + b], ((rows[0], a), (rows[1], b)))
            fresh = fresh and not r
            body.append(r)
        if tab and rsub:
            body.append(line([f"{a} 合計", ""], ((rows[0], a),), "g"))
    if rsub:
        body.append(line(["總計"] + [""] * (lead - 1), (), "t"))
    return f'<table class="p" style="{table_css(ob)}">{out}{"".join(body)}</table>'


def draw_slicer(h):
    items = []
    for y in sorted(DATES["年"].unique(), reverse=False):
        items.append(f"<i>›</i><b></b>{y}")
    return "<div class='sl'><u>年 / 月</u>" + "".join(f"<div>{i}</div>" for i in items) + "</div>"


def render(folder, pages):
    page = json.loads((folder / "page.json").read_text())
    shared = page.get("filterConfig", {}).get("filters", [])
    bg = props(page.get("objects", {}), "background")
    out = []
    for item in sorted((json.loads(p.read_text()) for p in folder.glob("visuals/*/visual.json")), key=lambda v: v["position"]["z"]):
        v, p = item["visual"], item["position"]
        w, h, kind, ob, co = p["width"], p["height"], v["visualType"], v.get("objects", {}), v.get("visualContainerObjects", {})
        q = Query(shared + item.get("filterConfig", {}).get("filters", []))
        t, b, bd = props(co, "title"), props(co, "background"), props(co, "border")
        plain = kind in ("shape", "textbox", "actionButton", "pageNavigator")
        title = lit(t, "text") if lit(t, "show", True) else None
        if title is None and lit(t, "show", True) and "Measure" in t.get("text", {}).get("expr", {}):
            title = q.get(t["text"]["expr"]["Measure"]["Property"])
        css, head = f"left:{p['x']}px;top:{p['y']}px;width:{w}px;height:{h}px;", ""
        if not plain and lit(b, "show", True):
            css += f"background:{rgba(color(b.get('color'), '#FFFFFF'), lit(b, 'transparency', 0))};"
        if lit(bd, "show", False):
            css += f"border:1px solid {color(bd.get('color'), INK)};border-radius:{lit(bd, 'radius', 0):.0f}px;"
        if lit(props(co, "dropShadow"), "show", False):
            css += "box-shadow:2px 3px 8px rgba(0,0,0,.28);"
        ih = h
        if title and not plain:
            size = lit(t, "fontSize", 12) * PX
            tint = color(t.get("background"))
            gap = 2 if lit(props(co, "divider"), "show", False) else 0
            th = size * 1.3 + (4 if tint else 6)
            ih -= th + gap
            head = (f'<h3 style="font-size:{size:.1f}px;height:{th:.1f}px;line-height:{th:.1f}px;text-align:{lit(t, "alignment", "left")};color:{color(t.get("fontColor"), INK)};'
                    f'font-weight:{700 if lit(t, "bold") else 400};text-decoration:{"underline" if lit(t, "underline") else "none"};{f"background:{tint};" if tint else ""}'
                    f'border-bottom:{gap}px solid #c8c6c4">{html.escape(title)}</h3>')
        if kind == "shape":
            f, tx = props(ob, "fill"), props(ob, "text")
            cut = "clip-path:polygon(0 0,calc(100% - 12px) 0,100% 12px,100% 100%,0 100%);" if lit(props(ob, "shape"), "tileShape") == "tabCutCorner" else ""
            css += "filter:drop-shadow(-2px 3px 4px rgba(0,0,0,.4));" if cut else ""
            body = (f'<div style="{cut}height:100%;background:{rgba(color(f.get("fillColor"), THEME[0]), lit(f, "transparency", 0))};color:#fff;font-weight:700;'
                    f'font-size:{lit(tx, "fontSize", 12) * PX:.1f}px;line-height:{h}px;text-align:center">{html.escape(lit(tx, "text", "") or "")}</div>')
        elif kind == "pageNavigator":
            hidden = {e["selector"]["id"] for e in ob["pages"] if "id" in e.get("selector", {}) and lit(e["properties"], "showPage") is False}
            body = "".join(f'<span class="nav" style="line-height:{h}px">{n}</span>' for k, n in pages if k not in hidden)
            css += "display:flex;gap:4px;"
        elif kind == "actionButton":
            body = f'<span class="nav" style="line-height:{h - 8}px;margin:4px 0;display:block">{"⬅ " if lit(props(ob, "icon"), "shapeType") == "back" else "ⓘ "}{lit(props(ob, "text"), "text", "")}</span>'
        elif kind == "textbox":
            lines = [r for para in ob["general"][0]["properties"]["paragraphs"] for r in para["textRuns"]]
            body = f"<div style='padding:{3 if len(lines) == 1 else 5}px 8px;line-height:1.45;{'white-space:nowrap' if len(lines) == 1 else ''}'>" + "".join(
                f"<div style='font-size:{r.get('textStyle', {}).get('fontSize', '10.5pt')};color:{r.get('textStyle', {}).get('color', INK)};font-weight:{r.get('textStyle', {}).get('fontWeight', 'normal')}'>{html.escape(r['value'])}</div>" for r in lines) + "</div>"
        elif kind == "card":
            n, lp = field(v["query"]["queryState"]["Values"]["projections"][0])[0], props(ob, "labels")
            val = q.get(n)
            size = min(lit(lp, "fontSize", 27) * PX, (w - 12) / (len(fmt(n, val)) * .56))
            c = "#f00" if "報廢率" in n and (val or 0) > .005 else color(lp.get("color"), INK)
            body = (f'<div class="{"dinb" if lit(lp, "bold") else "din"}" style="padding-top:{5 if h > 80 else 0}px;text-align:center;color:{c};font-weight:{700 if lit(lp, "bold") else 500};text-decoration:{"underline" if lit(lp, "underline") else "none"};'
                    f'font-size:{size:.1f}px;line-height:{ih:.0f}px;white-space:nowrap">{fmt(n, val)}</div>')
        elif kind == "cardVisual":
            n, d, _ = field(v["query"]["queryState"]["Data"]["projections"][0])
            body = f'<div style="padding:12px 14px"><div style="font-size:{lit(props(ob, "value"), "fontSize", 20) * PX:.0f}px;font-weight:700;line-height:1.2">{fmt(n, q.get(n))}</div><div style="font-size:13px;color:#605E5C">{d}</div></div>'
        elif kind == "gauge":
            body = draw_gauge(v, w - 2, ih - 2, q)
        elif kind == "tableEx":
            body = draw_table(v, ih, q)
        elif kind == "pivotTable":
            body = draw_pivot(v, ih, q)
        elif kind == "slicer":
            body = draw_slicer(ih)
        elif kind == "pieChart":
            body = draw_pie(v, w - 2, ih - 2, q)
        else:
            body = draw_chart(v, w - 2, ih - 2, q)
        out.append(f'<div class="v" style="{css}">{head}{body}</div>')
    css = f"""*{{box-sizing:border-box;margin:0}}body{{width:{page['width']}px;height:{page['height']}px;position:relative;background:{rgba(color(bg['color']), lit(bg, 'transparency', 0))};overflow:hidden;
    font:13px "Segoe UI",Selawik,"Microsoft JhengHei","Noto Sans CJK TC","Noto Sans TC",sans-serif;color:{INK}}}.v{{position:absolute;overflow:hidden}}.v:has(>div[style*=clip-path]){{overflow:visible}}svg{{display:block}}
    .dinb,h3{{font-family:DIN,Bahnschrift,"Barlow Semi Condensed","Microsoft JhengHei","Noto Sans CJK TC",sans-serif}}.din{{font-family:DIN,Bahnschrift,"Barlow Semi Condensed Medium","Noto Sans CJK TC",sans-serif}}svg .din{{font-family:DIN,Bahnschrift,"Barlow Semi Condensed Light",sans-serif}}
    .z tr:nth-child(odd):not(:first-child) td:not([style*=background]){{background:#ececec}}.bar{{position:absolute;right:3px;top:30px;width:7px;border-radius:4px;background:#a6a6a6}}
    .nav{{flex:1;text-align:center;background:#fff;border-radius:3px;color:{INK};font-weight:700;font-size:15px;box-shadow:1px 2px 5px rgba(0,0,0,.4)}}
    table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;line-height:1.35}}th{{font-size:var(--head);font-weight:var(--hw);padding:var(--pad) 5px;border-bottom:2px solid var(--b);border-right:var(--v);text-align:center;white-space:nowrap}}
    td{{padding:var(--pad) 6px;border-bottom:1px solid var(--line);border-right:var(--v);white-space:nowrap}}.h{{font-weight:700;text-align:left}}.g td,.t td{{font-weight:700}}.t td{{border-top:2px solid var(--b)}}
    .sl{{padding:8px}}.sl u{{text-decoration:none;font-weight:700;font-size:14.6px;display:block;margin-bottom:6px}}.sl div{{line-height:24px}}.sl i{{font-style:normal;margin-right:6px}}.sl b{{display:inline-block;width:13px;height:13px;border:1px solid #605E5C;margin-right:7px;vertical-align:-2px}}"""
    return f"<!DOCTYPE html><meta charset=utf-8><style>{css}</style>{''.join(out)}", page["width"], page["height"]


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    base = REPORT / "definition/pages"
    names = json.loads((base / "pages.json").read_text())["pageOrder"]
    titles = [(n, json.loads((base / n / "page.json").read_text())["displayName"]) for n in names]
    sizes = {}
    for n in names:
        doc, w, h = render(base / n, titles)
        (target / f"{n}.html").write_text(doc, encoding="utf-8")
        sizes[n] = [w, h]
    (target / "sizes.json").write_text(json.dumps(sizes))
