# -*- coding: utf-8 -*-
"""
数据探索性分析（EDA）
================================
对应论文"实验设计 → 数据介绍 / 数据可视化"部分。
生成数据本身的分布图，让读者直观了解气温数据的特征（季节性、年际波动等）。

运行：python eda.py
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config import CITY_FILE, ALL_CITIES_FILE, RESULT_DIR, FONT_FAMILY

plt.rcParams["font.sans-serif"] = [FONT_FAMILY, "Microsoft YaHei", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False


def run_eda():
    os.makedirs(RESULT_DIR, exist_ok=True)
    df = pd.read_csv(CITY_FILE)
    df["date"] = pd.to_datetime(df["date"])

    # ---- 图1：日均气温历史时序图（展示季节性周期）----
    plt.figure(figsize=(14, 5))
    plt.plot(df["date"], df["mean_temp"], color="#2c7fb8", linewidth=0.8, alpha=0.8)
    plt.title("广州日均气温历史时序图（2015-2024）")
    plt.xlabel("日期")
    plt.ylabel("日均气温 (℃)")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    p1 = os.path.join(RESULT_DIR, "eda_timeseries.png")
    plt.savefig(p1, dpi=150)
    plt.close()

    # ---- 图2：日均气温分布直方图 ----
    plt.figure(figsize=(8, 5))
    plt.hist(df["mean_temp"], bins=50, color="#41ab5d", edgecolor="white", alpha=0.85)
    plt.axvline(df["mean_temp"].mean(), color="red", linestyle="--",
                label=f"均值 {df['mean_temp'].mean():.2f} ℃")
    plt.title("广州日均气温分布直方图")
    plt.xlabel("日均气温 (℃)")
    plt.ylabel("天数")
    plt.legend()
    plt.grid(alpha=0.3, axis="y")
    plt.tight_layout()
    p2 = os.path.join(RESULT_DIR, "eda_hist.png")
    plt.savefig(p2, dpi=150)
    plt.close()

    # ---- 图3：各月平均气温箱线图（展示季节规律）----
    df["month"] = df["date"].dt.month
    plt.figure(figsize=(11, 5))
    month_data = [df[df["month"] == m]["mean_temp"].values for m in range(1, 13)]
    plt.boxplot(month_data, tick_labels=[f"{m}月" for m in range(1, 13)],
                showmeans=True, patch_artist=True,
                boxprops=dict(facecolor="#7fcdbb", alpha=0.6))
    plt.title("广州各月日均气温分布（箱线图）")
    plt.xlabel("月份")
    plt.ylabel("日均气温 (℃)")
    plt.grid(alpha=0.3, axis="y")
    plt.tight_layout()
    p3 = os.path.join(RESULT_DIR, "eda_monthly_box.png")
    plt.savefig(p3, dpi=150)
    plt.close()

    # ---- 图4：8城年均气温对比 ----
    df_all = pd.read_csv(ALL_CITIES_FILE)
    df_all["year"] = pd.to_datetime(df_all["date"]).dt.year
    yearly = df_all.groupby(["city", "year"])["mean_temp"].mean().reset_index()
    pivot = yearly.pivot(index="year", columns="city", values="mean_temp")

    plt.figure(figsize=(12, 6))
    for city in pivot.columns:
        plt.plot(pivot.index, pivot[city], "o-", label=city, linewidth=1.5, markersize=4)
    plt.title("广州及周边 8 城年均气温对比（2015-2024）")
    plt.xlabel("年份")
    plt.ylabel("年均气温 (℃)")
    plt.legend(ncol=4, fontsize=9)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    p4 = os.path.join(RESULT_DIR, "eda_city_yearly.png")
    plt.savefig(p4, dpi=150)
    plt.close()

    print("EDA 图表生成完成：")
    for p in [p1, p2, p3, p4]:
        print(f"  [图] {p}")

    # 打印数据概览
    print("\n广州数据概览：")
    print(f"  样本数: {len(df)}  |  时间跨度: {df['date'].min().date()} ~ {df['date'].max().date()}")
    print(f"  日均气温: 均值 {df['mean_temp'].mean():.2f} ℃  | "
          f"标准差 {df['mean_temp'].std():.2f} ℃  | "
          f"范围 [{df['mean_temp'].min():.1f}, {df['mean_temp'].max():.1f}] ℃")


if __name__ == "__main__":
    run_eda()
