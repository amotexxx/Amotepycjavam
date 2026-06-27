# -*- coding: utf-8 -*-
"""
评估指标模块
================================
对应论文"实验结果与分析 → 定量评估"部分。

实现回归任务的 4 项标准指标（均方误差、均方根误差、平均绝对误差、决定系数）：
    - MSE  : 均方误差，对大误差更敏感（惩罚异常预测）
    - RMSE : 均方根误差，量纲与气温一致，最直观
    - MAE  : 平均绝对误差，对异常值鲁棒
    - R²   : 决定系数，衡量模型解释了数据多少方差，越接近 1 越好

全部用 numpy 手写，公式透明、不依赖 sklearn，便于在论文里直接引用公式。
"""

import numpy as np


def mse(y_true, y_pred):
    """均方误差 MSE = mean((y_true - y_pred)^2)"""
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    return float(np.mean((y_true - y_pred) ** 2))


def rmse(y_true, y_pred):
    """均方根误差 RMSE = sqrt(MSE)"""
    return float(np.sqrt(mse(y_true, y_pred)))


def mae(y_true, y_pred):
    """平均绝对误差 MAE = mean(|y_true - y_pred|)"""
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    return float(np.mean(np.abs(y_true - y_pred)))


def r2_score(y_true, y_pred):
    """
    决定系数 R² = 1 - SS_res / SS_tot
        SS_res = sum((y_true - y_pred)^2)   残差平方和
        SS_tot = sum((y_true - mean)^2)     总平方和
    R²=1 完美预测，R²=0 等同于预测平均值，<0 比预测均值还差。
    """
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    if ss_tot == 0:
        return 0.0
    return float(1 - ss_res / ss_tot)


def evaluate_all(y_true, y_pred):
    """一次性返回全部 4 项指标，键名小写。"""
    return {
        "MSE": mse(y_true, y_pred),
        "RMSE": rmse(y_true, y_pred),
        "MAE": mae(y_true, y_pred),
        "R2": r2_score(y_true, y_pred),
    }


def baseline_persistence(y_true_series):
    """
    "持续法"基线（气象学经典 naive 基线）：
        预测值 = 上一时刻的真实值（即"明天温度等于今天"）
    这是时间序列预测最该对比的基线，体现 LSTM 是否真的学到趋势。

    参数
    ----
    y_true_series : 测试期"连续的"真实日均气温序列（含历史窗口末尾）
                    长度 = 测试样本数 + 1（首元素作为第一个预测的"昨天"）

    返回
    ----
    baseline_pred : 持续法预测值（= 昨天的真实值）
    """
    arr = np.asarray(y_true_series)
    # 用前一天的值作为下一天的预测
    return arr[:-1]


if __name__ == "__main__":
    # 自测
    a = np.array([10.0, 12.0, 14.0, 16.0, 18.0])
    b = np.array([10.5, 11.8, 14.2, 15.5, 18.1])
    print(evaluate_all(a, b))
