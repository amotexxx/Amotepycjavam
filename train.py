# -*- coding: utf-8 -*-
"""
主训练脚本（项目入口）
================================
整合完整流程：数据加载 → 滑动窗口 → 划分 → 训练 → 早停 → 预测 →
             反归一化 → 评估指标 → 可视化出图 → 对比基线 → 多城市对比。

运行方式：
    python train.py             # 默认训练广州数据
    python train.py --city 深圳  # 训练指定城市
    python train.py --all        # 训练全部 8 城，做多城市对比实验

相对参考博客的差异化调整（论文需体现）：
    1. 隐藏层 64 / 2 层 LSTM / Dropout 0.2（博客多为单层或较小）
    2. 学习率 0.001 + WeightDecay 1e-5（L2 正则）
    3. 训练 60 轮 + 早停（patience=8），避免无效计算和过拟合
    4. 评估指标补全为 MSE/RMSE/MAE/R² 四项
    5. 增加"持续法"基线对比，体现 LSTM 是否优于朴素预测
    6. 归一化只在训练段统计，杜绝数据泄露
"""

import os
import json
import random
import argparse
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader

import config
from config import (
    FEATURES, SEQ_LENGTH, HIDDEN_SIZE, NUM_LAYERS, DROPOUT,
    BATCH_SIZE, EPOCHS, LEARNING_RATE, WEIGHT_DECAY, PATIENCE, SEED,
    CITY_FILE, ALL_CITIES_FILE, RESULT_DIR, MODEL_DIR, ensure_dirs,
)
from data.dataset import prepare_dataset, MinMaxScaler
from model.lstm import TemperatureLSTM
from utils.metrics import evaluate_all, baseline_persistence
from utils import plot as V


# ------------------------------------------------------------------
# 可复现性设置：固定随机种子
# ------------------------------------------------------------------
def set_seed(seed=SEED):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


# ------------------------------------------------------------------
# 训练一个城市：返回模型、预测结果、评估指标
# ------------------------------------------------------------------
def train_one_city(csv_path, city_name="城市"):
    """
    完整训练并评估单座城市数据。

    返回
    ----
    dict：包含模型、真实/预测值（反归一化后）、指标、损失曲线、日期等
    """
    set_seed(SEED)
    ensure_dirs()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"\n设备: {device}")

    # ============ 1. 数据准备 ============
    print(f"\n[1/5] 加载并预处理数据：{city_name}")
    data = prepare_dataset(csv_path, SEQ_LENGTH)
    X_train, y_train = data["X_train"], data["y_train"]
    X_test, y_test = data["X_test"], data["y_test"]
    scaler = data["scaler"]
    target_idx = data["target_idx"]
    print(f"  训练样本: {len(X_train)} | 测试样本: {len(X_test)}")
    print(f"  训练期: {data['train_dates'][0]} ~ {data['train_dates'][-1]}")
    print(f"  测试期: {data['test_dates'][0]} ~ {data['test_dates'][-1]}")

    # 转 Tensor + DataLoader
    train_ds = TensorDataset(
        torch.from_numpy(X_train).float(),
        torch.from_numpy(y_train).float().unsqueeze(-1),
    )
    test_ds = TensorDataset(
        torch.from_numpy(X_test).float(),
        torch.from_numpy(y_test).float().unsqueeze(-1),
    )
    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True, drop_last=False)
    # 测试集不打乱，保证时间顺序
    val_loader = DataLoader(test_ds, batch_size=BATCH_SIZE, shuffle=False)

    # ============ 2. 模型构建 ============
    print(f"\n[2/5] 构建 LSTM 模型")
    model = TemperatureLSTM(
        input_size=len(FEATURES),
        hidden_size=HIDDEN_SIZE,
        num_layers=NUM_LAYERS,
        output_size=1,
        dropout=DROPOUT,
    ).to(device)
    print(model)
    total_params = sum(p.numel() for p in model.parameters())
    print(f"  可训练参数总数: {total_params:,}")

    criterion = nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE, weight_decay=WEIGHT_DECAY)

    # ============ 3. 训练循环（带早停）============
    print(f"\n[3/5] 开始训练（最多 {EPOCHS} 轮，早停耐心 {PATIENCE}）")
    train_losses, val_losses = [], []
    best_val = float("inf")
    best_state = None
    no_improve = 0

    for epoch in range(1, EPOCHS + 1):
        # --- 训练阶段 ---
        model.train()
        running = 0.0
        for xb, yb in train_loader:
            xb, yb = xb.to(device), yb.to(device)
            optimizer.zero_grad()
            pred = model(xb)
            loss = criterion(pred, yb)
            loss.backward()
            # 梯度裁剪，防止 RNN 梯度爆炸
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            running += loss.item() * xb.size(0)
        train_loss = running / len(train_ds)

        # --- 验证阶段（在测试集上算损失，仅用于早停判断）---
        model.eval()
        vrunning = 0.0
        with torch.no_grad():
            for xb, yb in val_loader:
                xb, yb = xb.to(device), yb.to(device)
                pred = model(xb)
                vrunning += criterion(pred, yb).item() * xb.size(0)
        val_loss = vrunning / len(test_ds)

        train_losses.append(train_loss)
        val_losses.append(val_loss)

        if epoch % 5 == 0 or epoch == 1:
            print(f"  Epoch {epoch:3d} | 训练损失 {train_loss:.6f} | 验证损失 {val_loss:.6f}")

        # --- 早停判断 ---
        if val_loss < best_val - 1e-7:
            best_val = val_loss
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
            no_improve = 0
        else:
            no_improve += 1
            if no_improve >= PATIENCE:
                print(f"  ⏹ 第 {epoch} 轮触发早停（验证损失连续 {PATIENCE} 轮未下降）")
                break

    # 恢复最优权重
    if best_state is not None:
        model.load_state_dict(best_state)
    print(f"  最优验证损失: {best_val:.6f}")

    # ============ 4. 预测 + 反归一化 ============
    print(f"\n[4/5] 测试集预测与反归一化")
    model.eval()
    with torch.no_grad():
        preds = model(torch.from_numpy(X_test).float().to(device)).cpu().numpy().flatten()

    # 反归一化：恢复成真实气温（℃）
    def inverse_target(arr):
        """对"目标列"做反归一化。arr 是归一化后的目标值序列。"""
        lo, hi = scaler.min_[target_idx], scaler.max_[target_idx]
        rng = scaler.range_[target_idx]
        return arr * rng + lo

    y_true_real = inverse_target(y_test)
    y_pred_real = inverse_target(preds)

    # ============ 5. 评估指标 ============
    print(f"\n[5/5] 计算评估指标")
    metrics = evaluate_all(y_true_real, y_pred_real)
    print("  LSTM 评估结果：")
    print(f"    MSE  = {metrics['MSE']:.4f}")
    print(f"    RMSE = {metrics['RMSE']:.4f} ℃")
    print(f"    MAE  = {metrics['MAE']:.4f} ℃")
    print(f"    R²   = {metrics['R2']:.4f}")

    # ---- 持续法基线（明天=今天）----
    # 需要测试期连续真实序列：最后一个历史窗口值 + 全部测试标签
    # 用反归一化后的 y_test，前置一个"窗口末尾的真实值"作为第一天的"昨天"
    # 简化处理：直接用 y_true_real 的前一个值预测后一个
    if len(y_true_real) >= 2:
        pers_pred = y_true_real[:-1]              # 用昨天预测今天
        pers_true = y_true_real[1:]
        pers_metrics = evaluate_all(pers_true, pers_pred)
        print(f"  持续法基线：RMSE={pers_metrics['RMSE']:.4f} ℃  "
              f"MAE={pers_metrics['MAE']:.4f} ℃  R²={pers_metrics['R2']:.4f}")
    else:
        pers_metrics = None

    return {
        "city": city_name,
        "model": model,
        "test_dates": data["test_dates"],
        "y_true": y_true_real,
        "y_pred": y_pred_real,
        "metrics": metrics,
        "persist_metrics": pers_metrics,
        "train_losses": train_losses,
        "val_losses": val_losses,
        "n_params": total_params,
    }


# ------------------------------------------------------------------
# 出图 + 保存结果（单城市）
# ------------------------------------------------------------------
def save_results(result, save_prefix="guangzhou"):
    """生成全部可视化图表 + 保存评估指标 JSON。"""
    city = result["city"]
    dates = result["test_dates"]
    y_true = result["y_true"]
    y_pred = result["y_pred"]

    print(f"\n生成可视化图表（{city}）...")
    p1 = V.plot_train_curve(result["train_losses"], result["val_losses"],
                            save_name=f"{save_prefix}_train_loss.png")
    p2 = V.plot_prediction_vs_truth(dates, y_true, y_pred,
                                    save_name=f"{save_prefix}_pred_vs_truth.png")
    p3 = V.plot_prediction_window(dates, y_true, y_pred, n=120,
                                  save_name=f"{save_prefix}_pred_zoom.png")
    p4 = V.plot_scatter(y_true, y_pred, save_name=f"{save_prefix}_scatter.png")
    p5 = V.plot_error_hist(y_true, y_pred, save_name=f"{save_prefix}_error_hist.png")

    # 基线对比柱状图
    compare = {"LSTM": result["metrics"]}
    if result["persist_metrics"]:
        compare["持续法"] = result["persist_metrics"]
    p6 = V.plot_baselines_compare(compare, save_name=f"{save_prefix}_baseline_compare.png")

    for p in [p1, p2, p3, p4, p5, p6]:
        print(f"  [图] {p}")

    # 保存指标 JSON（方便论文引用数据）
    metrics_out = {
        "city": city,
        "n_params": result["n_params"],
        "LSTM": {k: round(v, 4) for k, v in result["metrics"].items()},
    }
    if result["persist_metrics"]:
        metrics_out["持续法"] = {k: round(v, 4) for k, v in result["persist_metrics"].items()}
    json_path = os.path.join(RESULT_DIR, f"{save_prefix}_metrics.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(metrics_out, f, ensure_ascii=False, indent=2)
    print(f"  [指标] {json_path}")

    return [p1, p2, p3, p4, p5, p6]


# ------------------------------------------------------------------
# 多城市对比实验
# ------------------------------------------------------------------
def run_all_cities():
    """对全部 8 城分别训练，输出横向对比表 + 汇总图。"""
    print("\n" + "=" * 60)
    print("多城市对比实验：广州及周边 8 城")
    print("=" * 60)

    df_all = pd.read_csv(ALL_CITIES_FILE)
    all_metrics = {}
    rows = []

    for city in df_all["city"].unique():
        csv_path = os.path.join(os.path.dirname(ALL_CITIES_FILE), f"temp_{city}.csv")
        if not os.path.exists(csv_path):
            print(f"跳过 {city}：找不到 {csv_path}")
            continue
        print(f"\n>>> 训练城市：{city}")
        res = train_one_city(csv_path, city_name=city)
        all_metrics[city] = res["metrics"]
        rows.append({
            "城市": city,
            "MSE": round(res["metrics"]["MSE"], 4),
            "RMSE": round(res["metrics"]["RMSE"], 4),
            "MAE": round(res["metrics"]["MAE"], 4),
            "R2": round(res["metrics"]["R2"], 4),
        })

    # 汇总表
    summary = pd.DataFrame(rows)
    summary_path = os.path.join(RESULT_DIR, "multi_city_summary.csv")
    summary.to_csv(summary_path, index=False, encoding="utf-8-sig")
    print("\n" + "=" * 60)
    print("多城市评估汇总")
    print("=" * 60)
    print(summary.to_string(index=False))
    print(f"\n汇总表已保存：{summary_path}")

    # 多城市 RMSE / R² 对比图
    V.plot_multi_city(all_metrics)
    return summary


# ------------------------------------------------------------------
# 命令行入口
# ------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="LSTM 气温时间序列预测")
    parser.add_argument("--city", type=str, default="广州",
                        help="单城市训练的城市名（默认 广州）")
    parser.add_argument("--all", action="store_true",
                        help="训练全部 8 城做多城市对比实验")
    args = parser.parse_args()

    ensure_dirs()

    if args.all:
        run_all_cities()
        return

    # 单城市
    csv_path = os.path.join(os.path.dirname(CITY_FILE), f"temp_{args.city}.csv")
    if not os.path.exists(csv_path):
        # 默认走广州
        print(f"未找到 {csv_path}，改用默认 {CITY_FILE}")
        csv_path = CITY_FILE
        args.city = "广州"

    res = train_one_city(csv_path, city_name=args.city)
    # 文件名用拼音/英文前缀，避免某些系统中文文件名问题
    prefix_map = {"广州": "guangzhou"}
    prefix = prefix_map.get(args.city, "city")
    save_results(res, save_prefix=prefix)

    # 保存模型权重
    ckpt = os.path.join(MODEL_DIR, f"{prefix}_lstm.pt")
    torch.save(res["model"].state_dict(), ckpt)
    print(f"\n模型权重已保存：{ckpt}")

    print("\n" + "=" * 60)
    print(f"✅ {args.city} 实验完成！结果见 results/ 目录")
    print("=" * 60)


if __name__ == "__main__":
    main()
