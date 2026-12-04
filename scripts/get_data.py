import akshare as ak
import pandas as pd
import json
import time
from tqdm import tqdm
import os

if not os.path.exists("data"):
    os.makedirs("data")

# 1. 读取股票池
print("正在读取股票池...")
universe = pd.read_csv("data/universe.csv", dtype={"stock_code": str})
universe["stock_code"] = universe["stock_code"].str.zfill(6)

all_frames = []
print(f"开始爬取 {len(universe)} 只股票的后复权日线数据...")

for code in tqdm(universe["stock_code"], desc="下载进度"):
    try:
        df = ak.stock_zh_a_hist_em(
            symbol=code,
            period="daily",
            start_date="20180102",
            end_date="20261030",
            adjust="hfq"
        )
        if not df.empty:
            df["stock_code"] = code
            all_frames.append(df)
        time.sleep(0.1)
    except Exception as e:
        print(f"\n下载 {code} 失败: {e}")

# 2. 合并并整理字段
print("\n正在整理数据格式...")
if not all_frames:
    print("❌ 错误：所有股票下载均失败。")
    exit()

train = pd.concat(all_frames, ignore_index=True)
train = train.rename(columns={
    "日期": "date", "开盘": "open", "最高": "high",
    "最低": "low", "收盘": "close", "成交量": "volume",
    "成交额": "amount", "换手率": "turnover"
})
train["date"] = pd.to_datetime(train["date"]).dt.strftime("%Y-%m-%d")
train = train[["stock_code", "date", "open", "high", "low", "close", "volume", "amount", "turnover"]]
train.to_csv("data/train.csv.gz", index=False, compression="gzip")
print("✅ train.csv.gz 已生成并保存到 data/ 目录！")

# 3. 生成 index.csv (沪深300指数)
print("正在生成 index.csv ...")
try:
    # 修正：使用新的指数接口
    index_df = ak.index_zh_daily_sina(symbol="sh000300")
    index_df = index_df.rename(columns={"date": "date", "open": "open", "high": "high", "low": "low", "close": "close", "volume": "volume"})
    index_df["date"] = pd.to_datetime(index_df["date"]).dt.strftime("%Y-%m-%d")
    index_df = index_df[(index_df["date"] >= "2018-01-02") & (index_df["date"] <= "2026-10-30")]
    index_df.to_csv("data/index.csv", index=False)
    print("✅ index.csv 生成成功！")
except Exception as e:
    print(f"⚠️ 指数下载失败: {e}")

# 4. 生成 calendar.csv (交易日)
print("正在生成 calendar.csv ...")
try:
    # 修正：使用新的日历接口
    cal_df = ak.calendar_trade_date_hist_sina()
    cal_df = cal_df[(cal_df["trade_date"] >= "2018-01-02") & (cal_df["trade_date"] <= "2026-10-30")]
    cal_df.to_csv("data/calendar.csv", index=False)
    print("✅ calendar.csv 生成成功！")
except Exception as e:
    print(f"⚠️ 交易日历下载失败: {e}")

# 5. 生成 meta.json
print("正在生成 meta.json ...")
meta = {
    "source": "akshare-东方财富公开行情源",
    "adjust": "hfq(后复权)",
    "end_date": "2026-10-30",
    "note": "应赛题要求，因未获取到官方冻结快照，故使用 akshare 自行爬取。"
}
with open("data/meta.json", "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2)

print("\n🎉 所有数据生成完毕！请重新运行你的 baseline 代码。")