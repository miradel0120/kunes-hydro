# -*- coding: utf-8 -*-
"""通讯系统章节：总体构成、通信方式、中心站网络、供电防护、可靠性"""
import os
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

WS = r"D:\1.3.9\deepseek-harness\default-workspace"
IOT = os.path.join(WS, "work", "kunes_iot")
OUT = os.path.join(WS, r"dist\通讯系统.docx")
BODY, HEAD, LATIN, MONO = "宋体", "黑体", "Times New Roman", "Consolas"

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.top_margin, sec.bottom_margin = Cm(2.4), Cm(2.2)
sec.left_margin, sec.right_margin = Cm(2.6), Cm(2.4)
st = doc.styles["Normal"]
st.font.name = LATIN
st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY)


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
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.text = ""
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_run(p.add_run(h), size, True, HEAD)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            c = cells[i]; c.text = ""
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i in left_cols else WD_ALIGN_PARAGRAPH.CENTER
            set_run(p.add_run(str(v)), size)
    doc.add_paragraph()


def figure(path, cap, width_cm=14.5):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(path, width=Cm(width_cm))
    pc = doc.add_paragraph(); pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run(pc.add_run(cap), 10, True, HEAD)


# ================= 1 =================
heading("1　通信系统总体构成")
para("水文自动测报系统的通信部分负责把 39 个遥测站的观测数据可靠地送到中心站，再把中心的控制指令发回测站。"
     "系统由遥测站、通信信道和中心站三部分组成，形成“采集—传输—接收—入库—应用”的完整链路。")
heading("1.1　系统组成", 2)
para("遥测站：每站一台遥测终端（RTU），连接水位、流量、雨量、水质或气象传感器，按 5 min（气象 10 min、水质每月）"
     "的周期采集并打包；RTU 带本地存储，可在通信中断时缓存数据。")
para("通信信道：以 4G 公网为主通道，北斗短报文为备用通道。全部 39 个站配置 4G 模块；公网覆盖较差的 10 个站"
     "（C01、R01—R05、F01、F02、F05、M02）加装北斗短报文终端，公网中断时自动切换。")
para("中心站：包括 MQTT Broker（EMQX 5.8）、入库程序、PostgreSQL 数据库和 Web 平台，"
     "全部以 Docker 容器部署在中心服务器上；对外提供 8080 端口供浏览器访问。")
heading("1.2　通信网络拓扑", 2)
para("遥测站数据经 4G 基站或北斗卫星进入中心站：4G 通道走公网 MQTT（1883），北斗通道由中心指挥机接收后转 MQTT 接入；"
     "入库程序订阅后写入生产表，Web 平台读库展示。拓扑见图 1。")
figure(os.path.join(IOT, "fig_comm.png"), "图 1　通信系统拓扑图", width_cm=15.0)

# ================= 2 =================
heading("2　通信方式设计")
heading("2.1　4G 公网（主通道）", 2)
para("沿 G218 国道及河谷居民点有稳定的 4G 信号，河谷开阔段信号较好；支沟上游、深峡谷和高山区存在盲区，约占流域面积三成。"
     "4G 模块采用工业级全网通，上行速率足够（每站每 5 min 约 1.2 KB，峰值 0.2 KB/s），时延通常在 100 ms 以内，"
     "覆盖范围广、建设成本低，适合作为主用通道。")
heading("2.2　北斗短报文（备用通道）", 2)
para("北斗 RDSS 不受地面网络覆盖限制，适合高山峡谷和公网中断场景；单条报文 40～100 字节，费用按条计。"
     "系统在每个需要兜底的站配置北斗终端，与 4G 模块双通道共存，RTU 按“4G 优先、北斗兜底”策略选路；"
     "北斗报文采用紧凑的逗号分隔格式，只上传关键要素，控制站报文形如："
     "C01,202612030800,2114,3.62,0.55,412.8,4.1,12.4。")
heading("2.3　各站类通信与供电配置", 2)
table(
    ["站类", "数量", "通信方式", "供电方式", "上报频次"],
    [
        ["雨量站 R01—R10", "10", "4G（R01—R05 另配北斗）", "太阳能 + 蓄电池", "5 min 或 0.2 mm 触发"],
        ["支流流量站 F01—F16", "16", "4G（F01、F02、F05 另配北斗）", "太阳能 + 蓄电池", "5 min"],
        ["干流分段站 G01—G05", "5", "4G", "太阳能 / 市电", "5 min"],
        ["出口控制站 C01", "1", "4G + 北斗", "市电 + 太阳能", "5 min（北斗 10 min）"],
        ["水位站 W01—W03", "3", "4G", "太阳能 + 蓄电池", "5 min"],
        ["水质站 Q01—Q02", "2", "4G", "市电", "每月 1 次（汛期加密）"],
        ["气象站 M01、M02", "2", "4G（M02 另配北斗）", "太阳能 + 蓄电池", "10 min"],
    ],
    widths=[4.4, 1.2, 5.0, 3.2, 3.8],
    cap="表 1　各站类通信与供电配置",
    left_cols=(0, 2),
)
para("注：加装北斗的 10 个站为 C01、R01—R05、F01、F02、F05、M02，与实际部署的 device.comm 字段一致。")

# ================= 3 =================
heading("3　中心站网络与地址规划")
heading("3.1　服务器与端口", 2)
para("中心站部署在腾讯云轻量服务器（2 核 2 GB、40 GB SSD、3 Mbps），操作系统 Ubuntu 22.04，"
     "用 Docker Compose 编排 6 个服务。对外只开放 8080（Web）和 22（SSH），MQTT 1883、EMQX 管理台 18083 "
     "按需在防火墙放行。")
table(
    ["服务/端口", "协议", "用途", "是否对外"],
    [
        ["kunes-web 8080", "HTTP", "Web 平台（驾驶舱、地图、查询、预警、管理）", "是"],
        ["kunes-emqx 1883", "MQTT", "遥测站数据上报与指令下发", "按需"],
        ["kunes-emqx 8083", "WebSocket", "浏览器 / 工具通过 WebSocket 连 MQTT", "按需"],
        ["kunes-emqx 18083", "HTTP", "EMQX 管理台", "按需"],
        ["kunes-pg 5432", "PostgreSQL", "数据库（仅容器内网访问）", "否"],
    ],
    widths=[3.6, 2.2, 7.4, 1.8],
    cap="表 2　中心站服务与端口",
    left_cols=(0, 2),
)
heading("3.2　主题与账号规划", 2)
para("MQTT 主题按“系统/流域/站码/方向”分层：上行主题 hydro/kunes/{站码}/data，下行主题 hydro/kunes/{站码}/cmd，"
     "QoS 1；中心账号 center，各测站使用独立账号（如 R01/R01@2026），便于按站审计和禁用。"
     "报文统一为 JSON 信封：ver、station、type、time、seq、data、battery、signal。")
para("为便于运维，MQTT 数据页展示在线连接数、活跃主题、24 h 报文量、报文速率（近 2 h 每 10 min）、主题分布和最近 20 条报文，"
     "并分别判断 Broker 端口、管理接口、入库链路和在线测站四项状态。")

# ================= 4 =================
heading("4　供电与防护")
heading("4.1　供电", 2)
para("野外站点采用太阳能板 + 蓄电池供电：雨量站、水位站配 20 W 太阳能板 + 24 Ah 蓄电池，流量站配 50 W + 65 Ah，"
     "气象站配 20 W + 38 Ah；出口控制站和水质站有市电条件，采用市电 + 太阳能双路。"
     "蓄电池容量按连续阴雨 3～5 天自给设计，低温型电池可在 −40 ℃ 工作。")
heading("4.2　防雷与接地", 2)
para("按 GB 50057 设置防雷：立杆顶部装避雷针，电源线和信号线分别加装 SPD，机箱和立杆可靠接地，"
     "接地电阻不大于 4 Ω；天线引下线与接地体分开敷设。RTU 采用宽压输入，具备反接和过压保护。")
heading("4.3　冬季防护与安装", 2)
para("站点基础按冻土深度设计，立杆埋深不小于 1.2 m，混凝土基座高出地面 0.3 m；机箱安装高度 1.2～1.5 m。"
     "冬季防护采取保温机箱、低温蓄电池和太阳能板倾角优化（≥50°）措施，防止积雪覆盖；雨量站承水口加防风圈、进水口加滤网。")

# ================= 5 =================
heading("5　通信可靠性措施")
heading("5.1　心跳与在线判定", 2)
para("入库程序每收到一条有效报文就更新 device.last_seen 并写入心跳表 bridge_heartbeat；Web 以“1 小时内收到数据”"
     "作为在线判定，超过 1 小时标为离线；24 小时内出现告警则标为告警状态。")
heading("5.2　QoS 1 与断点续传", 2)
para("上行采用 QoS 1（至少一次），配合报文中的 seq 序号去重：raw_message 对 (station, seq) 建唯一约束，"
     "重复投递不会重复入库。网络中断时 RTU 把报文存入本地缓存，恢复后按 seq 顺序补发；"
     "系统提供“模拟断网 30 秒”演示：模拟器缓存中断期间的报文，恢复后一次补传并写入 retransmit_log 记录补传条数。")
heading("5.3　重连与补传流程", 2)
para("终端侧：检测到 4G 断链后自动重连（指数退避，最长 5 min 一次），重连成功后先补发缓存报文，再转入正常周期；"
     "若 4G 长时间不可用则切换北斗短报文，北斗链路只传关键要素。中心侧：入库程序订阅断链重连、"
     "未注册站码报文丢弃并记 reject_log，避免未授权数据进入生产表。")

# ================= 6 =================
heading("6　小结")
para("通信系统以“4G 公网为主、北斗短报文兜底”的混合组网覆盖全流域 39 个测站，"
     "通过 MQTT 主题分级、QoS 1、序号去重、本地缓存补传和心跳监测保证数据不丢、状态可查；"
     "中心站用 Docker 部署，Web 端集中展示通信状态与报文明细，满足任务书对通信链路和断点续传的要求。")

doc.save(OUT)
print("saved", OUT, os.path.getsize(OUT))
