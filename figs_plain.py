# -*- coding: utf-8 -*-
"""普通风格功能模块图与 Chen 式 E-R 图（黑白、宋体、直角框）"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

plt.rcParams["font.sans-serif"] = ["SimSun", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
OUT = os.path.dirname(os.path.abspath(__file__))
LW = 0.8


def frame(figsize, ymax=100):
    fig, ax = plt.subplots(figsize=figsize, dpi=220)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    return fig, ax


def box(ax, x0, y0, x1, y1, text="", size=9, z=2):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="white", edgecolor="black", linewidth=LW, zorder=z))
    if text:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, text, ha="center", va="center",
                fontsize=size, zorder=z + 1, fontfamily="SimHei")


def line(ax, xs, ys, z=1.5):
    ax.plot(xs, ys, color="black", linewidth=LW, zorder=z)


# ---------------- 功能模块图 ----------------
fig, ax = frame((7.2, 4.3))
box(ax, 30, 90, 70, 97, "水文自动测报系统", 11)
xs = [10, 28, 46, 64, 82]
mods = [
    ("信息采集", ["传感器接入", "采集控制 RTU", "设备注册", "时钟同步"]),
    ("数据传输", ["MQTT 发布", "报文校验", "数据入库", "断点续传"]),
    ("数据存储", ["设备档案", "原始报文", "要素观测", "质控与备份"]),
    ("数据分析", ["统计整编", "越限判断", "多站对比", "预报接口"]),
    ("应用服务", ["流域一张图", "实时监控", "预警管理", "查询与导出"]),
]
line(ax, [50, 50], [90, 87.5])
line(ax, [xs[0] + 0.2, xs[-1] - 0.2], [87.5, 87.5])
for xc, (name, subs) in zip(xs, mods):
    line(ax, [xc, xc], [87.5, 84])
    box(ax, xc - 8, 77, xc + 8, 84, name, 9.5)
    line(ax, [xc, xc], [77, 75])
    box(ax, xc - 8, 20, xc + 8, 75)
    for k, s in enumerate(subs):
        ax.text(xc, 67 - k * 12, s, ha="center", va="center", fontsize=8.2, zorder=4, fontfamily="SimSun")
fig.tight_layout(pad=0.2)
fig.savefig(os.path.join(OUT, "fig_modules3.png"), facecolor="white")
plt.close(fig)

# ---------------- Chen 式 E-R 图 ----------------
fig, ax = frame((7.4, 4.6), ymax=96)


def diamond(cx, cy, w, h, text):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    ax.add_patch(Polygon(pts, closed=True, facecolor="white", edgecolor="black", linewidth=LW, zorder=2))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=8.5, zorder=4, fontfamily="SimSun")


def ent(cx, cy, name, w=16, h=7):
    box(ax, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, name, 9.5)


ent(13, 86, "device 设备档案")
ent(13, 32, "element 要素字典")
ent(46, 86, "raw_message 原始报文", w=24)
ent(46, 58, "production 生产表", w=18)
ent(82, 80, "alarm 告警")
ent(82, 34, "alarm_rule 预警阈值", w=22)

diamond(28, 86, 10, 7, "产生")
diamond(30, 70, 10, 7, "记录")
diamond(30, 46, 10, 7, "组成")
diamond(48, 20, 10, 7, "设置")
diamond(82, 57, 10, 7, "判定")

line(ax, [21, 23], [86, 86])
line(ax, [33, 34], [86, 86])
ax.text(21.6, 87.6, "1", fontsize=8, ha="center", va="center", zorder=5)
ax.text(33.4, 87.6, "n", fontsize=8, ha="center", va="center", zorder=5)

line(ax, [13, 30], [82.5, 70])
line(ax, [30, 38], [70, 61.5])
ax.text(14.6, 80.6, "1", fontsize=8, ha="center", va="center", zorder=5)
ax.text(38.8, 64.4, "n", fontsize=8, ha="center", va="center", zorder=5)

line(ax, [13, 30], [35.5, 46])
line(ax, [30, 40], [46, 54.5])
ax.text(14.6, 37.6, "1", fontsize=8, ha="center", va="center", zorder=5)
ax.text(39.4, 54.6, "n", fontsize=8, ha="center", va="center", zorder=5)

line(ax, [18, 48], [28.5, 20])
line(ax, [48, 72], [20, 29.5])
ax.text(19.6, 27.8, "1", fontsize=8, ha="center", va="center", zorder=5)
ax.text(68.5, 28.6, "n", fontsize=8, ha="center", va="center", zorder=5)

line(ax, [82, 82], [37.5, 57])
line(ax, [82, 82], [57, 76.5])
ax.text(83.6, 41.5, "1", fontsize=8, ha="center", va="center", zorder=5)
ax.text(83.6, 72.5, "n", fontsize=8, ha="center", va="center", zorder=5)

ax.text(3, 4, "注：矩形为实体，菱形为联系，连线旁的 1、n 表示一对多；各实体属性见表 17—表 22。",
        fontsize=8, ha="left", va="center", fontfamily="SimSun")
fig.tight_layout(pad=0.2)
fig.savefig(os.path.join(OUT, "fig_er3.png"), facecolor="white")
plt.close(fig)
print("saved fig_modules3 / fig_er3")
