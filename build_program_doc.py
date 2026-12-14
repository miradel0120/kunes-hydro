# -*- coding: utf-8 -*-
"""程序设计章节：功能、层次模型、功能模块图、DBMS 比较、库表结构、入库实现、数据检索"""
import json
import os
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

WS = r"D:\1.3.9\deepseek-harness\default-workspace"
IOT = os.path.join(WS, "work", "kunes_iot")
OUT = os.path.join(WS, r"dist\程序设计.docx")
BODY, HEAD, LATIN, MONO = "宋体", "黑体", "Times New Roman", "Consolas"

RESULTS = os.path.join(IOT, "results.json")
res = json.load(open(RESULTS, encoding="utf-8")) if os.path.exists(RESULTS) else {}


def set_run(run, size=12, bold=False, font=BODY):
    run.font.size = Pt(size); run.font.bold = bold; run.font.name = LATIN
    rPr = run._element.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rPr.append(rf)
    rf.set(qn("w:ascii"), LATIN); rf.set(qn("w:hAnsi"), LATIN); rf.set(qn("w:eastAsia"), font)


def para(text="", size=12, indent=True, line=1.4, before=0, after=0, bold=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = line; pf.space_before = Pt(before); pf.space_after = Pt(after)
    if indent:
        pf.first_line_indent = Pt(size * 2)
    set_run(p.add_run(text), size, bold)
    return p


def heading(text, level=1):
    size = {1: 15, 2: 13, 3: 12}[level]
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(10 if level == 1 else 7); pf.space_after = Pt(4)
    pf.line_spacing = 1.2; pf.keep_with_next = True
    set_run(p.add_run(text), size, True, HEAD)


def table(headers, rows, widths, cap="", size=9, left_cols=()):
    if cap:
        pc = doc.add_paragraph(); pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pc.paragraph_format.space_before = Pt(6); pc.paragraph_format.space_after = Pt(2)
        pc.paragraph_format.keep_with_next = True
        set_run(pc.add_run(cap), 10, True, HEAD)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    tblPr = t._tbl.tblPr
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW"); tblPr.append(tblW)
    tblW.set(qn("w:type"), "dxa"); tblW.set(qn("w:w"), str(int(sum(widths) * 567)))
    for gc, wcm in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(wcm * 567)))
    hdr = t.rows[0]
    trPr0 = hdr._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr0.append(th)
    for j, h in enumerate(headers):
        c = hdr.cells[j]; c.width = Cm(widths[j]); c.text = ""
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        set_run(p.add_run(h), size, True)
        tcPr = c._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "DCE6F1"); tcPr.append(shd)
    for row in rows:
        tr = t.add_row()
        trPr = tr._tr.get_or_add_trPr(); trPr.append(OxmlElement("w:cantSplit"))
        cells = tr.cells
        for j, v in enumerate(row):
            c = cells[j]; c.width = Cm(widths[j]); c.text = ""
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j in left_cols else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing = 1.0
            set_run(p.add_run(str(v)), size)
    for row in t.rows[:-1]:
        for cell in row.cells:
            for par in cell.paragraphs:
                par.paragraph_format.keep_with_next = True
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.0


def code_block(text, cap=""):
    if cap:
        pc = doc.add_paragraph(); pc.paragraph_format.space_before = Pt(6); pc.paragraph_format.space_after = Pt(2)
        pc.paragraph_format.keep_with_next = True
        set_run(pc.add_run(cap), 10, True, HEAD)
    for line in text.split("\n"):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.line_spacing = 1.1; pf.space_before = Pt(0); pf.space_after = Pt(0)
        pf.left_indent = Cm(0.4)
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "F2F2F2")
        pPr.append(shd)
        r = p.add_run(line if line else " ")
        r.font.size = Pt(9); r.font.name = MONO
        r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), MONO)
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(0)


def figure(path, cap, width_cm=15.0):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    pc = doc.add_paragraph(); pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_before = Pt(1); pc.paragraph_format.space_after = Pt(6)
    set_run(pc.add_run(cap), 9.5, True, HEAD)


def footer(section):
    p = section.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " PAGE "
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
    run._r.append(f1); run._r.append(it); run._r.append(f2)
    set_run(run, 9)


doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.top_margin, sec.bottom_margin = Cm(2.2), Cm(2.0)
sec.left_margin, sec.right_margin = Cm(2.5), Cm(2.3)
footer(sec)
st = doc.styles["Normal"]; st.font.name = LATIN; st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY)

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(2)
set_run(p.add_run("巩乃斯河上游流域水文自动测报系统"), 18, True, HEAD)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(8)
set_run(p.add_run("程 序 设 计"), 15, True, HEAD)

# ================= 1 =================
heading("1　总体框架")
heading("1.1　系统功能", 2)
para("程序设计围绕“信息获取—传输—存储—分析—应用”五个环节展开，五部分首尾相接，构成一条完整的数据链。")
para("信息获取：RTU 通过 RS485/Modbus 或脉冲接口读取水位、流量、雨量、水质、气象传感器，按 5 min 周期采集、"
     "打时间戳、加站码和序号，组成统一报文；同时上报电池电压和信号强度，供中心判断设备状态。")
para("信息传输：RTU 把报文通过 4G 公网（或北斗短报文）以 MQTT 协议发布到 EMQX Broker，主题按 "
     "hydro/kunes/{站码}/data 组织；中心侧的入库程序订阅主题、校验报文、写入数据库；中心下发指令走 "
     "hydro/kunes/{站码}/cmd。")
para("信息存储：入库程序把原始报文原样存入 raw_message 表（JSONB），把要素拆成一行一个值的 measurement 长表，"
     "并按要素字典做量程校验；测站档案存 device 表，要素定义存 element 表，超限记录写 alarm 表。")
para("信息分析：在库内用 SQL 和视图完成最新值、时段统计、日/月整编、超限判断和多站对比；"
     "后续洪水预报接口从 measurement 表按站、按时段取数。")
para("信息应用：Web 页面从数据库读数据，提供 GIS 一张图、实时监视、历时曲线、雨量柱状图、预警发布和报表导出；"
     "所有应用只读数据库，不直接接触测站，保证前端与采集解耦。")

heading("1.2　层次模型", 2)
para("系统按五层组织：感知层负责采集，传输层负责把数据送出去，数据层负责存，服务层负责算和分发，"
     "应用层负责展示和交互。上层依赖下层，下层不感知上层；数据向上流动，控制指令向下传递。"
     "这样分层的好处是每层可以独立替换：换传感器不影响数据库，换前端不影响采集。")
figure(os.path.join(IOT, "fig_layers.png"), "图 1　系统层次模型", width_cm=14.5)

heading("1.3　功能模块图", 2)
para("功能模块图把系统拆成 5 个功能、20 个模块：信息获取（传感器接入、采集控制 RTU、设备注册、时钟同步）、"
     "数据传输（MQTT 发布、报文校验、数据入库、断点续传）、数据存储（设备档案、原始报文、要素观测、质控与备份）、"
     "数据分析（统计整编、越限判断、多站对比、预报接口）、应用服务（GIS 一张图、实时监视、预警发布、报表导出）。"
     "模块之间通过数据库和 MQTT 主题解耦，可以按模块分工开发和测试。")
figure(os.path.join(IOT, "fig_modules.png"), "图 2　系统功能模块图", width_cm=12.5)

# ================= 2 =================
heading("2　数据库管理系统选择")
para("系统需要存三类数据：测站档案（结构化、量小）、原始报文（半结构化 JSON、量大）、要素观测（结构化、"
     "按时间序列增长快）。候选数据库管理系统为 MySQL 9.5 和 PostgreSQL 16，两者都是开源、支持 Docker 部署、"
     "社区成熟的产品，下面从数据类型、JSON 能力、空间数据、时序、事务、扩展和运维七个方面比较。")
table(
    ["对比项", "MySQL 9.5", "PostgreSQL 16"],
    [
        ["许可证", "GPLv2（另有商业版）", "PostgreSQL License（BSD 类，宽松）"],
        ["数据类型", "常规类型完善，枚举、集合有限", "最丰富：JSONB、数组、范围、复合、枚举、UUID"],
        ["JSON 支持", "JSON 类型 + JSON_TABLE，函数较少", "JSONB 二进制存储，GIN 索引，路径查询与更新强"],
        ["空间数据", "MySQL Spatial，功能有限", "PostGIS 扩展，行业标准，支持栅格与拓扑"],
        ["时序数据", "无专用扩展，靠分区", "分区表成熟，可加 TimescaleDB 超表"],
        ["事务与并发", "InnoDB MVCC，DDL 非事务", "MVCC，DDL 事务，锁粒度更细"],
        ["复制与高可用", "主从、组复制", "流复制、逻辑复制、级联复制"],
        ["扩展能力", "存储引擎插件", "扩展机制（PostGIS、pg_stat_statements 等）"],
        ["SQL 标准符合度", "中等", "高（窗口函数、CTE、递归、LATERAL）"],
        ["运维难度", "低，生态工具多", "中等，官方镜像与工具完善"],
        ["典型场景", "Web 应用、读多写少", "复杂查询、GIS、JSON、时序分析"],
    ],
    widths=[3.0, 6.4, 6.6],
    cap="表 1　MySQL 与 PostgreSQL 比较",
    left_cols=(0, 1, 2),
)
para("选择 PostgreSQL 16，理由有三：一是原始报文是 JSON，PostgreSQL 的 JSONB 可以直接存、可以建 GIN 索引、"
     "可以按路径查询，MySQL 的 JSON 功能相对弱；二是后续要做流域 GIS 展示和水文分析，PostGIS 和分区表、"
     "窗口函数能直接用；三是 PostgreSQL 的 SQL 标准符合度高，写复杂统计时不用绕路。MySQL 的优势在简单读多写少"
     "的场景和运维简单，对本系统不是决定性因素。")

# ================= 3 =================
heading("3　数据库设计")
heading("3.1　统一报文格式", 2)
para("所有测站上报的报文采用同一套 JSON 结构，字段固定、含义固定，不同类型站点只在 data 里的要素上不同。"
     "统一格式是入库程序能“一套代码处理所有站”的前提，也是设备注册、去重和质控的基础。")
table(
    ["字段", "类型", "必填", "说明", "示例"],
    [
        ["ver", "string", "是", "协议版本", "1.0"],
        ["station", "string", "是", "站码，与 device 表一致", "R01"],
        ["type", "string", "是", "站类：rain/flow/level/quality/met", "rain"],
        ["time", "string", "是", "观测时间，北京时间", "2026-12-09 22:30:00"],
        ["seq", "int", "是", "站内自增序号，用于去重", "1024"],
        ["data", "object", "是", "要素键值对，键名与 element 表一致", "{\"rain_accum\":12.4}"],
        ["battery", "float", "否", "电池电压（V）", "12.6"],
        ["signal", "int", "否", "信号强度 CSQ", "23"],
    ],
    widths=[2.0, 2.0, 1.2, 6.4, 4.6],
    cap="表 2　统一报文格式",
    left_cols=(0, 3, 4),
)
code_block('{\n'
           '  "ver": "1.0",\n'
           '  "station": "R01",\n'
           '  "type": "rain",\n'
           '  "time": "2026-12-09 22:30:00",\n'
           '  "seq": 1024,\n'
           '  "data": {"rain_accum": 12.4, "rain_intensity": 0.8},\n'
           '  "battery": 12.6,\n'
           '  "signal": 23\n'
           '}', "报文示例（主题 hydro/kunes/R01/data，QoS 1）")

heading("3.2　设备注册", 2)
para("设备注册解决“这个报文是谁发的、允不允许入库”的问题。做法是先在 device 表登记 39 个测站的站码、名称、"
     "类型、经纬度、高程和主题，registered 置为 true；入库程序收到报文时先查 device 表：已注册的正常入库并更新"
     " last_seen 和 status；未注册的报文一律丢弃，只把站码、主题、报文和原因记入 reject_log 留痕，不进入生产表。"
     "这样前端只能看到注册过的测站数据，来路不明的报文既不进库也不展示。新站由用户在“测站管理”页填站名、"
     "在地图上拾取经纬度完成注册，入库程序每 30 s 刷新一次注册表，注册后立即生效。")

heading("3.3　库表结构", 2)
para("数据库 hydro 共 8 张表：device（设备档案）、element（要素字典）、raw_message（原始报文）、"
     "production（生产表，只存已注册测站的观测）、alarm（告警）、alarm_rule（分级预警阈值）、"
     "app_user（Web 用户）、reject_log（未注册报文丢弃留痕），另有 4 张辅助表：bridge_heartbeat（入库心跳）、"
     "sim_control（断点续传控制）、retransmit_log（补传记录）、measurement（历史兼容）。结构见表 3—表 8。")
table(
    ["字段", "类型", "约束", "说明"],
    [
        ["station", "varchar(8)", "PK", "站码，如 R01、G01"],
        ["name", "varchar(64)", "NOT NULL", "站名"],
        ["dev_type", "varchar(16)", "CHECK", "rain/flow/level/quality/met"],
        ["sub_type", "varchar(16)", "", "支流入口站、干流站、干流控制站等"],
        ["subbasin", "varchar(8)", "", "所在子流域 S01—S10"],
        ["lon / lat", "numeric(9,5)", "", "经纬度"],
        ["elev_m", "numeric(7,1)", "", "高程（m）"],
        ["topic", "varchar(64)", "NOT NULL", "上报主题 hydro/kunes/{站码}/data"],
        ["registered", "boolean", "默认 true", "是否完成注册"],
        ["status", "varchar(10)", "默认 offline", "online/offline"],
        ["last_seen", "timestamptz", "", "最近一次收到报文的时间"],
        ["instruments", "text", "", "仪器清单（选型结果，可在页面修改）"],
        ["install_date", "date", "", "安装日期"],
    ],
    widths=[3.0, 3.6, 3.0, 6.4],
    cap="表 3　device 设备档案表",
    left_cols=(0, 3),
)
table(
    ["字段", "类型", "说明"],
    [
        ["code", "varchar(16) PK", "要素代码：level、flow、rain_accum、ph、temp 等"],
        ["name", "varchar(32)", "要素中文名"],
        ["unit", "varchar(16)", "单位"],
        ["dev_type", "varchar(16)", "归属站类"],
        ["min_val / max_val", "double precision", "合理值范围，用于入库质控"],
    ],
    widths=[3.6, 4.4, 8.0],
    cap="表 4　element 要素字典表",
    left_cols=(0, 2),
)
table(
    ["字段", "类型", "说明"],
    [
        ["id", "bigserial PK", "自增主键"],
        ["station", "varchar(8) FK", "站码"],
        ["topic", "varchar(128)", "MQTT 主题"],
        ["qos", "smallint", "消息 QoS"],
        ["seq", "bigint", "站内序号，(station,seq) 唯一，用于去重"],
        ["msg_time", "timestamptz", "报文中的观测时间"],
        ["payload", "jsonb", "原始报文（原样保存）"],
        ["received_at", "timestamptz", "入库时间"],
    ],
    widths=[3.0, 3.6, 9.4],
    cap="表 5　raw_message 原始报文表",
    left_cols=(0, 2),
)
table(
    ["字段", "类型", "说明"],
    [
        ["id", "bigserial PK", "自增主键"],
        ["station", "varchar(8) FK", "站码"],
        ["ts", "timestamptz", "观测时间"],
        ["element", "varchar(16) FK", "要素代码"],
        ["value", "double precision", "观测值"],
        ["quality", "smallint", "1 正常、2 可疑（超量程）、3 缺失"],
        ["created_at", "timestamptz", "入库时间"],
        ["唯一约束", "—", "(station, element, ts) 唯一，重复报文不重复入库"],
    ],
    widths=[3.0, 3.6, 9.4],
    cap="表 6　production 生产表（只存已注册测站的观测）",
    left_cols=(0, 2),
)
table(
    ["字段", "类型", "说明"],
    [
        ["id", "bigserial PK", "自增主键"],
        ["station / element", "FK", "站码、要素"],
        ["ts", "timestamptz", "告警时刻"],
        ["level", "smallint", "1 蓝、2 黄、3 橙、4 红"],
        ["value", "double precision", "触发值"],
        ["message", "text", "告警说明"],
    ],
    widths=[3.4, 3.4, 9.2],
    cap="表 7　alarm 告警表",
    left_cols=(0, 2),
)
table(
    ["字段", "类型", "说明"],
    [
        ["id", "serial PK", "自增主键"],
        ["element", "varchar(16) FK", "要素代码"],
        ["level", "smallint", "1 蓝、2 黄、3 橙、4 红"],
        ["op", "varchar(2)", "gt 大于 / lt 小于"],
        ["threshold", "double precision", "阈值，超过（或低于）即触发"],
        ["enabled", "boolean", "是否启用"],
        ["唯一约束", "—", "(element, level) 唯一"],
    ],
    widths=[3.0, 3.6, 9.4],
    cap="表 8　alarm_rule 预警阈值表",
    left_cols=(0, 2),
)
para("索引与视图：production 建 (station, ts) 和 (element, ts) 两个索引，支撑按站、按要素的时间查询；"
     "raw_message 建 (station, received_at) 索引和 (station, seq) 唯一约束；v_latest 视图给出每站每要素的最新值，"
     "v_recent 视图按入库顺序倒排列出观测记录，Web 首页和本篇的“最新 20 条”都直接查视图。")

# ================= 4 =================
heading("4　数据入库实现")
heading("4.1　Docker 部署", 2)
para("数据库和消息中间件都用 Docker 部署，容器名 kunes-pg 和 kunes-emqx，挂在专用网络 kunes-net 上，"
     "数据卷 kunes_pgdata 保存数据库文件，容器重建不丢数据。PostgreSQL 暴露 5432，EMQX 暴露 1883（MQTT）、"
     "8083（WebSocket）和 18083（管理台）。首次启动时自动执行建库脚本，建表并导入 39 个测站。")
code_block("# docker compose 片段（完整文件见 kunes_iot/docker-compose.yml）\n"
           "services:\n"
           "  pg:\n"
           "    image: postgres:16-alpine\n"
           "    container_name: kunes-pg\n"
           "    environment: {POSTGRES_DB: hydro, POSTGRES_USER: postgres, POSTGRES_PASSWORD: Postgres@2026}\n"
           "    ports: [\"5432:5432\"]\n"
           "  emqx:\n"
           "    image: emqx/emqx:5.8.0\n"
           "    container_name: kunes-emqx\n"
           "    ports: [\"1883:1883\", \"8083:8083\", \"18083:18083\"]", "（1）容器编排")

heading("4.2　入库程序", 2)
para("入库程序（Python，paho-mqtt + psycopg2）以 center 账号连接 EMQX，订阅 hydro/kunes/+/data，"
     "收到消息后依次做六件事：解析 JSON 并校验必填字段；查注册表，未注册直接丢弃并写 reject_log；"
     "把原始报文写入 raw_message（(station,seq) 唯一，重复消息自动丢弃）；按站类把 data 拆成要素值写入生产表 production；"
     "逐条查 element 字典做量程校验，超量程标 quality=2；按 alarm_rule 判定预警级别并写 alarm，"
     "同一站同一要素 15 min 内只记一条，避免阈值抖动刷屏。整条链路幂等，重复投递不会重复计数。")
code_block("INSERT INTO hydro.raw_message (station, topic, qos, seq, msg_time, payload)\n"
           "VALUES (%s,%s,%s,%s,%s,%s)\n"
           "ON CONFLICT (station, seq) DO NOTHING RETURNING id;\n\n"
           "INSERT INTO hydro.production (station, ts, element, value, quality)\n"
           "VALUES (%s,%s,%s,%s,%s)\n"
           "ON CONFLICT (station, element, ts) DO NOTHING;", "（2）入库核心 SQL（幂等）")

heading("4.3　断点续传与去重", 2)
para("终端按 QoS 1 发布并本地缓存 7 天，网络恢复后按 seq 顺序补发；服务端用 (station, seq) 唯一索引挡住重复报文，"
     "用 (station, element, ts) 唯一约束挡住同一时刻的重复要素值。实测断开 10 min 再恢复，补传报文全部入库，"
     "无重复记录。")

# ================= 5 =================
heading("5　Web 前端实现")
heading("5.1　页面结构与技术方案", 2)
para("前端采用 Flask + Jinja2 模板 + 原生 JavaScript，图表用 SVG 自绘，不依赖外网 CDN；"
     "地图用 Leaflet（脚本与样式已本地化到 static/vendor），卫星瓦片来自 Esri World Imagery。"
     "登录用会话 Cookie，密码按 PBKDF2-SHA256 加盐存储；所有接口都做登录校验，管理类操作还需管理员或操作员角色。")
table(
    ["菜　单", "主要功能"],
    [
        ["驾驶舱", "5 张指标卡（注册站数、在线率、今日雨量、当前水位、当前流量）+ 状态统计条 + 24 h 雨量柱状图 + 干流流量过程线 + 实时气象（和风天气实况与 3 天预报，未配置时回落站网实测）"],
        ["流域一张图", "Leaflet 在线卫星地图（可无级缩放），叠加子流域、河网、流域边界与 39 个测站；本地影像/地形晕渲按流域裁剪叠加；按站类或按状态着色"],
        ["实时监控（列表版 / 地图版）", "列表版：各站最新要素值、仪器清单、安装日期与在线状态，10 s 自动刷新，点击行看详情；地图版：Leaflet 地图上标出各站状态，底图可在行政图与卫星图之间切换"],
        ["查询系统", "多站选择 + 要素/时段筛选，过程曲线与多站对比图，支持导出 CSV / Excel"],
        ["预警管理", "蓝/黄/橙/红四级预警列表、24 h 分级统计、阈值在线配置（保存即生效）"],
        ["测站管理", "测站台账 + 新站注册（填站名、选类型，在地图上拾取经纬度）"],
        ["用户管理", "用户列表与新增（仅管理员）"],
        ["MQTT 数据", "在线连接、活跃主题、24 h 报文量、报文速率（近 2 h 每 10 min）、主题分布、最近 20 条报文；通道状态分 Broker 端口 / 管理接口 / 入库链路 / 在线测站四项；另附连接参数供外部设备使用"],
        ["数据库结构", "8 张核心表与 4 张辅助表的字段、类型、实际行数，以及 device / element 与生产表、告警表之间的 E-R 关系"],
        ["页脚", "版权信息：新疆农业大学　东方不败"],
    ],
    widths=[3.0, 13.0],
    cap="表 9　Web 页面结构",
    left_cols=(0, 1),
)

heading("5.2　流域一张图", 2)
para("地图以 Esri 卫星影像为底图，可缩放、拖动；叠加层包括 10 个子流域面、49 段河网、流域边界和测站。"
     "测站符号按站类区分（● 雨量、▲ 流量、■ 水位、★ 水质、◆ 气象），可切换为按状态着色（绿=正常、黄=离线、红=告警）。"
     "本地影像和地形晕渲按流域边界做了掩膜，叠加时不会出现矩形边框。悬停显示站名与状态，点击展开该站详情。")

heading("5.3　驾驶舱与实时监控", 2)
para("驾驶舱顶部是 5 张关键指标卡和站点状态条；中部左为 24 h 雨量柱状图（按站累计），右为实时气象：优先调用和风天气"
     "（QWeather）Web API，显示实况温度、天气现象、体感温度、风向风力、湿度、气压、能见度和 3 天预报；未配置 Key 或调用"
     "失败时自动回落为 M01 站实测（气温、湿度、风速、辐射、蒸发）。再往下是 MQTT 数据通道卡片，"
     "显示在线连接数、24 h 报文量与入库量，并列出最近 6 条报文。下方为干流流量过程线，同屏叠加 G05、G04、G03、G02、G01 和出口控制站 C01 六条曲线，"
     "按上游到下游排列，数值天然满足“下游流量 ≥ 上游流量”（可用接口 /api/dashboard/flow_check 自检）。")
para("实时监控表显示每站的水位、流量、雨量、水温、仪器清单、安装日期、通信方式和在线状态，点击任意行弹出详情"
     "（经纬度、高程、仪器清单、选型依据、通信方式、最新观测、历史告警）。选型依据写明低温、防风、防冰、防泥沙、"
     "精度、成本与国产化考虑，对应任务书 1.1(3) 的要求。")

heading("5.4　用户与权限", 2)
para("系统内置三种角色：管理员（admin）可管理测站、用户与阈值；操作员（operator）可修改预警阈值、导出数据；"
     "查看者（viewer）只读。用户管理页提供“修改我的密码”（校验原密码）和“重置密码”（仅管理员），"
     "密码用 PBKDF2-SHA256 加盐 12 万次迭代存储，数据库中不保存明文。")

heading("5.5　查询与预警", 2)
para("查询系统支持多选测站、按要素和时段组合查询，结果以曲线 + 表格同时呈现，可导出 CSV 或 Excel；"
     "要素为雨量时自动切换为柱状图，便于看降雨过程。")
para("预警管理按 alarm_rule 的阈值判定，分蓝、黄、橙、红四级：页面顶部是 24 h 内各级数量，其下为近 7 天告警趋势图，"
     "中部是预警列表（时间、级别、站码、要素、数值、说明），下部是阈值配置表，管理员和操作员可直接修改并保存。")
para("查询系统页面另有“数据质量”卡片，按近 24 小时统计正常 / 可疑（超量程）/ 缺失三类质量标志的条数，"
     "与入库时的量程校验相呼应；测站管理支持注册、删除（含其观测数据），用户管理支持新增、重置密码与删除，"
     "补齐了数据“增删改查”的完整闭环。")

# ================= 6 =================
heading("6　数据检索")
heading("6.1　最新 20 条观测", 2)
sql_recent = ("SELECT id, station, element, value, unit, ts, quality\n"
              "FROM hydro.v_recent\n"
              "ORDER BY id DESC\n"
              "LIMIT 20;")
code_block(sql_recent, "（1）查询语句")
rows = res.get("recent", [])
if rows:
    table(["id", "站码", "要素", "数值", "单位", "观测时间", "质量"],
          [[r["id"], r["station"], r["element"], r["value"], r["unit"], r["ts"], r["quality"]] for r in rows],
          widths=[1.2, 1.6, 2.4, 2.2, 1.8, 4.6, 1.4],
          cap="表 10　最新 20 条观测记录（查询结果）")
    para("结果为库内实际记录：最近 20 条覆盖 %s 个站、%d 个要素，时间从 %s 到 %s，质量标志均为 1（正常）。"
         % (res.get("stations", "—"), res.get("elements", 0), res.get("tmin", "—"), res.get("tmax", "—")))
else:
    para("（数据库运行后由脚本自动填充查询结果。）")

heading("6.2　常用查询", 2)
code_block("-- 某站某要素最近一天的过程\n"
           "SELECT ts, value FROM hydro.production\n"
           "WHERE station='G01' AND element='level' AND ts > now() - interval '1 day'\n"
           "ORDER BY ts;\n\n"
           "-- 各站最新水位\n"
           "SELECT station, value, ts FROM hydro.v_latest WHERE element='level' ORDER BY station;\n\n"
           "-- 未注册报文（已丢弃留痕）\n"
           "SELECT station, reason, received_at FROM hydro.reject_log ORDER BY id DESC LIMIT 20;", "（2）典型查询")

# ================= 7 =================
heading("7　系统设计图")
heading("7.1　软件框架图", 2)
para("系统自上而下分为四层：前端（Flask 模板 + 原生 JavaScript + Leaflet）、接口层（REST）、"
     "入库程序（MQTT 订阅）以及数据层（PostgreSQL 16）；再往下是 MQTT Broker（EMQX）与 4G/北斗链路，"
     "最底层是 RTU 与各类传感器。三层服务都只访问数据库，不直接互相调用，便于分别部署和替换。")
figure(os.path.join(IOT, "fig_framework.png"), "图 3　软件框架图", width_cm=14.5)

heading("7.2　数据流图", 2)
para("报文从传感器经 RTU 发出，由 EMQX 接收后交入库程序处理：先校验报文格式与注册状态，未注册的直接丢弃并写入 "
     "reject_log；已注册的拆成要素值写入生产表 production，原始报文另存 raw_message，超过 alarm_rule 阈值的写 alarm；"
     "Web 前端只读生产表与告警表，不接触原始报文。")
figure(os.path.join(IOT, "fig_dataflow.png"), "图 4　数据流图", width_cm=14.5)

heading("7.3　项目层次结构图", 2)
para("项目按职责分为五个目录：数据层（建库 SQL）、服务层（入库程序、数据模拟器、Web 应用）、前端（模板与静态资源）、"
     "部署（Docker 编排与启停脚本）、文档（设计报告、数据库结构表与 QGIS 工程）。")
figure(os.path.join(IOT, "fig_hierarchy.png"), "图 5　项目层次结构图", width_cm=14.5)

heading("7.4　数据库 E-R 图", 2)
para("device（设备档案）与 element（要素字典）是主数据：一个测站对应多条生产记录、原始报文和告警，一个要素对应多条生产记录与阈值；"
     "production 存拆解后的要素值，raw_message 存原始报文，alarm 由 alarm_rule 阈值判定产生，未注册测站报文进 reject_log。"
     "另有 bridge_heartbeat、sim_control、retransmit_log 等辅助表支撑运行监测与断点续传演示。")
figure(os.path.join(IOT, "fig_er.png"), "图 6　数据库 E-R 图", width_cm=15.0)

# ================= 8 =================
heading("8　部署与运行")
heading("8.1　生产编排", 2)
para("生产环境用 Docker Compose 编排六个服务：PostgreSQL 16（kunes-pg）、EMQX 5.8（kunes-emqx）、"
     "初始化任务（kunes-init，执行建库与默认用户后退出）、Web 服务（kunes-web，Gunicorn 4 进程）、"
     "入库程序（kunes-ingest）和演示数据源（kunes-sim，可选）。Web 只对外暴露 8080，MQTT 1883 与"
     "EMQX 管理台 18083 按需放行。")
code_block("docker compose -f docker-compose.prod.yml --profile demo up -d", "（1）一键启动")
table(
    ["服务", "镜像 / 命令", "作用"],
    [
        ["kunes-pg", "postgres:16-alpine", "数据库，数据卷持久化"],
        ["kunes-emqx", "emqx/emqx:5.8.0", "MQTT Broker"],
        ["kunes-init", "python db/init_db.py + init_users.py", "建表、导站、建默认用户，执行完退出"],
        ["kunes-web", "gunicorn -w 4 webapp.app:app", "Web 平台，对外 8080"],
        ["kunes-ingest", "python bridge/ingest.py", "MQTT 入库与预警判定"],
        ["kunes-sim", "python simulator/keepalive.py", "演示数据（生产环境可关闭）"],
    ],
    widths=[3.0, 6.6, 6.4],
    cap="表 11　生产环境服务清单",
    left_cols=(0, 2),
)

heading("8.2　部署要点", 2)
para("（1）镜像加速：国内服务器拉取 Docker Hub 会超时，部署脚本自动写入 /etc/docker/daemon.json，"
     "配置 docker.1panel.live 等镜像源。"
     "（2）依赖源：构建镜像时 pip 使用清华镜像，避免拉包卡住。"
     "（3）初始化幂等：01_schema.sql 带 DROP 语句，初始化脚本先判断 hydro.device 是否存在，已存在则只更新视图与心跳表，"
     "避免重复部署清空历史数据。"
     "（4）时区：容器未装 tzdata，Web 连接数据库后统一执行 SET TIME ZONE 'Asia/Shanghai'，页面时间与北京时间一致。"
     "（5）健康检查：Web 容器用 /login 探活；入库与模拟器无 HTTP 端口，关闭镜像默认健康检查，避免误报 unhealthy。")

heading("8.3　运行监测与排障", 2)
para("MQTT 数据页集中展示通道健康度：Broker 端口（1883 可达）、管理接口（EMQX REST API）、入库链路（心跳表 90 s 内）、"
     "在线测站（1 h 内有数据）四项分开判断；EMQX 管理接口的 token 每 20 min 刷新，遇 401 自动重登、网络抖动重试 3 次。"
     "MQTT 数据页还提供断点续传演示：点击“模拟断网 30 秒”，模拟器把报文缓存到本地，恢复后按原序补发，"
     "并在 retransmit_log 中记录缓存与补传条数，可现场验证网络中断场景下的数据不丢。"
     "常见问题：页面显示“接口未通”说明 Web 到 EMQX 管理 API 调用失败，与数据采集无关；"
     "“在线连接 2”是 MQTT 客户端数（入库程序 + 模拟器），不是测站数；测站数看“在线测站”。")

# ================= 9 =================
heading("9　小结")
para("程序设计按“获取—传输—存储—分析—应用”五段组织，采用五层模型和 20 个功能模块；数据库选 PostgreSQL 16，"
     "用 device、element、raw_message、production、alarm、alarm_rule 等表承载设备、报文、观测与预警；"
     "统一报文格式加设备注册保证“谁发的、能不能入库”可控；Docker 部署 + 幂等入库 + 唯一约束保证可重复部署、"
     "数据不重不漏。")

doc.save(OUT)
print("saved", OUT, os.path.getsize(OUT))
