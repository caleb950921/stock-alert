# check_rules.py v0.1
# 讀 history.csv 最新一天的行情，照 rules.json 的條件逐條判斷
# 用法：python check_rules.py

import csv
import json
from collections import defaultdict

HISTORY_FILE = "history.csv"
RULES_FILE = "rules.json"

# 條件種類說明（rules.json 的 type）
#   price_below       收盤價 < value
#   price_above       收盤價 > value
#   change_pct_below  單日漲跌幅(%) < value（例如 -2）
#   change_pct_above  單日漲跌幅(%) > value（例如 3）
#   above_ma          收盤價 > value 日均線（需要 value 天的資料）
#   volume_spike      成交量 > 前 5 日均量 × value（需要 6 天的資料）


def to_float(text):
    try:
        return float(str(text).replace(",", ""))
    except ValueError:
        return None


def load_history():
    """回傳 {代號: [依日期排序的每日資料]}"""
    by_code = defaultdict(list)
    with open(HISTORY_FILE, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            by_code[row["代號"]].append(row)
    for rows in by_code.values():
        rows.sort(key=lambda r: r["日期"])
    return by_code


def check(rule, rows):
    """回傳 (狀態, 說明)；狀態是 成立 / 未成立 / 資料不足"""
    if not rows:
        return "資料不足", "history.csv 裡找不到這個代號"
    today = rows[-1]
    close = to_float(today["收盤"])
    change = to_float(today["漲跌"])
    if close is None:
        return "資料不足", "今天沒有收盤價（可能沒交易）"

    t, v = rule["type"], rule["value"]

    if t == "price_below":
        return ("成立" if close < v else "未成立"), f"收盤 {close:g}，門檻 {v}"
    if t == "price_above":
        return ("成立" if close > v else "未成立"), f"收盤 {close:g}，門檻 {v}"

    if t in ("change_pct_below", "change_pct_above"):
        if change is None or close - change == 0:
            return "資料不足", "沒有漲跌資料"
        pct = change / (close - change) * 100
        ok = pct < v if t == "change_pct_below" else pct > v
        return ("成立" if ok else "未成立"), f"漲跌幅 {pct:+.2f}%，門檻 {v:+g}%"

    if t == "above_ma":
        n = int(v)
        closes = [to_float(r["收盤"]) for r in rows[-n:]]
        if len(closes) < n or None in closes:
            return "資料不足", f"需要 {n} 天資料，目前 {len(rows)} 天"
        ma = sum(closes) / n
        return ("成立" if close > ma else "未成立"), f"收盤 {close:g}，{n} 日均線 {ma:.2f}"

    if t == "volume_spike":
        vols = [to_float(r["成交股數"]) for r in rows[-6:]]
        if len(vols) < 6 or None in vols:
            return "資料不足", f"需要 6 天資料，目前 {len(rows)} 天"
        avg = sum(vols[:5]) / 5
        ratio = vols[-1] / avg if avg else 0
        return ("成立" if ratio > v else "未成立"), f"今日量是 5 日均量的 {ratio:.2f} 倍，門檻 {v} 倍"

    return "資料不足", f"不認得的條件種類：{t}"


def run():
    """判斷全部條件，回傳結果清單（第 4 步推播會用到）"""
    history = load_history()
    with open(RULES_FILE, encoding="utf-8") as f:
        rules = json.load(f)
    results = []
    for rule in rules:
        rows = history.get(rule["code"], [])
        status, detail = check(rule, rows)
        day = rows[-1]["日期"] if rows else ""
        results.append({"rule": rule, "status": status, "detail": detail, "date": day})
    return results


if __name__ == "__main__":
    icons = {"成立": "🔔", "未成立": "　", "資料不足": "⏳"}
    for r in run():
        print(f"{icons[r['status']]} [{r['status']}] {r['rule']['name']}（{r['detail']}）")
