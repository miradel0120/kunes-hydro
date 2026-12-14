# -*- coding: utf-8 -*-
"""数据库 E-R 图"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
OUT = os.path.dirname(os.path.abspath(__file__))

fig, ax = plt.subplots(figsize=(11.2, 6.8), dpi=200)
ax.set_xlim(0, 14); ax.set_ylim(0, 9); ax.axis("off")
ax.text(7, 8.6, "数据库 E-R 图（hydro schema）", ha="center", fontsize=14, fontweight="bold", color="#0b2540")


def ent(x, y, w, h, title, fields, fc="#eef6fb", ec="#2f8fff"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.08",
                                linewidth=1.2, edgecolor=ec, facecolor=fc))
    ax.text(x + w / 2, y + h - 0.22, title, ha="center", va="center", fontsize=10, fontweight="bold", color="#0b2540")
    ax.plot([x + 0.08, x + w - 0.08], [y + h - 0.42, y + h - 0.42], color=ec, lw=0.8)
    for i, f in enumerate(fields):
        ax.text(x + 0.14, y + h - 0.68 - i * 0.22, f, ha="left", va="center", fontsize=7.6, color="#20425c")


def link(p1, p2, label):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-", color="#7a9bb5", lw=1.1,
                                 connectionstyle="arc3,rad=0.0"))
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    ax.text(mx, my + 0.13, label, ha="center", fontsize=7.2, color="#5b7f99",
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9))


# 实体
ent(0.4, 5.2, 2.8, 2.9, "device 设备档案",
    ["PK station", "name / dev_type / sub_type", "subbasin / lon / lat / elev_m", "topic / registered / status",
     "instruments / install_date", "selection / comm / last_seen"])
ent(0.4, 1.3, 2.8, 2.3, "element 要素字典",
    ["PK code", "name / unit", "dev_type", "min_val / max_val"])

ent(4.3, 5.6, 2.9, 2.5, "production 生产表",
    ["PK id", "FK station, FK element", "ts / value", "quality", "UNIQUE(station,element,ts)"])
ent(4.3, 2.7, 2.9, 2.2, "raw_message 原始报文",
    ["PK id", "FK station", "seq / msg_time / qos", "payload jsonb"])
ent(4.3, 0.5, 2.9, 1.7, "reject_log 丢弃留痕",
    ["PK id", "station / topic", "payload / reason / received_at"])

ent(8.6, 5.6, 2.7, 2.5, "alarm 告警",
    ["PK id", "FK station, FK element", "ts / level / value", "message"])
ent(8.6, 3.0, 2.7, 1.9, "alarm_rule 阈值",
    ["PK id", "FK element, level", "op / threshold / enabled"])
ent(8.6, 0.7, 2.7, 1.7, "app_user 用户",
    ["PK id", "username (unique)", "password_hash / role"])

ent(11.9, 5.9, 1.8, 2.2, "辅助表", ["bridge_heartbeat 心跳", "sim_control 断网控制", "retransmit_log 补传", "measurement 历史"], fc="#f3f8ec", ec="#7fa35a")

link((3.2, 6.9), (4.3, 6.9), "1 : n")
link((3.2, 6.4), (4.3, 4.6), "1 : n")
link((3.2, 6.0), (8.6, 6.2), "1 : n")
link((3.2, 5.6), (4.3, 2.0), "1 : n")
link((3.2, 3.2), (4.3, 5.8), "1 : n")
link((3.2, 2.6), (8.6, 4.4), "1 : n")
link((9.9, 5.6), (9.9, 4.9), "1 : n")
ax.text(0.5, 0.35, "说明：device / element 为主数据，production 存拆解后的要素值，raw_message 存原始报文，"
                   "alarm 由 alarm_rule 阈值判定产生；未注册测站报文进 reject_log。",
        fontsize=8.2, color="#33556b")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_er.png"), bbox_inches="tight", facecolor="white")
print("fig_er.png saved")
