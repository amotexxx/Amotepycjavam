# -*- coding: utf-8 -*-
"""
可视化模块
================================
对应论文"实验结果与分析 → 定量/定性评估"中的图表生成。

统一中文字体设置，避免 matplotlib 中文乱码（方框）。
所有图保存到 results/ 目录，同时返回图片路径便于在论文中引用。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")  # 无界面后端，适合服务器/批处理出图
import matplotlib.pyplot as plt

from config import RESULT_DIR, FONT_FAMILY
from utils.metrics import evaluate_all

# 设置中文字体 + 负号正常显示
plt.rcParams["font.sans-serif"] = [FONT_FAMILY, "Microsoft YaHei", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False


def plot_train_curve(train_losses, val_losses, title="训练损失曲线", save_name="train_loss.png"):
    """
    绘制训练/验证损失曲线（折线图）。

    横轴：训练轮次 epoch
    纵轴：损失（MSE，归一化空间）
    作用：直观判断模型是否收敛、是否过拟合（验证损失回升）。
    """
    plt.figure(figsize=(9, 5))
    plt.plot(train_losses, label="训练损失", linewidth=1.8)
    plt.plot(val_losses, label="验证损失", linewidth=1.8)
    plt.xlabel("训练轮次 Epoch")
    plt.ylabel("损失 (MSE, 归一化空间)")
    plt.title(title)
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    path = os.path.join(RESULT_DIR, save_name)
    plt.savefig(path, dpi=150)
    plt.close()
    return path


def plot_prediction_vs_truth(dates, y_true, y_pred,
                             title="LSTM 预测值 vs 真实值",
                             save_name="pred_vs_truth.png"):
    """
    绘制预测值与真实值的时序对比曲线（最重要的结果图）。

    参数
    ----
    dates  : 测试期日期列表
    y_true : 真实气温（已反归一化，单位 ℃）
    y_pred : 预测气温（已反归一化，单位 ℃）
    """
    plt.figure(figsize=(14, 5))
    plt.plot(dates, y_true, label="真实值", color="#2c7fb8", linewidth=1.5, alpha=0.9)
    plt.plot(dates, y_pred, label="LSTM 预测值", color="#f03b20",
             linewidth=1.2, alpha=0.8, linestyle="--")
    plt.xlabel("日期")
    plt.ylabel("日均气温 (℃)")
    plt.title(title)
    plt.legend(loc="upper left")
    plt.grid(alpha=0.3)
    # 日期轴刻度太密，每 N 个显示一次
    step = max(1, len(dates) // 12)
    plt.xticks(range(0, len(dates), step), [dates[i] for i in range(0, len(dates), step)],
               rotation=30, fontsize=8)
    plt.tight_layout()
    path = os.path.join(RESULT_DIR, save_name)
    plt.savefig(path, dpi=150)
    plt.close()
    return path


def plot_prediction_window(dates, y_true, y_pred, n=90,
                           title="LSTM 预测值 vs 真实值（局部放大）",
                           save_name="pred_zoom.png"):
    """
    截取前 n 天做局部放大图，更清楚看到预测贴合程度。
    """
    n = min(n, len(dates))
    plt.figure(figsize=(12, 5))
    plt.plot(dates[:n], y_true[:n], "o-", label="真实值", color="#2c7fb8", linewidth=1.5)
    plt.plot(dates[:n], y_pred[:n], "s--", label="LSTM 预测值", color="#f03b20", linewidth=1.2)
    plt.xlabel("日期")
    plt.ylabel("日均气温 (℃)")
    plt.title(title)
    plt.legend()
    plt.grid(alpha=0.3)
    step = max(1, n // 10)
    plt.xticks(range(0, n, step), [dates[i] for i in range(0, n, step)],
               rotation=30, fontsize=8)
    plt.tight_layout()
    path = os.path.join(RESULT_DIR, save_name)
    plt.savefig(path, dpi=150)
    plt.close()
    return path


def plot_scatter(y_true, y_pred, save_name="scatter.png"):
    """
    预测值 vs 真实值散点图（定性评估）。
    理想情况下所有点落在 y=x 对角线上，越分散说明误差越大。
    右下角标注 R² 与 RMSE。
    """
    metrics = evaluate_all(y_true, y_pred)
    plt.figure(figsize=(6, 6))
    plt.scatter(y_true, y_pred, alpha=0.4, s=12, color="#2c7fb8", edgecolors="none")
    # 画 y=x 参考线
    lo, hi = float(min(y_true.min(), y_pred.min())), float(max(y_true.max(), y_pred.max()))
    plt.plot([lo, hi], [lo, hi], "r--", linewidth=1.5, label="理想 y=x")
    plt.xlabel("真实值 (℃)")
    plt.ylabel("预测值 (℃)")
    plt.title("预测值-真实值散点图")
    plt.legend(loc="upper left")
    plt.grid(alpha=0.3)
    # 注：SimHei 字体不含上标 ²，用普通 "R^2" 文本避免方框
    plt.text(0.97, 0.03,
             f"R^2 = {metrics['R2']:.4f}\nRMSE = {metrics['RMSE']:.3f} ℃\nMAE = {metrics['MAE']:.3f} ℃",
             transform=plt.gca().transAxes, fontsize=10,
             verticalalignment="bottom", horizontalalignment="right",
             bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5))
    plt.tight_layout()
    path = os.path.join(RESULT_DIR, save_name)
    plt.savefig(path, dpi=150)
    plt.close()
    return path


def plot_error_hist(y_true, y_pred, save_name="error_hist.png"):
    """
    预测误差（残差）分布直方图。
    理想模型误差集中在 0 附近、呈钟形（近似正态）。
    """
    errors = np.array(y_pred) - np.array(y_true)
    plt.figure(figsize=(8, 5))
    plt.hist(errors, bins=40, color="#2c7fb8", edgecolor="white", alpha=0.85)
    plt.axvline(0, color="red", linestyle="--", linewidth=1.5, label="零误差线")
    plt.xlabel("预测误差 (℃)")
    plt.ylabel("样本数")
    plt.title("预测误差分布直方图")
    plt.legend()
    plt.grid(alpha=0.3, axis="y")
    plt.tight_layout()
    path = os.path.join(RESULT_DIR, save_name)
    plt.savefig(path, dpi=150)
    plt.close()
    return path


def plot_baselines_compare(metrics_dict, save_name="baseline_compare.png"):
    """
    不同模型/基线的指标柱状对比图。

    参数
    ----
    metrics_dict : {"LSTM": {...}, "持续法": {...}, ...} 每个含 RMSE/MAE/R2
    """
    names = list(metrics_dict.keys())
    rmses = [metrics_dict[n]["RMSE"] for n in names]
    maes = [metrics_dict[n]["MAE"] for n in names]
    r2s = [metrics_dict[n]["R2"] for n in names]

    x = np.arange(len(names))
    width = 0.27
    fig, ax1 = plt.subplots(figsize=(9, 5))
    ax1.bar(x - width, rmses, width, label="RMSE (℃)", color="#2c7fb8")
    ax1.bar(x, maes, width, label="MAE (℃)", color="#41ab5d")
    ax1.set_ylabel("误差 (℃)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(names)
    ax1.grid(alpha=0.3, axis="y")

    # R² 用右侧次坐标轴（量纲不同）
    ax2 = ax1.twinx()
    ax2.bar(x + width, r2s, width, label="R²", color="#f03b20")
    ax2.set_ylabel("R²")
    ax2.set_ylim(0, 1.05)

    # 合并图例
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right")
    plt.title("不同模型性能对比")
    plt.tight_layout()
    path = os.path.join(RESULT_DIR, save_name)
    plt.savefig(path, dpi=150)
    plt.close()
    return path


def plot_multi_city(all_metrics, save_name="multi_city_compare.png"):
    """
    多城市横向对比图（双轴）：RMSE 柱状图 + R² 折线图。

    参数
    ----
    all_metrics : {"广州": {"MSE":..,"RMSE":..,...}, "佛山": {...}, ...}
    """
    cities = list(all_metrics.keys())
    rmses = [all_metrics[c]["RMSE"] for c in cities]
    r2s = [all_metrics[c]["R2"] for c in cities]
    maes = [all_metrics[c]["MAE"] for c in cities]

    x = np.arange(len(cities))
    fig, ax1 = plt.subplots(figsize=(11, 5.5))
    bars = ax1.bar(x - 0.2, rmses, 0.4, label="RMSE (℃)", color="#2c7fb8")
    ax1.bar(x + 0.2, maes, 0.4, label="MAE (℃)", color="#7fcdbb")
    ax1.set_ylabel("误差 (℃)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(cities)
    ax1.grid(alpha=0.3, axis="y")

    # R² 折线
    ax2 = ax1.twinx()
    ax2.plot(x, r2s, "o-", color="#f03b20", linewidth=2, markersize=7, label="R²")
    ax2.set_ylabel("R²")
    ax2.set_ylim(0, 1.05)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right")
    plt.title("广州及周边 8 城 LSTM 气温预测性能对比")
    plt.tight_layout()
    path = os.path.join(RESULT_DIR, save_name)
    plt.savefig(path, dpi=150)
    plt.close()
    return path
