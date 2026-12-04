import akshare as ak
import pandas as pd

print("正在生成 calendar.csv ...")
try:
    cal_df = ak.calendar_trade_date_hist_sina()
    # 修复核心：先将日期转成标准字符串格式（YYYY-MM-DD），再进行比较
    cal_df["trade_date"] = pd.to_datetime(cal_df["trade_date"]).dt.strftime("%Y-%m-%d")
    cal_df = cal_df[(cal_df["trade_date"] >= "2018-01-02") & (cal_df["trade_date"] <= "2026-10-30")]
    cal_df.to_csv("data/calendar.csv", index=False)
    print("✅ calendar.csv 生成成功！")
except Exception as e:
    print(f"⚠️ 交易日历下载失败: {e}")