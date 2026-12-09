# fetch_prices.py v0.2
# 從臺灣證券交易所 OpenAPI（官方公開資料）抓「上市股票當日收盤行情」，存進 history.csv
# 用法：python fetch_prices.py

import csv
import os
import time
from datetime import date

import requests

API_URL = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
HISTORY_FILE = "history.csv"
WATCHLIST = ["2330", "2317", "0050"]  # 你想看的股票代號，可以自己改

FIELDS = ["日期", "代號", "名稱", "開盤", "最高", "最低", "收盤", "漲跌", "成交股數"]


def roc_to_iso(text):
    """把民國日期 1151208 轉成 2026-12-08；格式不對就回傳空字串"""
    text = (text or "").strip()
    if len(text) == 7 and text.isdigit():
        return f"{int(text[:3]) + 1911}-{text[3:5]}-{text[5:]}"
    return ""


def fetch(retries=3):
    """抓資料，失敗最多重試 3 次，每次間隔 10 秒"""
    for i in range(1, retries + 1):
        try:
            r = requests.get(API_URL, timeout=30)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            print(f"第 {i} 次抓取失敗：{e}")
            if i < retries:
                time.sleep(10)
    return None


def saved_dates():
    if not os.path.exists(HISTORY_FILE):
        return set()
    with open(HISTORY_FILE, encoding="utf-8-sig", newline="") as f:
        return {row["日期"] for row in csv.DictReader(f)}


def main():
    data = fetch()
    if not data:
        print("抓不到資料，請稍後再試。")
        return False

    # 資料日期：API 有 Date 欄位就用它，沒有就用今天
    day = roc_to_iso(data[0].get("Date")) or date.today().isoformat()

    if day in saved_dates():
        print(f"{day} 的資料已經存過了，不重複存。")
    else:
        new_file = not os.path.exists(HISTORY_FILE)
        with open(HISTORY_FILE, "a", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            if new_file:
                w.writerow(FIELDS)
            for s in data:
                w.writerow([
                    day, s.get("Code", ""), s.get("Name", ""),
                    s.get("OpeningPrice", ""), s.get("HighestPrice", ""),
                    s.get("LowestPrice", ""), s.get("ClosingPrice", ""),
                    s.get("Change", ""), s.get("TradeVolume", ""),
                ])
        print(f"已存 {day} 共 {len(data)} 檔到 {HISTORY_FILE}")

    print("\n關注清單：")
    for s in data:
        if s.get("Code") in WATCHLIST:
            print(f"  {s['Code']} {s['Name']}  收盤 {s['ClosingPrice']}  漲跌 {s['Change']}")
    return True


if __name__ == "__main__":
    main()
