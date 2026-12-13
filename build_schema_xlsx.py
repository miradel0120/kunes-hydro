# -*- coding: utf-8 -*-
"""导出数据库结构表（Excel）"""
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUT = r"D:\1.3.9\deepseek-harness\default-workspace\dist\数据库结构表.xlsx"
HEAD_FILL = PatternFill("solid", fgColor="DCE6F1")
TITLE_FONT = Font(name="微软雅黑", size=12, bold=True)
HEAD_FONT = Font(name="微软雅黑", size=10, bold=True)
BODY_FONT = Font(name="微软雅黑", size=10)
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

wb = Workbook()

# ---------- 说明 ----------
ws = wb.active
ws.title = "说明"
rows = [
    ("数据库结构表", ""),
    ("系统", "巩乃斯河上游流域水文自动测报系统"),
    ("数据库管理系统", "PostgreSQL 16（Docker 容器 kunes-pg）"),
    ("数据库名", "hydro"),
    ("模式", "hydro"),
    ("字符编码", "UTF8"),
    ("时区", "Asia/Shanghai"),
    ("表清单", "device 设备档案、element 要素字典、raw_message 原始报文、production 生产表、alarm 告警、alarm_rule 预警阈值、app_user Web 用户、reject_log 丢弃留痕（共 8 张）"),
    ("视图", "v_latest 每站每要素最新值、v_recent 按入库顺序的观测记录"),
    ("访问参数", "host=127.0.0.1 port=5432 dbname=hydro user=hydro_app password=Hydro@2026"),
    ("管理账号", "user=postgres password=Postgres@2026"),
    ("MQTT 主题", "hydro/kunes/{站码}/data（上行），hydro/kunes/{站码}/cmd（下行）"),
    ("说明", "production 为生产表（只存已注册测站数据），一行一个要素值；(station, element, ts) 唯一，重复报文不重复入库"),
]
ws.column_dimensions["A"].width = 18
ws.column_dimensions["B"].width = 95
for i, (a, b) in enumerate(rows, 1):
    ws.cell(i, 1, a).font = TITLE_FONT if i == 1 else HEAD_FONT
    c = ws.cell(i, 2, b)
    c.font = TITLE_FONT if i == 1 else BODY_FONT
    c.alignment = Alignment(wrap_text=True, vertical="center")

# ---------- 表结构 ----------
TABLES = {
    "device": [
        ("station", "varchar(8)", "PK", "站码，如 R01、G01、C01"),
        ("name", "varchar(64)", "NOT NULL", "站名"),
        ("dev_type", "varchar(16)", "CHECK", "rain/flow/level/quality/met"),
        ("sub_type", "varchar(32)", "", "支流入口站、干流站、干流控制站等"),
        ("subbasin", "varchar(8)", "", "所在子流域 S01—S10"),
        ("lon", "numeric(9,5)", "", "经度"),
        ("lat", "numeric(9,5)", "", "纬度"),
        ("elev_m", "numeric(7,1)", "", "高程（m）"),
        ("topic", "varchar(64)", "NOT NULL", "上报主题 hydro/kunes/{站码}/data"),
        ("registered", "boolean", "默认 true", "是否完成注册"),
        ("status", "varchar(10)", "默认 offline", "online/offline"),
        ("last_seen", "timestamptz", "", "最近一次收到报文时间"),
        ("instruments", "text", "", "仪器清单（选型结果，可在页面修改）"),
        ("install_date", "date", "", "安装日期"),
        ("created_by", "varchar(32)", "", "注册人"),
        ("registered_at", "timestamptz", "", "注册时间"),
        ("created_at", "timestamptz", "默认 now()", "建档时间"),
    ],
    "element": [
        ("code", "varchar(16)", "PK", "要素代码：level、flow、rain_accum、ph、temp 等"),
        ("name", "varchar(32)", "NOT NULL", "要素中文名"),
        ("unit", "varchar(16)", "", "单位"),
        ("dev_type", "varchar(16)", "", "归属站类"),
        ("min_val", "double precision", "", "合理值下限（质控）"),
        ("max_val", "double precision", "", "合理值上限（质控）"),
    ],
    "raw_message": [
        ("id", "bigserial", "PK", "自增主键"),
        ("station", "varchar(8)", "FK→device", "站码"),
        ("topic", "varchar(128)", "NOT NULL", "MQTT 主题"),
        ("qos", "smallint", "", "消息 QoS"),
        ("seq", "bigint", "UNIQUE(station,seq)", "站内序号，用于去重"),
        ("msg_time", "timestamptz", "", "报文中的观测时间"),
        ("payload", "jsonb", "NOT NULL", "原始报文（原样保存）"),
        ("received_at", "timestamptz", "默认 now()", "入库时间"),
    ],
    "production": [
        ("id", "bigserial", "PK", "自增主键"),
        ("station", "varchar(8)", "FK→device", "站码"),
        ("ts", "timestamptz", "NOT NULL", "观测时间"),
        ("element", "varchar(16)", "FK→element", "要素代码"),
        ("value", "double precision", "", "观测值"),
        ("quality", "smallint", "默认 1", "1 正常、2 可疑、3 缺失"),
        ("created_at", "timestamptz", "默认 now()", "入库时间"),
        ("—", "—", "UNIQUE(station,element,ts)", "重复报文不重复入库"),
    ],
    "alarm_rule": [
        ("id", "serial", "PK", "自增主键"),
        ("element", "varchar(16)", "FK→element, UNIQUE(element,level)", "要素代码"),
        ("level", "smallint", "CHECK 1..4", "1 蓝、2 黄、3 橙、4 红"),
        ("op", "varchar(2)", "默认 gt", "gt 大于 / lt 小于"),
        ("threshold", "double precision", "NOT NULL", "阈值"),
        ("enabled", "boolean", "默认 true", "是否启用"),
    ],
    "app_user": [
        ("id", "serial", "PK", "自增主键"),
        ("username", "varchar(32)", "UNIQUE, NOT NULL", "登录名"),
        ("display_name", "varchar(64)", "", "显示名"),
        ("password_hash", "text", "NOT NULL", "PBKDF2-SHA256 加盐哈希"),
        ("role", "varchar(16)", "默认 viewer", "admin / operator / viewer"),
        ("created_at", "timestamptz", "默认 now()", "创建时间"),
        ("last_login", "timestamptz", "", "最近登录"),
    ],
    "reject_log": [
        ("id", "bigserial", "PK", "自增主键"),
        ("station", "varchar(32)", "", "报文中声明的站码"),
        ("topic", "varchar(128)", "", "MQTT 主题"),
        ("payload", "jsonb", "", "原始报文"),
        ("reason", "varchar(64)", "", "丢弃原因（未注册测站）"),
        ("received_at", "timestamptz", "默认 now()", "收到时间"),
    ],
    "alarm": [
        ("id", "bigserial", "PK", "自增主键"),
        ("station", "varchar(8)", "FK→device", "站码"),
        ("element", "varchar(16)", "FK→element", "要素代码"),
        ("ts", "timestamptz", "NOT NULL", "告警时刻"),
        ("level", "smallint", "NOT NULL", "1 蓝、2 黄、3 橙、4 红"),
        ("value", "double precision", "", "触发值"),
        ("message", "text", "", "告警说明"),
        ("created_at", "timestamptz", "默认 now()", "生成时间"),
    ],
}
for tname, cols in TABLES.items():
    ws = wb.create_sheet(tname)
    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 26
    ws.column_dimensions["D"].width = 60
    heads = ["字段", "类型", "约束", "说明"]
    for j, h in enumerate(heads, 1):
        c = ws.cell(1, j, h)
        c.font = HEAD_FONT; c.fill = HEAD_FILL; c.border = BORDER
        c.alignment = Alignment(horizontal="center", vertical="center")
    for i, row in enumerate(cols, 2):
        for j, v in enumerate(row, 1):
            c = ws.cell(i, j, v)
            c.font = BODY_FONT; c.border = BORDER
            c.alignment = Alignment(vertical="center", wrap_text=(j == 4))
    ws.freeze_panes = "A2"

# ---------- 报文格式 ----------
ws = wb.create_sheet("报文格式")
ws.column_dimensions["A"].width = 12
ws.column_dimensions["B"].width = 10
ws.column_dimensions["C"].width = 8
ws.column_dimensions["D"].width = 46
ws.column_dimensions["E"].width = 26
for j, h in enumerate(["字段", "类型", "必填", "说明", "示例"], 1):
    c = ws.cell(1, j, h); c.font = HEAD_FONT; c.fill = HEAD_FILL; c.border = BORDER
    c.alignment = Alignment(horizontal="center")
data = [
    ("ver", "string", "是", "协议版本", "1.0"),
    ("station", "string", "是", "站码，与 device 表一致", "R01"),
    ("type", "string", "是", "站类：rain/flow/level/quality/met", "rain"),
    ("time", "string", "是", "观测时间（北京时间）", "2026-12-09 22:30:00"),
    ("seq", "int", "是", "站内自增序号，用于去重", "1024"),
    ("data", "object", "是", "要素键值对，键名与 element 表一致", "{\"rain_accum\":12.4}"),
    ("battery", "float", "否", "电池电压（V）", "12.6"),
    ("signal", "int", "否", "信号强度 CSQ", "23"),
]
for i, row in enumerate(data, 2):
    for j, v in enumerate(row, 1):
        c = ws.cell(i, j, v); c.font = BODY_FONT; c.border = BORDER
        c.alignment = Alignment(vertical="center", wrap_text=(j >= 4))

wb.save(OUT)
print("saved", OUT, os.path.getsize(OUT))
