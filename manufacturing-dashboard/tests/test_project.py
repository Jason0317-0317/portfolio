import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import metrics as m  # noqa: E402
import prepare_data  # noqa: E402

MODEL = next((ROOT / "pbip").glob("*.SemanticModel")) / "definition"
REPORT = next((ROOT / "pbip").glob("*.Report")) / "definition"


@pytest.fixture(scope="module")
def data():
    return prepare_data.build()


@pytest.mark.parametrize("fact,key,dim", [
    ("fact_work_order", "產品ID", "dim_product"), ("fact_work_order", "報廢原因ID", "dim_scrap_reason"),
    ("fact_work_order", "延遲區間", "dim_delay_band"), ("fact_operation", "產品ID", "dim_product"), ("fact_operation", "工作站ID", "dim_station")])
def test_foreign_keys(data, fact, key, dim):
    assert data[dim][key].is_unique
    assert set(data[fact][key]) <= set(data[dim][key])


def test_dates_covered(data):
    dates = set(data["dim_date"]["日期"])
    assert data["dim_date"]["日期"].is_unique
    for table, cols in (("fact_work_order", ["開工日", "完工日", "到期日"]), ("fact_operation", ["實際完工日"])):
        for c in cols:
            assert set(data[table][c]) <= dates


def test_work_order_rules(data):
    wo = data["fact_work_order"]
    assert wo["工單ID"].is_unique
    assert (wo["訂單數量"] == wo["入庫數量"] + wo["報廢數量"]).all()
    assert ((wo["報廢數量"] > 0) == (wo["報廢原因ID"] > 0)).all()
    assert ((wo["延遲天數"] <= 0) == (wo["延遲區間"] == "準時")).all()


def test_committed_csv_is_current(data):
    for name, frame in data.items():
        saved = pd.read_csv(ROOT / f"data/model/{name}.csv")
        assert len(saved) == len(frame) and list(saved) == list(frame), name


def model_fields():
    fields = {}
    for f in MODEL.glob("tables/*.tmdl"):
        text = f.read_text(encoding="utf-8")
        table = re.match(r"(?:///.*\n)*table '?([^'\n]+)'?", text).group(1)
        fields[table] = set(re.findall(r"^\t(?:column|measure) '?([^'=\n]+?)'?(?: =.*)?$", text, re.M))
    return fields


def test_report_fields_exist_in_model():
    fields, used = model_fields(), set()

    def walk(o, alias):
        if isinstance(o, dict):
            alias = {**alias, **{x["Name"]: x["Entity"] for x in o.get("From", [])}}
            for kind in ("Column", "Measure"):
                if kind in o and "Property" in o[kind]:
                    ref = o[kind]["Expression"]["SourceRef"]
                    used.add((ref.get("Entity") or alias[ref["Source"]], o[kind]["Property"]))
            for v in o.values():
                walk(v, alias)
        elif isinstance(o, list):
            for v in o:
                walk(v, alias)

    for f in REPORT.rglob("*.json"):
        walk(json.loads(f.read_text(encoding="utf-8")), {})
    assert used
    assert not {(t, c) for t, c in used if c not in fields.get(t, ())}


def test_every_measure_has_a_reconciliation():
    names = {x for f in MODEL.glob("tables/*.tmdl") for x in re.findall(r"^\tmeasure '?([^'=\n]+?)'? =", f.read_text(encoding="utf-8"), re.M)}
    assert names == set(m.MEASURES)


def test_parameters_match_metrics():
    text = (MODEL / "expressions.tmdl").read_text(encoding="utf-8")
    y, mth, d = map(int, re.search(r"#date\((\d+), (\d+), (\d+)\)", text).groups())
    assert pd.Timestamp(y, mth, d) == m.AS_OF
    assert float(re.search(r"TargetGrowth = ([\d.]+)", text).group(1)) == m.GROWTH


def test_page_links_exist():
    pages = {p.parent.name for p in REPORT.glob("pages/*/page.json")}
    targets = {t for f in REPORT.rglob("visual.json") for t in re.findall(r'"navigationSection": \{\s*"expr": \{\s*"Literal": \{\s*"Value": "\'(\w+)\'"', f.read_text(encoding="utf-8"))}
    assert targets and targets <= pages


def test_wip_splits_add_up():
    e = m.evaluate
    assert e("逾期在製工單數") + e("未逾期在製工單數") == e("在製工單數")
    assert e("七日內到期工單數") + e("七日後到期工單數") == e("未逾期在製工單數")


def test_cumulative_ends_at_month_total():
    assert m.evaluate("本月累積入庫", m.Ctx((m.AS_OF,))) == m.evaluate("本月入庫量")
    assert m.evaluate("本月累積入庫", m.Ctx((m.M1,))) == m.evaluate("本月入庫量")  # 基準日之後不再增加
    assert m.evaluate("累積時間進度", m.Ctx((m.M1,))) == 1
