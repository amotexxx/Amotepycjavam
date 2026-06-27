# -*- coding: utf-8 -*-
"""
项目全局配置（超参数集中管理）
================================
把所有可调参数集中在一个文件里，方便实验调参，也避免参数散落各处难维护。
所有训练/评估脚本都从这里 import 配置。
"""

import os

# ------------------------------------------------------------------
# 路径配置
# ------------------------------------------------------------------
# 项目根目录（config.py 本身就在项目根，所以取它所在目录即可）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
RESULT_DIR = os.path.join(BASE_DIR, "results")
MODEL_DIR = os.path.join(BASE_DIR, "checkpoints")

# 主实验使用广州数据；多城市对比实验在 train.py 里循环调用
CITY_FILE = os.path.join(DATA_DIR, "temp_广州.csv")
ALL_CITIES_FILE = os.path.join(DATA_DIR, "temp_all_cities.csv")

# ------------------------------------------------------------------
# 数据预处理参数
# ------------------------------------------------------------------
FEATURES = ["max_temp", "min_temp", "mean_temp"]  # 输入特征（多变量）
TARGET = "mean_temp"                               # 预测目标：日均气温
SEQ_LENGTH = 14                                    # 滑动窗口长度：用过去 14 天预测下 1 天

# 训练/测试集划分比例（时间序列必须按时间先后切，不能随机打乱）
TRAIN_RATIO = 0.8  # 前 80% 训练，后 20% 测试

# ------------------------------------------------------------------
# LSTM 模型超参数
# （相对参考博客做了调整：隐藏层 64、2 层 LSTM、加 Dropout 防过拟合）
# ------------------------------------------------------------------
HIDDEN_SIZE = 64          # LSTM 隐藏层神经元数量
NUM_LAYERS = 2            # LSTM 堆叠层数
DROPOUT = 0.2             # 层间 Dropout，缓解过拟合

# ------------------------------------------------------------------
# 训练超参数
# （相对参考博客做了调整：学习率 0.001、batch_size 32、训练 60 轮）
# ------------------------------------------------------------------
BATCH_SIZE = 32
EPOCHS = 60
LEARNING_RATE = 0.001      # Adam 默认学习率
WEIGHT_DECAY = 1e-5        # L2 正则化系数，进一步抑制过拟合
PATIENCE = 8               # 早停耐心值：验证损失连续 8 轮不下降则停止

# 随机种子，保证结果可复现
SEED = 42

# 中文字体（matplotlib 出图用）
FONT_FAMILY = "SimHei"     # Windows 黑体；Linux/Mac 可改 "Arial Unicode MS"


def ensure_dirs():
    """创建输出目录（results / checkpoints），不存在则新建。"""
    os.makedirs(RESULT_DIR, exist_ok=True)
    os.makedirs(MODEL_DIR, exist_ok=True)


if __name__ == "__main__":
    ensure_dirs()
    print("项目根目录:", BASE_DIR)
    print("数据目录  :", DATA_DIR)
    print("结果目录  :", RESULT_DIR)
