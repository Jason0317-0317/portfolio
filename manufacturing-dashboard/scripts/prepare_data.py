"""AdventureWorks 原始檔 -> 星型模型 CSV（data/model）。

用法：python scripts/prepare_data.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "data/raw", ROOT / "data/model"

CATEGORY = {"Bikes": "自行車", "Components": "零組件"}
SUBCATEGORY = {
    "Mountain Bikes": "登山車", "Road Bikes": "公路車", "Touring Bikes": "旅行車", "Handlebars": "車把",
    "Mountain Frames": "登山車架", "Road Frames": "公路車架", "Touring Frames": "旅行車架", "Wheels": "輪組",
    "Forks": "前叉", "Headsets": "車頭碗組", "Saddles": "座墊", "Bottom Brackets": "五通", "Cranksets": "曲柄組",
    "Brakes": "煞車", "Chains": "鏈條", "Derailleurs": "變速器", "Pedals": "踏板",
}
STATION = {
    10: ("車架成形", "成形焊接"), 20: ("車架焊接", "成形焊接"), 30: ("去毛邊拋光", "表面處理"), 40: ("一般塗裝", "表面處理"),
    45: ("特殊塗裝", "表面處理"), 50: ("次組裝", "組裝"), 60: ("總組裝", "組裝"),
}
REASON = {
    1: "煞車組裝不符", 2: "顏色錯誤", 3: "金屬刮傷", 4: "鑽孔位置錯誤", 5: "鑽孔過大", 6: "鑽孔過小", 7: "搬運損傷", 8: "塗裝不良",
    9: "底漆不良", 10: "座墊組裝不符", 11: "應力測試未過", 12: "熱成形溫度過高", 13: "熱成形溫度過低", 14: "裁切過長", 15: "裁切過短", 16: "輪組偏擺",
}
WEEKDAY = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]


def read(name, columns):
    return pd.read_csv(RAW / f"{name}.csv", sep="\t", header=None, encoding="utf-8-sig").iloc[:, list(columns)].set_axis(
        list(columns.values()), axis=1)


def delay_band(days):
    """延遲區間與排序鍵；完工日不晚於到期日視為準時。"""
    return pd.cut(days, [-10**6, 0, 7, 14, 10**6], labels=["準時", "1-7天", "8-14天", "15天以上"]).astype(str)


def build():
    wo = read("WorkOrder", {0: "工單ID", 1: "產品ID", 2: "訂單數量", 3: "入庫數量", 4: "報廢數量", 5: "開工日", 6: "完工日", 7: "到期日", 8: "報廢原因ID"})
    op = read("WorkOrderRouting", {0: "工單ID", 1: "產品ID", 2: "工序", 3: "工作站ID", 5: "預計完工日", 6: "實際開工日", 7: "實際完工日",
                                   8: "工時", 10: "加工成本"})
    for frame, cols in ((wo, ["開工日", "完工日", "到期日"]), (op, ["預計完工日", "實際開工日", "實際完工日"])):
        for c in cols:
            frame[c] = pd.to_datetime(frame[c])
    wo["延遲天數"] = (wo["完工日"] - wo["到期日"]).dt.days
    wo["延遲區間"] = delay_band(wo["延遲天數"])
    wo["報廢原因ID"] = wo["報廢原因ID"].fillna(0).astype(int)
    wo["途程類型"] = wo["工單ID"].isin(op["工單ID"]).map({True: "有途程", False: "無途程"})
    op["延遲天數"] = (op["實際完工日"] - op["預計完工日"]).dt.days

    product = read("Product", {0: "產品ID", 1: "產品名稱", 2: "產品編號", 18: "sub"})
    sub = read("ProductSubcategory", {0: "sub", 1: "cat", 2: "子類別"})
    cat = read("ProductCategory", {0: "cat", 1: "類別"})
    product = product.merge(sub, how="left", on="sub").merge(cat, how="left", on="cat")
    product = product[product["產品ID"].isin(wo["產品ID"])]
    unmapped = set(product["子類別"].dropna()) - set(SUBCATEGORY)
    assert not unmapped, f"子類別缺少中文對照：{unmapped}"
    product["類別"] = product["類別"].map(CATEGORY).fillna("自製零件")
    product["子類別"] = product["子類別"].map(SUBCATEGORY).fillna("自製零件")
    product = product[["產品ID", "產品編號", "產品名稱", "類別", "子類別"]].sort_values("產品ID")

    station = pd.DataFrame([(k, n, g, i + 1) for i, (k, (n, g)) in enumerate(STATION.items())], columns=["工作站ID", "工作站", "製程", "排序"])
    reason = pd.DataFrame([(0, "無報廢"), *REASON.items()], columns=["報廢原因ID", "報廢原因"])
    band = pd.DataFrame({"延遲區間": ["準時", "1-7天", "8-14天", "15天以上"], "排序": [1, 2, 3, 4]})

    d = pd.DataFrame({"日期": pd.date_range("2022-01-01", "2025-12-31")})
    d["年"] = d["日期"].dt.year
    d["月"] = d["日期"].dt.month
    d["月份"] = d["日期"].dt.strftime("%m月")
    d["年月"] = d["日期"].dt.strftime("%Y-%m")
    first_weekday = d["日期"].dt.to_period("M").dt.start_time.dt.weekday  # 週一為一週的第一天
    d["週次"] = "第" + ((d["日期"].dt.day - 1 + first_weekday) // 7 + 1).astype(str) + "週"
    d["星期"] = d["日期"].dt.weekday.map(dict(enumerate(WEEKDAY)))
    return {"fact_work_order": wo, "fact_operation": op, "dim_product": product, "dim_station": station, "dim_scrap_reason": reason,
            "dim_delay_band": band, "dim_date": d}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, frame in build().items():
        frame.to_csv(OUT / f"{name}.csv", index=False, date_format="%Y-%m-%d", encoding="utf-8", lineterminator="\n")
        print(f"{name:20}{len(frame):>8} rows")
