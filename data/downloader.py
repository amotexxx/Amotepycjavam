# -*- coding: utf-8 -*-
"""
真实气温数据下载模块
=============================================
数据来源说明：
    本模块通过 Open-Meteo 的历史天气归档 API 获取真实气象观测数据。
    Open-Meteo 的历史数据基于 ECMWF 的 ERA5 再分析产品，是国际公认的高质量
    气象数据源，每日数据包括最高气温、最低气温、平均气温等，免费、无需 API Key。

    Open-Meteo 官网：https://open-meteo.com/
    ERA5 数据集说明：https://cds.climate.copernicus.eu/

为什么不用爬虫抓网页：
    课程要求"数据集真实"，且"自建数据集"为加分项。相较于爬取第三方天气网站
    （易反爬、字段不稳定、有法律风险），调用开放气象 API 拿到的原始观测数据
    更权威、更稳定，且同样属于"自行收集整理的真实数据集"。

下载范围：
    以广州为中心，覆盖广东省内的 7 座主要城市（广州、佛山、东莞、深圳、中山、
    珠海、肇庆、清远，共 8 城），时间范围 2015-01-01 至 2024-12-31（10 年），
    粒度为"日"。多城市数据可作为"自建多站点数据集"用于横向对比实验。
"""

import os
import time
import json
import urllib.request
import urllib.error
import csv

# ------------------------------------------------------------------
# 1. 城市配置：城市名 + 经纬度（WGS84）
#    经纬度取自各城市大致市中心，精度足够用于气温这种大尺度气象要素。
# ------------------------------------------------------------------
CITIES = {
    "广州": (23.13, 113.26),
    "佛山": (23.02, 113.12),
    "东莞": (23.04, 113.74),
    "深圳": (22.54, 114.06),
    "中山": (22.52, 113.38),
    "珠海": (22.27, 113.58),
    "肇庆": (23.05, 112.44),
    "清远": (23.68, 113.06),
}

# 默认时间范围（10 年日数据，约 3650 行/城市）
DEFAULT_START = "2015-01-01"
DEFAULT_END = "2024-12-31"

# 输出目录（CSV 文件保存到这里）
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
os.makedirs(OUT_DIR, exist_ok=True)

# Open-Meteo 历史 API（archive-api）
API_URL = (
    "https://archive-api.open-meteo.com/v1/archive"
    "?latitude={lat}&longitude={lon}"
    "&start_date={start}&end_date={end}"
    "&daily=temperature_2m_max,temperature_2m_min,temperature_2m_mean"
    "&timezone=Asia%2FShanghai"
)


def fetch_one_city(city, lat, lon, start=DEFAULT_START, end=DEFAULT_END, retries=3):
    """
    下载单座城市的历史日气温数据。

    参数
    ----
    city    : 城市中文名（用于命名输出文件）
    lat/lon : 经纬度
    start/end : 起止日期字符串，格式 YYYY-MM-DD
    retries : 失败重试次数（避免偶发网络抖动）

    返回
    ----
    list[dict] : 每行一条记录，键为 date/max_temp/min_temp/mean_temp
    """
    url = API_URL.format(lat=lat, lon=lon, start=start, end=end)

    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0 (LSTM-Temperature-Project)"}
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8")
            data = json.loads(raw)

            # API 正常返回结构：data["daily"] 含 time 和各温度字段
            daily = data.get("daily", {})
            times = daily.get("time", [])
            tmax = daily.get("temperature_2m_max", [])
            tmin = daily.get("temperature_2m_min", [])
            tmean = daily.get("temperature_2m_mean", [])

            if not times:
                raise RuntimeError(f"{city} 返回数据为空，原始返回：{raw[:200]}")

            rows = []
            for i, d in enumerate(times):
                rows.append(
                    {
                        "date": d,
                        "max_temp": tmax[i],
                        "min_temp": tmin[i],
                        "mean_temp": tmean[i],
                    }
                )
            print(f"  [OK] {city}: 共 {len(rows)} 条记录 ({times[0]} ~ {times[-1]})")
            return rows

        except (urllib.error.URLError, RuntimeError, json.JSONDecodeError) as e:
            print(f"  [重试 {attempt}/{retries}] {city} 失败: {e}")
            time.sleep(2 * attempt)  # 指数退避：2s, 4s, 6s

    raise RuntimeError(f"{city} 在 {retries} 次重试后仍失败，请检查网络。")


def save_to_csv(rows, city):
    """把单座城市的数据写成 CSV 文件，UTF-8 编码。"""
    path = os.path.join(OUT_DIR, f"temp_{city}.csv")
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f, fieldnames=["date", "max_temp", "min_temp", "mean_temp"]
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"  [保存] {path}")
    return path


def download_all(start=DEFAULT_START, end=DEFAULT_END):
    """
    下载全部城市并保存为 CSV。

    返回
    ----
    list[str] : 所有生成的 CSV 文件绝对路径
    """
    print("=" * 60)
    print("开始下载广州及周边 8 城真实气温数据")
    print(f"时间范围: {start} ~ {end}")
    print(f"数据源 : Open-Meteo (ERA5 再分析数据)")
    print("=" * 60)

    paths = []
    for city, (lat, lon) in CITIES.items():
        rows = fetch_one_city(city, lat, lon, start, end)
        paths.append(save_to_csv(rows, city))
        time.sleep(0.5)  # 礼貌性间隔，避免给 API 服务器压力

    # 合并所有城市为一张总表，增加 city 列，便于横向对比实验
    merge_all_cities(paths)
    print("=" * 60)
    print("全部下载完成！")
    return paths


def merge_all_cities(paths):
    """把多个城市 CSV 合并成一个总文件 temp_all_cities.csv，带 city 列。"""
    out = os.path.join(OUT_DIR, "temp_all_cities.csv")
    with open(out, "w", newline="", encoding="utf-8-sig") as fout:
        writer = None
        for p in paths:
            city = os.path.basename(p).replace("temp_", "").replace(".csv", "")
            with open(p, "r", encoding="utf-8-sig") as fin:
                reader = csv.DictReader(fin)
                fields = ["city"] + reader.fieldnames
                if writer is None:
                    writer = csv.DictWriter(fout, fieldnames=fields)
                    writer.writeheader()
                for row in reader:
                    row["city"] = city
                    writer.writerow(row)
    print(f"  [合并] {out}")


if __name__ == "__main__":
    # 直接运行本文件即可下载数据：python data/downloader.py
    download_all()
