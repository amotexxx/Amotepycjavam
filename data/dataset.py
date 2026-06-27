# -*- coding: utf-8 -*-
"""
数据预处理与样本构造模块
================================
本模块负责论文"实验设计 → 数据介绍 / 数据预处理"部分的核心逻辑：

    1. 加载真实气温 CSV（由 data/downloader.py 下载得到）
    2. Min-Max 归一化（把气温映射到 [0,1]，加速 LSTM 收敛）
    3. 滑动窗口构造样本（用过去 SEQ_LENGTH 天预测下 1 天的日均气温）
    4. 按时间顺序划分训练集 / 测试集（时间序列严禁随机打乱）

设计要点：
    - 归一化用的 min/max 只在"训练集"上统计，再作用到测试集，
      避免未来信息泄露（data leakage），这是时间序列建模的关键规范。
    - 返回 numpy 数组 + scaler，scaler 用于预测后"反归一化"还原真实气温。
"""

import numpy as np
import pandas as pd

from config import FEATURES, TARGET, SEQ_LENGTH, TRAIN_RATIO


class MinMaxScaler:
    """
    手写一个轻量 Min-Max 归一化器（不依赖 sklearn）。
        fit(X): 记录每列的 min / max
        transform(X): (X - min) / (max - min)  映射到 [0,1]
        inverse_transform(X): 还原回原始量纲

    之所以自己实现：逻辑透明、新手友好，且只依赖 numpy。
    """

    def __init__(self):
        self.min_ = None
        self.max_ = None

    def fit(self, X):
        """X 形状 (n_samples, n_features)，逐列统计 min/max。"""
        self.min_ = X.min(axis=0)
        self.max_ = X.max(axis=0)
        # 防止某列 max==min 导致除零
        self.range_ = np.where(self.max_ - self.min_ == 0, 1, self.max_ - self.min_)
        return self

    def transform(self, X):
        return (X - self.min_) / self.range_

    def fit_transform(self, X):
        return self.fit(X).transform(X)

    def inverse_transform(self, X):
        return X * self.range_ + self.min_


def load_city_data(csv_path):
    """
    加载单座城市 CSV，返回 (dates, features_array)。

    参数
    ----
    csv_path : CSV 文件路径

    返回
    ----
    dates         : 日期字符串列表 ['2015-01-01', ...]
    features      : numpy 数组 (n_days, 3)，列依次为 max/min/mean_temp
    """
    df = pd.read_csv(csv_path)

    # 简单的数据清洗：万一有缺失值，用前向填充（气温连续性强，合理）
    df = df.sort_values("date").reset_index(drop=True)
    df[FEATURES] = df[FEATURES].ffill().bfill()

    dates = df["date"].tolist()
    features = df[FEATURES].values.astype(np.float32)

    return dates, features


def create_sequences(data, seq_length):
    """
    滑动窗口构造监督学习样本。

    例如 seq_length=14，数据长度 N：
        样本 i 的输入  X = data[i : i+14]      形状 (14, 3)
        样本 i 的标签  Y = data[i+14]          形状 (3,)  ——取下一日全部特征
        共可构造 N - 14 个样本

    返回
    ----
    X : (n_samples, seq_length, n_features)
    Y : (n_samples, n_features)
    """
    X, Y = [], []
    for i in range(len(data) - seq_length):
        X.append(data[i : i + seq_length])      # 过去 seq_length 天
        Y.append(data[i + seq_length])          # 下一天
    return np.array(X), np.array(Y)


def prepare_dataset(csv_path, seq_length=SEQ_LENGTH, train_ratio=TRAIN_RATIO):
    """
    完整数据准备流程（加载→归一化→滑窗→划分）。

    参数
    ----
    csv_path    : 单城市 CSV 路径
    seq_length  : 滑动窗口长度
    train_ratio : 训练集占比

    返回
    ----
    dict 包含：
        X_train, y_train : 训练集（归一化后）
        X_test,  y_test  : 测试集（归一化后）
        scaler           : 归一化器（含原始 min/max，用于反归一化）
        dates_train/test : 对应日期（画图/对齐用）
        target_idx       : 目标特征（mean_temp）在特征列中的下标
    """
    # 1) 加载原始数据
    dates, features = load_city_data(csv_path)

    # 2) 按时间顺序先切分原始序列，再做归一化
    #    —— 关键：归一化参数只在训练段统计，防止测试集信息泄露
    n_total = len(features)
    n_train = int(n_total * train_ratio)

    train_raw = features[:n_train]
    test_raw = features[n_train:]

    # 3) 用训练集 fit 归一化器，再 transform 训练/测试两段
    scaler = MinMaxScaler()
    train_norm = scaler.fit_transform(train_raw)
    test_norm = scaler.transform(test_raw)

    # 4) 分别在训练段、测试段内部做滑动窗口
    #    注意：测试段的滑窗只用测试段自己的数据，不跨段拼接，
    #    确保测试样本的"输入历史"也全部来自测试期，无泄露。
    X_train, y_train = create_sequences(train_norm, seq_length)
    X_test, y_test = create_sequences(test_norm, seq_length)

    # 5) 计算日期对齐：每个样本的"预测日"= 输入窗口末尾的下一天
    train_dates = dates[seq_length : n_train]
    test_dates = dates[n_train + seq_length :]

    # 6) 目标特征（mean_temp）在 FEATURES 中的列下标
    target_idx = FEATURES.index(TARGET)

    return {
        "X_train": X_train,
        "y_train": y_train[:, target_idx],   # 只取目标列作为标签
        "X_test": X_test,
        "y_test": y_test[:, target_idx],
        "scaler": scaler,
        "train_dates": train_dates,
        "test_dates": test_dates,
        "target_idx": target_idx,
    }


def split_xy(dataset_dict):
    """便利函数：从 dataset dict 里取出训练/测试的 X、y。"""
    return (
        dataset_dict["X_train"],
        dataset_dict["y_train"],
        dataset_dict["X_test"],
        dataset_dict["y_test"],
    )


if __name__ == "__main__":
    # 自测：打印数据形状，验证流程
    from config import CITY_FILE

    d = prepare_dataset(CITY_FILE)
    print("训练集 X:", d["X_train"].shape, " y:", d["y_train"].shape)
    print("测试集 X:", d["X_test"].shape, " y:", d["y_test"].shape)
    print("训练日期范围:", d["train_dates"][0], "~", d["train_dates"][-1])
    print("测试日期范围:", d["test_dates"][0], "~", d["test_dates"][-1])
