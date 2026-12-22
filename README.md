# 巩乃斯河上游流域水文自动测报系统

课程设计项目（水利工程安全智能监测与控制）：流域 GIS 分析 → 遥测站网规划 → MQTT/PostgreSQL 数据链路 → Web 展示平台。

![驾驶舱](screenshots/13_驾驶舱_和风天气实况.png)

## 在线演示

**http://159.75.135.168:8080**（腾讯云轻量服务器 · Ubuntu 22.04 · Docker 部署）

账号：`admin / admin123`（登录后可在「用户管理 → 修改我的密码」修改）

## 项目概况

| 项 | 数值 |
|---|---|
| 流域面积 | 1528.1 km²（边界几何量算 1527.3 km²） |
| 位置 | 新疆伊犁州，84.137°E–84.976°E，43.420°N–43.785°N |
| 高程 | 2113–4573 m，平均 3288.4 m |
| 干流长度 | 77.6 km（出口至河源最长汇流路径） |
| 河网 | 49 段、234.6 km |
| 子流域 | 10 个（S01–S10） |
| 遥测站 | **39 个**：雨量 10、支流流量 16、干流流量 5、控制 1、水位 3、水质 2、气象 2 |

## 功能

| 菜单 | 说明 |
|---|---|
| 驾驶舱 | 5 张指标卡、站点状态条、24 h 雨量柱状图、干流流量过程线（6 站）、和风天气实况 + 3 天预报 |
| 流域一张图 | Leaflet 在线卫星/本地影像/地形晕渲，子流域配色与面积标注**与 QGIS 工程一致**，叠加河网、边界与 39 个站 |
| 实时监控 | 子菜单：**列表版**（最新值、仪器清单、在线状态）/ **地图版**（行政图 ⇄ 卫星图切换，按状态或站类着色） |
| 查询系统 | 多站 + 要素 + 时段组合查询，曲线与表格，导出 CSV/Excel；另含数据质量统计（正常/可疑/缺失） |
| 预警管理 | 蓝/黄/橙/红四级预警、24 h 统计、近 7 天趋势图、阈值在线配置 |
| 测站管理 | 测站台账 + 新站注册（地图拾取经纬度）+ 删除；含仪器清单、安装日期、通信方式 |
| 用户管理 | 用户与角色（admin / operator / viewer）、修改我的密码、管理员重置密码 |
| MQTT 数据 | 在线连接、活跃主题、24 h 报文量、报文速率（近 2 h）、主题分布、最近 20 条报文；通道状态分四项；含断点续传演示（模拟断网 30 s） |

![一张图](screenshots/11_一张图_子流域同QGIS.png)

## 技术栈

- **数据库**：PostgreSQL 16（Docker），8 张表 + 2 个视图：`device` `element` `raw_message` `production` `alarm` `alarm_rule` `app_user` `reject_log`
- **消息**：EMQX 5.8（MQTT 3.1.1），主题 `hydro/kunes/{站码}/data`，QoS 1，统一 JSON 报文
- **后端**：Python 3.12 + Flask 3.1 + psycopg2 + paho-mqtt
- **前端**：Flask 模板 + 原生 JS + SVG 自绘图表 + Leaflet 1.9（本地化）+ Esri 底图
- **地图数据**：QGIS 3.44 工程（`gis/`），子流域配色 / 标注锚点与工程一致
- **天气**：和风天气 QWeather Web API（实况 + 3 天预报，未配置时回落站网实测）

## 目录结构

```
kunes_iot/
├─ db/               建库 SQL（01_schema / 02_devices / 03_app / 04_web2 / 05_views）
├─ bridge/           MQTT → PostgreSQL 入库程序（注册制，未注册丢弃）
├─ simulator/        演示数据源（按时间函数生成；默认不补历史，只上报最新数据，BACKFILL_DAYS 可调）
├─ webapp/           Flask 平台（模板、静态资源、API、和风天气）
├─ deploy/           部署脚本（deploy.sh / upload.py / nginx.conf）
├─ docs/             设计报告、程序设计、数据库结构表等
├─ gis/              QGIS 工程与矢量数据
├─ screenshots/      页面截图
├─ Dockerfile
├─ docker-compose.yml         本地开发（pg + emqx）
├─ docker-compose.prod.yml    生产（pg + emqx + init + web + ingest + 可选 simulator）
├─ start_web.ps1 / stop_web.ps1
└─ README.md
```

## 本地运行（Windows）

```powershell
docker compose up -d                      # 起数据库与 MQTT
python db/init_db.py                      # 建表 + 39 个测站
python webapp/init_users.py               # 默认用户 + 视图
python bridge/ingest.py                   # 入库
python simulator/keepalive.py             # 演示数据（可关）
python webapp/app.py                      # http://127.0.0.1:8080
```

默认账号：`admin / admin123`（另有 operator、viewer），首次部署请立即改密码。

## 部署到服务器

```bash
# 服务器（Ubuntu 22.04+，已装 Docker）
git clone <仓库地址> kunes && cd kunes
sudo bash deploy/deploy.sh demo      # 带演示数据；去掉 demo 为纯生产
```

或从 Windows 一键上传部署：

```powershell
python deploy/upload.py --host 1.2.3.4 --user root --key C:\Users\你\.ssh\id_rsa --demo
```

默认端口：Web 8080、MQTT 1883、EMQX 18083。域名 + HTTPS 见 `deploy/nginx.conf`。

## 已部署环境

| 项 | 值 |
|---|---|
| 服务器 | 腾讯云轻量 2C2G / 40 GB SSD / 3 Mbps（Ubuntu 22.04） |
| 访问地址 | http://159.75.135.168:8080 |
| 容器 | kunes-pg / kunes-emqx / kunes-init / kunes-web / kunes-ingest / kunes-sim |
| 代码目录 | `/opt/kunes` |
| 端口 | 8080 Web（1883 MQTT、18083 EMQX 需在防火墙单独放行） |

常用运维命令：

```bash
sudo docker ps                                  # 查看服务
sudo docker logs kunes-web --tail 50            # Web 日志
sudo docker exec kunes-pg psql -U postgres -d hydro -c '\dt hydro.*'
cd /opt/kunes && sudo docker compose -f docker-compose.prod.yml --profile demo up -d --build
```

## 和风天气配置

驾驶舱 →「实时气象」卡片底部（admin 可见）填入 API Key 与专属 API Host（形如 `xxxxx.re.qweatherapi.com`），保存即生效；也可写 `webapp/qweather.json` 或设环境变量 `QWEATHER_KEY` / `QWEATHER_HOST`。

## 接口

| 接口 | 说明 |
|---|---|
| `GET /api/summary` | 驾驶舱指标 |
| `GET /api/realtime` | 各站最新值 |
| `GET /api/dashboard/flow` | 干流流量过程（6 站） |
| `GET /api/dashboard/flow_check` | 上下游一致性自检 |
| `GET /api/weather/live` | 和风天气实况 + 3 天预报 |
| `GET /api/alarms`、`GET/POST /api/alarm/rules` | 预警与阈值 |
| `GET/POST /api/stations` | 测站台账与注册 |
| `GET /api/station/<code>` | 单站详情 |

## 文档

- `docs/巩乃斯河上游流域_最终设计报告.docx` / `.pdf`（51 页，6 章 + 参考资料，图 1–16、表 1–27，文末附图 2 张缩为 A4 竖页）
- `docs/程序设计.docx`、`docs/数据库结构表.xlsx`
- `docs/需求分析.docx`、`docs/遥测站点.docx`、`docs/数据传输.docx`
- `docs/A3附图/`：A3 附图 1《项目分布地形图》（200 m 等高线）、A3 附图 2《遥测站点布置图》，各含 PDF + PNG

## 说明

- 演示数据由 `simulator/keepalive.py` 按洪水过程线生成，仅用于界面演示；接真实 RTU 时停掉该服务即可。
- `webapp/qweather.json` 含密钥，已加入 `.gitignore`，请勿提交。
