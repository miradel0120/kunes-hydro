# -*- coding: utf-8 -*-
"""生成程序设计的两张图：层次模型、功能模块图"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.dirname(os.path.abspath(__file__))


def box(ax, x, y, w, h, text, fc, ec="#333333", fs=10, bold=False, tc="#1a1a1a"):
    b = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                       linewidth=1.1, edgecolor=ec, facecolor=fc)
    ax.add_patch(b)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=tc, fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, p1, p2, style="-|>", color="#555555"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=12,
                                 linewidth=1.1, color=color, shrinkA=2, shrinkB=2))


# ---------------- 层次模型 ----------------
fig, ax = plt.subplots(figsize=(9.2, 6.4), dpi=200)
ax.set_xlim(0, 10); ax.set_ylim(0, 7.2); ax.axis("off")

layers = [
    ("应用层", "GIS 一张图 · 实时监视 · 曲线图表 · 预警发布 · 报表导出 · 用户权限", "#DCE9F7"),
    ("服务层", "REST API · WebSocket 推送 · 统计分析 · 越限判断 · 预报接口", "#E3F0DC"),
    ("数据层", "PostgreSQL：设备档案 · 原始报文 · 要素观测 · 告警 · 视图", "#FBEBD3"),
    ("传输层", "MQTT Broker（EMQX）· 4G/北斗链路 · 主题路由 · 断点续传", "#F6DCDC"),
    ("感知层", "传感器（水位/雨量/流速/水质/气象）· RTU 采集 · 设备注册", "#E8E3F3"),
]
y = 0.7
for i, (name, desc, color) in enumerate(layers):
    box(ax, 1.0, y, 2.0, 0.95, name, color, fs=12, bold=True)
    box(ax, 3.2, y, 6.0, 0.95, desc, "#FFFFFF", fs=9.5)
    y += 1.18

for i in range(len(layers) - 1):
    x = 7.9
    y1 = 0.7 + i * 1.18 + 0.95
    arrow(ax, (x, y1), (x, y1 + 0.23))
    arrow(ax, (x + 0.35, y1 + 0.23), (x + 0.35, y1))

ax.text(5.0, 6.85, "水文自动测报系统 层次模型", ha="center", fontsize=14, fontweight="bold")
ax.text(0.55, 0.4, "↑ 数据流", fontsize=8.5, color="#666666")
ax.text(0.55, 0.15, "↓ 控制流", fontsize=8.5, color="#666666")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_layers.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------- 功能模块图 ----------------
fig, ax = plt.subplots(figsize=(11.2, 6.6), dpi=200)
ax.set_xlim(0, 13.0); ax.set_ylim(0, 7.6); ax.axis("off")

box(ax, 4.6, 6.7, 3.8, 0.72, "水文自动测报系统", "#C9D9F0", fs=13, bold=True)

groups = [
    ("信息获取", ["传感器接入", "采集控制 RTU", "设备注册", "时钟同步"], "#E8E3F3"),
    ("数据传输", ["MQTT 发布", "报文校验", "数据入库", "断点续传"], "#F6DCDC"),
    ("数据存储", ["设备档案", "原始报文", "要素观测", "质控与备份"], "#FBEBD3"),
    ("数据分析", ["统计整编", "越限判断", "多站对比", "预报接口"], "#E3F0DC"),
    ("应用服务", ["GIS 一张图", "实时监视", "预警发布", "报表导出"], "#DCE9F7"),
]
W = 2.24
xs = [0.25, 2.85, 5.45, 8.05, 10.65]
for (name, items, color), x in zip(groups, xs):
    box(ax, x, 5.25, W, 0.62, name, color, fs=11.5, bold=True)
    arrow(ax, (6.5, 6.7), (x + W / 2, 5.87), color="#888888")
    # 竖向"脊线"连接 4 个子模块
    spine_x = x + 0.18
    ax.plot([spine_x, spine_x], [5.25, 4.10 - 3 * 0.90], color="#888888", linewidth=1.0)
    for j, it in enumerate(items):
        y = 3.55 - j * 0.90
        box(ax, x + 0.30, y, W - 0.30, 0.56, it, "#FFFFFF", fs=9.6)
        ax.plot([spine_x, x + 0.30], [y + 0.28, y + 0.28], color="#888888", linewidth=1.0)

ax.text(6.5, 0.25, "功能模块图：上层为系统，第二层为五大功能，第三层为各功能包含的模块",
        ha="center", fontsize=9, color="#666666")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_modules.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)
print("figs saved")
