# 股價條件提醒系統（Stock Condition Alert）

每天收盤後自動抓取臺灣證券交易所的公開行情，依照你在設定檔寫好的條件逐條判斷，條件成立就推播到 Discord。改條件不用改程式。

> 資料來源：[臺灣證券交易所 OpenAPI](https://openapi.twse.com.tw/)（官方公開資料，非網頁爬蟲）
> 本工具只依使用者自訂條件發出提醒，不自動下單，也不構成投資建議。

## 功能
- **每日自動抓取**：上市股票當日開高低收、漲跌、成交量，累積成 `history.csv`（可用 Excel 開）
- **設定檔條件**：`rules.json` 支援 6 種條件
  | type | 意思 |
  |---|---|
  | `price_below` / `price_above` | 收盤價跌破 / 漲破某價格 |
  | `change_pct_below` / `change_pct_above` | 單日漲跌幅低於 / 高於某 % |
  | `above_ma` | 收盤價站上 N 日均線 |
  | `volume_spike` | 成交量大於前 5 日均量的 N 倍 |
- **Discord 推播**：條件成立才推，同一天同一條不重複推
- **穩定執行**：抓取失敗自動重試 3 次，仍失敗會推 ⚠️ 通知；每次執行寫入 `log.txt`
- **Windows 工作排程器**：週一到週五 18:00 自動執行，錯過時間開機補跑

## 流程
```
證交所 OpenAPI ──> fetch_prices.py ──> history.csv
                                         │
                     rules.json ──> check_rules.py ──> alert.py ──> Discord
```

## 安裝
1. 安裝 Python 3.10 以上，執行 `pip install requests`
2. 複製 `.env.example` 成 `.env`，填入自己的 Discord Webhook 網址
3. 測試推播：`python alert.py --test`
4. 正式執行：`python alert.py`
5. 用 Windows 工作排程器每天執行 `run_daily.bat`

## 檔案
| 檔案 | 用途 |
|---|---|
| `fetch_prices.py` | 抓行情、存 `history.csv`（依資料日期去重） |
| `check_rules.py` | 讀 `rules.json` 判斷條件，可單獨執行查看結果 |
| `alert.py` | 主程式：抓取 → 判斷 → 推播 |
| `rules.json` | 條件設定檔 |
| `run_daily.bat` | 給排程器用，輸出寫入 `log.txt` |
| `.env.example` | 設定範例（真正的 `.env` 不放進版本控制） |

## 可延伸
- 換成其他資料來源（櫃買中心、券商 API）
- 推播改成 LINE / Telegram / Email
- 加上更多指標（RSI、KD、MACD）或網頁儀表板
