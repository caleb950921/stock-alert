# alert.py v0.2
# 每天跑這支就好：抓最新行情 → 判斷條件 → 成立的條件推到 Discord
# 用法：python alert.py          正常執行
#       python alert.py --test   只送一則測試訊息到 Discord
# Webhook 網址放在同資料夾的 .env：DISCORD_WEBHOOK_URL=...

import json
import os
import sys
from datetime import datetime

import requests

import check_rules
import fetch_prices

SENT_FILE = "sent.json"  # 記錄推過的「日期+條件」，同一天同一條不重複推


def load_env(path=".env"):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                if "=" in line and not line.strip().startswith("#"):
                    k, v = line.strip().split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip())


def send_discord(text):
    url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not url:
        print("找不到 DISCORD_WEBHOOK_URL，請檢查 .env")
        return False
    r = requests.post(url, json={"content": text}, timeout=15)
    if r.status_code >= 300:
        print(f"Discord 回傳錯誤 {r.status_code}")
        return False
    return True


def load_sent():
    if os.path.exists(SENT_FILE):
        with open(SENT_FILE, encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_sent(sent):
    with open(SENT_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(sent), f, ensure_ascii=False, indent=1)


def main():
    load_env()
    print(f"===== {datetime.now():%Y-%m-%d %H:%M} 開始執行 =====")

    if "--test" in sys.argv:
        ok = send_discord("✅ 股價條件提醒：測試訊息")
        print("測試訊息已送出" if ok else "測試訊息送出失敗")
        return

    if not fetch_prices.main():
        send_discord("⚠️ 股價條件提醒：今天抓不到證交所資料（已重試 3 次），條件沒有判斷。")
        return
    print()

    results = check_rules.run()
    sent = load_sent()
    hits = []
    for r in results:
        key = f"{r['date']}|{r['rule']['name']}"
        if r["status"] == "成立" and key not in sent:
            hits.append(r)
            sent.add(key)

    if not hits:
        print("今天沒有新成立的條件，不推播。")
        return

    lines = [f"🔔 **股價條件提醒**（{hits[0]['date']} 收盤）"]
    for r in hits:
        lines.append(f"• {r['rule']['name']}：{r['detail']}")
    lines.append("_僅依你設定的條件提醒，不構成投資建議。_")

    if send_discord("\n".join(lines)):
        save_sent(sent)
        print(f"已推播 {len(hits)} 條到 Discord。")


if __name__ == "__main__":
    main()
