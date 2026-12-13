# -*- coding: utf-8 -*-
"""生成报告用图：软件框架图、数据流图、项目层次结构图"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
OUT = os.path.dirname(os.path.abspath(__file__))


def box(ax, x, y, w, h, text, fc="#0f2b45", ec="#00c8e0", fs=9.5, tc="#eaf9ff", bold=False, r=0.06):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.02,rounding_size={r}",
                                linewidth=1.1, edgecolor=ec, facecolor=fc))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=tc,
            fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, p1, p2, color="#7fd4e6", style="-|>", lw=1.2, ls="-"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=11,
                                 linewidth=lw, color=color, linestyle=ls, shrinkA=2, shrinkB=2))


# ---------------- 1. 软件框架图 ----------------
fig, ax = plt.subplots(figsize=(10.4, 6.6), dpi=200)
ax.set_xlim(0, 12); ax.set_ylim(0, 8); ax.axis("off")
ax.text(6, 7.6, "水文自动测报系统 软件框架图", ha="center", fontsize=14, fontweight="bold", color="#0b2540")

box(ax, 0.6, 6.3, 4.6, 0.8, "Web 前端（Flask 模板 + 原生 JS + Leaflet）", "#123c5c", "#38f0d0", 9, bold=True)
box(ax, 5.4, 6.3, 3.0, 0.8, "REST 接口层", "#123c5c", "#38f0d0", 9.5, bold=True)
box(ax, 8.6, 6.3, 2.8, 0.8, "MQTT 入库程序", "#123c5c", "#38f0d0", 9.5, bold=True)

box(ax, 0.6, 4.9, 4.6, 0.9, "页面：驾驶舱 / 一张图 / 实时监控(列表·地图) /\n查询 / 预警 / 测站管理 / 用户管理", "#0e2f4a", "#2f8fff", 8.6)
box(ax, 5.4, 4.9, 3.0, 0.9, "认证 · 数据查询 · 预警判定 · 统计", "#0e2f4a", "#2f8fff", 8.6)
box(ax, 8.6, 4.9, 2.8, 0.9, "订阅 · 校验 · 注册判定 · 拆要素", "#0e2f4a", "#2f8fff", 8.6)

box(ax, 2.2, 3.3, 7.6, 0.9, "PostgreSQL 16（Docker 容器 kunes-pg）\ndevice · element · raw_message · production · alarm · alarm_rule · app_user · reject_log", "#0c2942", "#ffb020", 8.6, bold=False)

box(ax, 2.2, 1.9, 3.4, 0.8, "EMQX 5.8（MQTT Broker）", "#0c2942", "#b388ff", 9, bold=True)
box(ax, 6.2, 1.9, 3.6, 0.8, "4G / 北斗 通信链路", "#0c2942", "#b388ff", 9, bold=True)
box(ax, 2.2, 0.5, 7.6, 0.8, "遥测终端 RTU + 传感器（水位 · 流量 · 雨量 · 水质 · 气象）", "#0c2942", "#ff7ab6", 9, bold=True)

arrow(ax, (2.9, 6.3), (2.9, 5.8)); arrow(ax, (6.9, 6.3), (6.9, 5.8)); arrow(ax, (10.0, 6.3), (10.0, 5.8))
arrow(ax, (2.9, 4.9), (4.6, 4.2), ls="--"); arrow(ax, (6.9, 4.9), (6.9, 4.2), ls="--"); arrow(ax, (10.0, 4.9), (7.6, 4.2), ls="--")
arrow(ax, (6.0, 3.3), (5.0, 2.7)); arrow(ax, (8.0, 3.3), (8.0, 2.7))
arrow(ax, (3.9, 1.9), (3.9, 1.3)); arrow(ax, (8.0, 1.9), (8.0, 1.3))
arrow(ax, (4.2, 1.9), (6.0, 1.9), color="#b388ff", style="-|>")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_framework.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------- 2. 数据流图 ----------------
fig, ax = plt.subplots(figsize=(10.4, 6.0), dpi=200)
ax.set_xlim(0, 12); ax.set_ylim(0, 7.4); ax.axis("off")
ax.text(6, 7.0, "水文自动测报系统 数据流图", ha="center", fontsize=14, fontweight="bold", color="#0b2540")

box(ax, 0.3, 3.6, 1.9, 1.5, "传感器\n+ RTU", "#eef6fb", "#2f8fff", 9.5, "#0b2540", True)
box(ax, 2.7, 3.6, 1.9, 1.5, "EMQX\nMQTT Broker", "#eef6fb", "#00a884", 9.5, "#0b2540", True)
box(ax, 5.1, 4.5, 2.2, 0.9, "报文校验 / 注册判定", "#eef6fb", "#00a884", 9, "#0b2540")
box(ax, 5.1, 3.0, 2.2, 0.9, "拆要素 + 量程质控", "#eef6fb", "#00a884", 9, "#0b2540")

box(ax, 7.9, 4.6, 2.0, 1.0, "production\n生产表", "#fdeee0", "#e08a2e", 9.5, "#3a1f00", True)
box(ax, 7.9, 3.2, 2.0, 0.8, "raw_message\n原始报文", "#fdeee0", "#e08a2e", 8.6, "#3a1f00")
box(ax, 7.9, 2.0, 2.0, 0.8, "alarm / alarm_rule\n预警", "#fdeee0", "#e08a2e", 8.6, "#3a1f00")
box(ax, 2.6, 0.6, 1.9, 1.0, "reject_log\n丢弃留痕", "#f7e3e3", "#c94a4a", 8.6, "#4a1010")

box(ax, 10.4, 4.0, 1.4, 1.9, "Web\n前端", "#e9f7ef", "#00a884", 10, "#0b2540", True)

arrow(ax, (2.2, 4.35), (2.7, 4.35))
ax.text(2.25, 4.55, "报文", fontsize=7.5, color="#33556b")
arrow(ax, (4.6, 4.35), (5.1, 4.9))
ax.text(4.55, 4.95, "订阅", fontsize=7.5, color="#33556b")
arrow(ax, (6.2, 4.5), (6.2, 3.9))
arrow(ax, (7.3, 4.85), (7.9, 5.05)); ax.text(7.35, 5.15, "入库", fontsize=7.5, color="#33556b")
arrow(ax, (7.3, 4.6), (7.9, 3.6)); ax.text(7.3, 3.9, "原始", fontsize=7.5, color="#33556b")
arrow(ax, (7.3, 3.3), (7.9, 2.4)); ax.text(7.3, 2.8, "超限", fontsize=7.5, color="#33556b")
arrow(ax, (5.05, 4.72), (3.9, 1.62), color="#c94a4a", ls="--")
ax.text(3.05, 3.2, "未注册\n→ 丢弃", fontsize=7.5, color="#c94a4a")
arrow(ax, (9.9, 5.1), (10.4, 5.0)); ax.text(9.95, 5.3, "查询", fontsize=7.5, color="#33556b")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_dataflow.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------- 3. 项目层次结构图 ----------------
fig, ax = plt.subplots(figsize=(10.4, 6.4), dpi=200)
ax.set_xlim(0, 12); ax.set_ylim(0, 7.8); ax.axis("off")
ax.text(6, 7.45, "项目层次结构图", ha="center", fontsize=14, fontweight="bold", color="#0b2540")

box(ax, 4.6, 6.6, 2.8, 0.7, "水文测报系统项目", "#0f3b5c", "#00c8e0", 10, "#ffffff", True)

groups = [
    ("数据层", 0.3, ["db/01_schema.sql", "db/02_devices.sql", "db/03_app.sql", "db/04_web2.sql"]),
    ("服务层", 2.7, ["bridge/ingest.py", "simulator/keepalive.py", "webapp/app.py", "API 路由"]),
    ("前端", 5.1, ["templates/*.html", "static/app.css", "static/app.js", "static/map_leaflet.js"]),
    ("部署", 7.5, ["docker-compose.yml", "start_web.ps1", "stop_web.ps1", "README.md"]),
    ("文档", 9.9, ["设计报告.docx", "程序设计.docx", "数据库结构表.xlsx", "QGIS 工程"]),
]
for name, x, items in groups:
    box(ax, x, 5.35, 1.9, 0.62, name, "#123c5c", "#38f0d0", 9.5, "#ffffff", True)
    arrow(ax, (6.0, 6.6), (x + 0.95, 5.97), color="#7fd4e6")
    for i, it in enumerate(items):
        box(ax, x, 4.35 - i * 0.82, 1.9, 0.6, it, "#eef6fb", "#8fb6d2", 7.8, "#1b3a52")
        if i == 0:
            arrow(ax, (x + 0.95, 5.35), (x + 0.95, 4.95), color="#7fd4e6")
        else:
            arrow(ax, (x + 0.95, 4.35 - (i - 1) * 0.82), (x + 0.95, 4.35 - i * 0.82 + 0.6), color="#b9d3e2")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_hierarchy.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)
print("figs saved")
