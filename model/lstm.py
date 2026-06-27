# -*- coding: utf-8 -*-
"""
LSTM 气温预测模型定义
================================
对应论文"算法简介 / 模型搭建"部分。

模型结构（PyTorch 实现）：
    输入 (batch, seq_len=14, n_features=3)
        ↓
    LSTM (input_size=3, hidden_size=64, num_layers=2, dropout=0.2)
        ↓ 取最后时刻的隐藏状态 h_n
    全连接层 Linear(64 → 1)
        ↓
    输出：下一天日均气温（归一化值）

LSTM 原理速记（论文里会展开写）：
    LSTM 通过三个"门"控制信息流，缓解普通 RNN 的长程依赖/梯度消失问题：
      - 遗忘门 f_t：决定丢弃多少旧记忆
      - 输入门 i_t：决定写入多少新信息
      - 输出门 o_t：决定输出多少记忆
    细胞状态 C_t 像传送带，让梯度长距离稳定流动。
"""

import torch
import torch.nn as nn


class TemperatureLSTM(nn.Module):
    """
    多变量输入、单步预测的 LSTM 模型。

    参数
    ----
    input_size  : 每个时间步的输入特征数（max/min/mean 共 3 个）
    hidden_size : LSTM 隐藏层维度
    num_layers  : LSTM 堆叠层数
    output_size : 输出维度（预测日均气温，=1）
    dropout     : 多层 LSTM 层间的 Dropout 比例
    """

    def __init__(self, input_size=3, hidden_size=64, num_layers=2,
                 output_size=1, dropout=0.2):
        super(TemperatureLSTM, self).__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers

        # batch_first=True：输入张量形状为 (batch, seq_len, feature)
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,  # 单层时 dropout 无效
        )

        # 全连接输出层：把 LSTM 末时刻的隐藏向量映射到 1 维输出
        self.fc = nn.Linear(hidden_size, output_size)

    def forward(self, x):
        """
        前向传播。

        参数
        ----
        x : (batch, seq_len, input_size)

        返回
        ----
        out : (batch, output_size)  每个样本一个预测值
        """
        # lstm_out: (batch, seq_len, hidden_size)
        # h_n:      (num_layers, batch, hidden_size)  每层最后时刻的隐藏状态
        lstm_out, (h_n, c_n) = self.lstm(x)

        # 取最后一个时间步的输出作为预测依据
        # 处理 batch_size=1 时 lstm_out 退化为 2D 的情况
        if lstm_out.dim() == 2:
            last_out = lstm_out[-1, :]        # (hidden_size,)
        else:
            last_out = lstm_out[:, -1, :]    # (batch, hidden_size)

        out = self.fc(last_out)              # (batch, output_size)
        return out


if __name__ == "__main__":
    # 自测：用随机数据走一遍前向传播，确认维度正确
    from config import HIDDEN_SIZE, NUM_LAYERS, DROPOUT, FEATURES

    model = TemperatureLSTM(
        input_size=len(FEATURES),
        hidden_size=HIDDEN_SIZE,
        num_layers=NUM_LAYERS,
        output_size=1,
        dropout=DROPOUT,
    )
    print(model)

    # 模拟一个 batch：32 样本 × 14 天 × 3 特征
    dummy = torch.randn(32, 14, len(FEATURES))
    pred = model(dummy)
    print("输入:", tuple(dummy.shape), "-> 输出:", tuple(pred.shape))
    print("参数总量:", sum(p.numel() for p in model.parameters()))
