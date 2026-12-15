# -*- coding: utf-8 -*-
"""通信系统拓扑图"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
OUT = os.path.dirname(os.path.abspath(__file__))

fig, ax = plt.subplots(figsize=(11.2, 6.4), dpi=200)
ax.set_xlim(0, 14); ax.set_ylim(0, 8.4); ax.axis("off")
ax.text(7, 8.0, "水文自动测报系统 通信系统拓扑", ha="center", fontsize=14, fontweight="bold", color="#0b2540")


def box(x, y, w, h, title, sub="", fc="#eef6fb", ec="#2f8fff", tc="#0b2540"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.08",
                                linewidth=1.2, edgecolor=ec, facecolor=fc))
    ax.text(x + w / 2, y + h - 0.26, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color=tc)
    if sub:
        ax.text(x + w / 2, y + h / 2 - 0.18, sub, ha="center", va="center", fontsize=8, color="#33556b")


def arrow(p1, p2, label="", color="#5b8fb9", ls="-"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=11, lw=1.3,
                                 color=color, linestyle=ls, shrinkA=3, shrinkB=3))
    if label:
        ax.text((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2 + 0.16, label, ha="center", fontsize=7.5, color="#456b86")


# 遥测站
box(0.35, 4.4, 2.7, 2.2, "遥测站（39 个）", "RTU + 传感器\n雨量 / 水位 / 流量 / 水质 / 气象", fc="#eef6fb", ec="#2f8fff")
box(0.35, 1.2, 2.7, 2.0, "供电与防护", "太阳能板 + 蓄电池\n避雷针 / SPD / 接地 ≤4 Ω", fc="#f3f8ec", ec="#7fa35a")

# 通信信道
box(3.7, 5.0, 2.9, 1.6, "4G 公网（主）", "RTU → 基站 → 公网", fc="#eef6fb", ec="#00a884")
box(3.7, 2.8, 2.9, 1.6, "北斗短报文（备）", "RDSS → 中心指挥机", fc="#fff6e5", ec="#e08a2e")
ax.add_patch(FancyArrowPatch((3.05, 5.9), (3.7, 5.8), arrowstyle="-|>", mutation_scale=11, lw=1.3, color="#5b8fb9"))
ax.add_patch(FancyArrowPatch((3.05, 3.6), (3.7, 3.6), arrowstyle="-|>", mutation_scale=11, lw=1.3, color="#b07a2a"))
ax.text(3.1, 6.2, "MQTT", fontsize=7.5, color="#456b86")
ax.text(3.1, 3.95, "北斗", fontsize=7.5, color="#b07a2a")

# 中心站
box(7.4, 4.6, 3.0, 2.0, "中心站（EMQX 5.8）", "MQTT Broker 1883 / 8083\n主题 hydro/kunes/{站码}/data", fc="#e9f7ef", ec="#00a884")
box(7.4, 2.2, 3.0, 1.7, "入库程序", "校验 → 注册判定 → 生产表\n→ 告警判定", fc="#eef6fb", ec="#2f8fff")
box(7.4, 0.3, 3.0, 1.5, "Web 平台", "驾驶舱 / 一张图 / 查询\n预警 / MQTT 数据", fc="#eef6fb", ec="#2f8fff")
box(11.2, 4.6, 2.4, 2.0, "PostgreSQL 16", "device / production\nraw_message / alarm", fc="#fdeee0", ec="#e08a2e")
box(11.2, 2.2, 2.4, 1.7, "用户", "浏览器 8080\nadmin / operator / viewer", fc="#f4f0fb", ec="#8e5bb5")

arrow((6.6, 5.9), (7.4, 5.7), "4G")
arrow((6.6, 3.4), (7.4, 4.8), "北斗")
arrow((8.9, 4.6), (8.9, 3.9), "订阅")
arrow((8.9, 2.2), (8.9, 1.8), "查询")
arrow((10.4, 3.5), (11.2, 4.8), "写入")
arrow((10.4, 1.3), (11.2, 3.4), "HTTP")
arrow((10.2, 0.9), (10.2, 0.6), "")
ax.add_patch(FancyArrowPatch((1.7, 3.2), (1.7, 4.4), arrowstyle="-|>", mutation_scale=10, lw=1.1, color="#7fa35a", linestyle="--"))
ax.text(1.85, 3.65, "供电", fontsize=7.2, color="#5b7f99")
ax.text(0.5, 0.25, "说明：遥测站采集的数据经 4G 公网或北斗短报文送到中心站 EMQX，入库程序订阅后写入 PostgreSQL，"
                   "Web 平台读库展示；北斗用于公网盲区的兜底通道。", fontsize=8.2, color="#33556b")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_comm.png"), bbox_inches="tight", facecolor="white")
print("fig_comm.png saved")
