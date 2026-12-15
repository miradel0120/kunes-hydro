# -*- coding: utf-8 -*-
"""重画第六章三张图：层次模型、功能模块图、数据库 E-R 图（黑白、宋体、直角框、细线）"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

plt.rcParams["font.sans-serif"] = ["SimSun", "SimHei", "Microsoft YaHei"]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.dirname(os.path.abspath(__file__))
LW = 0.8


def frame(figsize, ymax=100):
    fig, ax = plt.subplots(figsize=figsize, dpi=220)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    return fig, ax


def box(ax, x0, y0, x1, y1, text, size=10, bold=False, gray=False, lw=LW, z=2):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="#f2f2f2" if gray else "white",
                           edgecolor="black", linewidth=lw, zorder=z))
    if text:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, text, ha="center", va="center",
                fontsize=size, fontweight="bold" if bold else "normal", color="black",
                linespacing=1.45, zorder=z + 1,
                fontfamily="SimHei" if bold else "SimSun")


def line(ax, xs, ys, z=1.5):
    ax.plot(xs, ys, color="black", linewidth=LW, solid_capstyle="butt", zorder=z)


def arrow(ax, x1, y1, x2, y2, style="-|>", lw=LW):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=8,
                                 linewidth=lw, color="black", shrinkA=0, shrinkB=0, zorder=1.6))


# ---------------- 图 6 层次模型 ----------------
fig, ax = frame((7.0, 4.34))
layers = [
    ("应用层", "流域一张图、驾驶舱、实时监控、查询统计、预警管理、系统管理"),
    ("服务层", "REST API、数据查询与统计、越限判断与告警、用户认证与权限"),
    ("数据层", "PostgreSQL 16：device、element、raw_message、production、alarm、alarm_rule"),
    ("传输层", "MQTT（EMQX 5.8），主题 hydro/kunes/{站码}/data；4G 公网 / 北斗短报文"),
    ("感知层", "39 个遥测站（雨量、水位、流量、水质、气象），RTU 与传感器"),
]
top = 92
h = 13.5
gap = 4
for i, (name, desc) in enumerate(layers):
    y1 = top - i * (h + gap)
    y0 = y1 - h
    box(ax, 4, y0, 18, y1, name, size=11, bold=True, gray=True)
    box(ax, 18, y0, 92, y1, desc, size=8.5)
    if i < len(layers) - 1:
        arrow(ax, 89, y0 - 0.4, 89, y0 - gap + 0.4, style="<|-|>", lw=0.9)
ax.text(4, 4, "注：数据自下而上传输，控制指令自上而下下达。", fontsize=8, ha="left", va="center", fontfamily="SimSun")
fig.tight_layout(pad=0.2)
fig.savefig(os.path.join(OUT, "fig_layers2.png"), facecolor="white")
plt.close(fig)

# ---------------- 图 7 功能模块图 ----------------
fig, ax = frame((7.0, 4.62))
box(ax, 33, 87, 67, 96, "水文自动测报系统", size=11, bold=True)
mods = [
    ("信息采集", ["传感器接入", "RTU 采集", "设备注册", "时钟同步"]),
    ("数据传输", ["MQTT 发布", "报文校验", "数据入库", "断点续传"]),
    ("数据存储", ["设备档案", "原始报文", "要素观测", "质控与备份"]),
    ("数据分析", ["统计整编", "越限判断", "多站对比", "预报接口"]),
    ("应用服务", ["流域一张图", "驾驶舱与监控", "预警管理", "查询与导出"]),
]
xs = [9, 29.5, 50, 70.5, 91]
bw = 16
for (name, subs), xc in zip(mods, xs):
    x0, x1 = xc - bw / 2, xc + bw / 2
    line(ax, [xc, xc], [70, 16])
    for j, s in enumerate(subs):
        sy1 = 60 - j * 14
        box(ax, x0 + 0.5, sy1 - 8, x1 - 0.5, sy1, s, size=8.5)
    box(ax, x0, 70, x1, 80, name, size=9.5, bold=True)
    line(ax, [50, 50], [87, 83.5])
    line(ax, [50, xc], [83.5, 83.5])
    line(ax, [xc, xc], [83.5, 80])
fig.tight_layout(pad=0.2)
fig.savefig(os.path.join(OUT, "fig_modules2.png"), facecolor="white")
plt.close(fig)

# ---------------- 图 16 数据库 E-R 图 ----------------
fig, ax = frame((7.2, 5.33), ymax=112)


def entity(x0, y0, x1, name, attrs, h):
    y1 = y0 + h
    box(ax, x0, y0, x1, y1, "")
    ax.add_patch(Rectangle((x0, y1 - 5.2), x1 - x0, 5.2, facecolor="#f2f2f2", edgecolor="black", linewidth=LW, zorder=3))
    ax.text((x0 + x1) / 2, y1 - 2.6, name, ha="center", va="center", fontsize=9.5,
            fontweight="bold", zorder=4, fontfamily="SimHei")
    for k, a in enumerate(attrs):
        ax.text(x0 + 1.2, y1 - 7.6 - k * 4.1, a, ha="left", va="center", fontsize=7.8, zorder=4, fontfamily="SimSun")


def card(x, y, s, ha="center", va="center"):
    ax.text(x, y, s, ha=ha, va=va, fontsize=7.8, color="black", zorder=5, fontfamily="SimSun")


entity(3, 78, 25, "device 设备档案",
       ["PK station", "name / dev_type", "lon / lat / elev_m", "registered / last_seen"], 23.6)
entity(3, 44, 25, "element 要素字典",
       ["PK code", "name / unit", "dev_type", "min_val / max_val"], 23.6)
entity(33, 86, 55, "raw_message 原始报文",
       ["PK id", "FK station", "seq / msg_time / payload"], 19.5)
entity(33, 58, 55, "production 生产表",
       ["PK id", "FK station, element", "ts / value / quality", "UNIQUE(station,element,ts)"], 23.6)
entity(64, 80, 86, "alarm 告警",
       ["PK id", "FK station, element", "ts / level / value", "message"], 23.6)
entity(64, 44, 86, "alarm_rule 预警阈值",
       ["PK id", "FK element", "level / op / threshold", "enabled"], 23.6)

# 关系线（1 : n）
line(ax, [25, 33], [96.5, 96.5]); card(26.5, 98, "1"); card(31.5, 98, "n")
line(ax, [25, 28], [84, 84]); line(ax, [28, 28], [84, 70]); line(ax, [28, 33], [70, 70])
card(26.3, 85.2, "1"); card(31.5, 71.3, "n")
line(ax, [14, 14], [101.6, 108]); line(ax, [14, 75], [108, 108]); line(ax, [75, 75], [108, 103.6])
card(14.6, 103, "1", ha="left"); card(74.4, 105, "n", ha="right")
line(ax, [25, 33], [56, 66]); card(26.3, 57.5, "1"); card(31.5, 66.8, "n")
line(ax, [25, 64], [50, 50]); card(26.5, 51.4, "1"); card(62.3, 51.4, "n")
line(ax, [75, 75], [80, 67.6]); card(75.6, 79, "1", ha="left"); card(75.6, 69, "n", ha="left")

box(ax, 30, 8, 92, 30, "")
ax.text(31.5, 26.5, "其他表（与上述主表无外键连接）：", fontsize=8.2, ha="left", va="center", fontweight="bold", fontfamily="SimHei")
ax.text(31.5, 18.5,
        "app_user 用户　reject_log 丢弃留痕　bridge_heartbeat 入库心跳\n"
        "sim_control 断网控制　retransmit_log 补传记录　measurement 历史兼容",
        fontsize=7.8, ha="left", va="center", linespacing=1.7, fontfamily="SimSun")
ax.text(3, 3, "注：连线上的 1、n 表示一对多关系。", fontsize=8, ha="left", va="center", fontfamily="SimSun")

fig.tight_layout(pad=0.2)
fig.savefig(os.path.join(OUT, "fig_er2.png"), facecolor="white")
plt.close(fig)
print("saved fig_layers2 / fig_modules2 / fig_er2")
