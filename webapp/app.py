# -*- coding: utf-8 -*-
"""巩乃斯河水文自动测报系统 Web 平台（Flask）"""
import csv
import hashlib
import io
import json
import mimetypes
import os
import secrets
import sys
from datetime import datetime, timedelta, timezone

import psycopg2
import psycopg2.extras
from flask import (Flask, Response, g, jsonify, redirect, render_template, request,
                   session, url_for)


BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)      # 保证 gunicorn 方式启动时也能 import qweather

import qweather  # noqa: E402
DSN = os.getenv("PG_DSN", "host=127.0.0.1 port=5432 dbname=hydro user=hydro_app password=Hydro@2026")
CST = timezone(timedelta(hours=8))

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = os.getenv("APP_SECRET", "kunes-hydro-2026-secret")
app.config["JSON_AS_ASCII"] = False
mimetypes.add_type("image/webp", ".webp")


# ---------------- 数据库 ----------------
def get_db():
    if "db" not in g:
        g.db = psycopg2.connect(DSN)
        g.db.autocommit = True
        # 统一按北京时间显示（容器没装 tzdata 时 PG 会话默认是 UTC）
        with g.db.cursor() as cur:
            cur.execute("SET TIME ZONE 'Asia/Shanghai'")
    return g.db


@app.after_request
def _no_cache_html(resp):
    """HTML 页面不缓存，避免改动后浏览器还显示旧版"""
    if resp.mimetype == "text/html":
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        resp.headers["Pragma"] = "no-cache"
    return resp


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, args=None, one=False):
    with get_db().cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, args or ())
        rows = cur.fetchall()
    return (rows[0] if rows else None) if one else rows


def execute(sql, args=None):
    with get_db().cursor() as cur:
        cur.execute(sql, args or ())
        return cur.rowcount


# ---------------- 密码 ----------------
def hash_pwd(password, salt=None):
    salt = salt or secrets.token_hex(8)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120000)
    return "pbkdf2$%s$%s" % (salt, dk.hex())


def check_pwd(password, stored):
    try:
        _, salt, _ = stored.split("$")
    except ValueError:
        return False
    return secrets.compare_digest(hash_pwd(password, salt), stored)


def login_required(fn):
    from functools import wraps

    @wraps(fn)
    def wrapper(*a, **kw):
        if "user" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"ok": False, "error": "未登录"}), 401
            return redirect(url_for("login"))
        return fn(*a, **kw)

    return wrapper


def admin_required(fn):
    from functools import wraps

    @wraps(fn)
    def wrapper(*a, **kw):
        if session.get("role") != "admin":
            return jsonify({"ok": False, "error": "需要管理员权限"}), 403
        return fn(*a, **kw)

    return wrapper


# ---------------- 页面 ----------------
@app.route("/")
def index():
    return redirect(url_for("dashboard") if "user" in session else url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        u = (request.form.get("username") or "").strip()
        p = request.form.get("password") or ""
        row = query("select * from hydro.app_user where username=%s", (u,), one=True)
        if row and check_pwd(p, row["password_hash"]):
            session["user"] = row["username"]
            session["role"] = row["role"]
            session["display"] = row["display_name"] or row["username"]
            execute("update hydro.app_user set last_login=now() where id=%s", (row["id"],))
            return redirect(url_for("dashboard"))
        error = "用户名或密码错误"
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", page="dashboard")


@app.route("/realtime")
@login_required
def realtime():
    return render_template("realtime.html", page="realtime")


@app.route("/realtime-map")
@login_required
def realtime_map():
    return render_template("realtime_map.html", page="realtime_map")


@app.route("/query")
@login_required
def query_page():
    return render_template("query.html", page="query")


@app.route("/map")
@login_required
def map_page():
    return render_template("map.html", page="map")


@app.route("/schema")
@login_required
def schema_page():
    return render_template("schema.html", page="schema")


@app.route("/mqtt")
@login_required
def mqtt_page():
    return render_template("mqtt.html", page="mqtt")


@app.route("/stations")
@login_required
def stations_page():
    return render_template("stations.html", page="stations")


@app.route("/users")
@login_required
def users_page():
    return render_template("users.html", page="users")


# ---------------- API ----------------
@app.route("/api/summary")
@login_required
def api_summary():
    dev = query("""select count(*) total,
                          count(*) filter (where last_seen > now() - interval '1 hour') online
                   from hydro.device where registered""", one=True)
    rain = query("""select coalesce(sum(v),0) v from (
                        select station, max(value) v from hydro.production
                        where element='rain_accum' and ts > date_trunc('day', now())
                        group by station) t""", one=True)
    flow = query("""select value, station, ts from hydro.production
                    where element='flow' order by ts desc limit 1""", one=True)
    lvl = query("""select value, station, ts from hydro.production
                   where element='level' order by ts desc limit 1""", one=True)
    alarm = query("""select count(*) c from hydro.alarm where ts > now() - interval '24 hours'""", one=True)
    total = dev["total"] or 0
    online = dev["online"] or 0
    return jsonify({
        "stations": total,
        "online": online,
        "offline": total - online,
        "online_rate": round(online / total * 100, 1) if total else 0,
        "rain_today": round(float(rain["v"]), 1),
        "flow_now": round(float(flow["value"]), 1) if flow else 0,
        "flow_station": flow["station"] if flow else "-",
        "flow_time": flow["ts"].strftime("%H:%M") if flow else "-",
        "level_now": round(float(lvl["value"]), 2) if lvl else 0,
        "level_station": lvl["station"] if lvl else "-",
        "level_time": lvl["ts"].strftime("%H:%M") if lvl else "-",
        "alarms24": alarm["c"],
    })


@app.route("/api/dashboard/rain")
@login_required
def api_rain():
    rows = query("""select d.station, d.name, coalesce(max(p.value),0) v
                    from hydro.device d
                    left join hydro.production p on p.station=d.station and p.element='rain_accum'
                         and p.ts > now() - interval '24 hours'
                    where d.registered and d.dev_type='rain'
                    group by d.station, d.name order by d.station""")
    return jsonify([{"station": r["station"], "name": r["name"], "value": round(float(r["v"]), 1)} for r in rows])


@app.route("/api/dashboard/flow")
@login_required
def api_flow():
    # 干流：上游 → 下游（G05、G04、G03、G02、G01、C01 出口控制站）
    order = ["G05", "G04", "G03", "G02", "G01", "C01"]
    label = {"C01": "C01 控制站"}
    rows = query("""select station, ts, value from hydro.production
                    where element='flow' and station = ANY(%s)
                      and ts > now() - interval '24 hours'
                    order by ts""", (order,))
    series = {}
    for st in order:
        series[label.get(st, st)] = []
    for r in rows:
        key = label.get(r["station"], r["station"])
        series[key].append([r["ts"].strftime("%m-%d %H:%M"), round(float(r["value"]), 1)])
    return jsonify({k: v for k, v in series.items() if v})


@app.route("/api/dashboard/flow_check")
@login_required
def api_flow_check():
    """校核：同一时刻干流流量是否满足 下游 >= 上游"""
    rows = query("""select ts,
                           max(case when station='C01' then value end) c,
                           max(case when station='G01' then value end) g1,
                           max(case when station='G02' then value end) g2,
                           max(case when station='G03' then value end) g3,
                           max(case when station='G04' then value end) g4,
                           max(case when station='G05' then value end) g5
                    from hydro.production
                    where element='flow' and station = ANY(%s) and ts > now() - interval '24 hours'
                    group by ts order by ts""", (["C01", "G01", "G02", "G03", "G04", "G05"],))
    bad = [r for r in rows if r["c"] is not None and r["g5"] is not None and
           not (r["c"] >= r["g1"] >= r["g2"] >= r["g3"] >= r["g4"] >= r["g5"])]
    return jsonify({"points": len(rows), "violations": len(bad),
                    "ok": len(bad) == 0,
                    "sample": [{"ts": r["ts"].strftime("%H:%M"),
                                "C01": round(float(r["c"]), 1) if r["c"] else None,
                                "G01": round(float(r["g1"]), 1) if r["g1"] else None,
                                "G05": round(float(r["g5"]), 1) if r["g5"] else None} for r in rows[-5:]]})


@app.route("/api/settings/qweather", methods=["GET", "POST"])
@login_required
def api_qweather_cfg():
    conf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qweather.json")
    if request.method == "GET":
        key, host = qweather.load_config()
        return jsonify({"host": host, "has_key": bool(key),
                        "key_masked": (key[:4] + "****" + key[-4:]) if len(key) > 8 else ("****" if key else "")})
    if session.get("role") != "admin":
        return jsonify({"ok": False, "error": "仅管理员可修改"}), 403
    body = request.get_json(silent=True) or {}
    key = (body.get("key") or "").strip()
    host = (body.get("host") or "").strip() or "https://devapi.qweather.com"
    try:
        cfg = json.load(open(conf, encoding="utf-8")) if os.path.exists(conf) else {}
    except Exception:
        cfg = {}
    if key:
        cfg["key"] = key
    cfg["host"] = host
    with open(conf, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    qweather._cache["ts"] = 0
    qweather._cache["data"] = None
    return jsonify({"ok": True, "host": host})


@app.route("/api/weather/live")
@login_required
def api_weather_live():
    """和风天气实况 + 3 天预报（无 Key 或调用失败时返回 ok=false，前端自动回落站网实测）"""
    try:
        lon, lat = 84.50, 43.60          # 流域中心，可用 ?lon=&lat= 覆盖
        lon = float(request.args.get("lon", lon))
        lat = float(request.args.get("lat", lat))
    except Exception:
        lon, lat = 84.50, 43.60
    return jsonify(qweather.fetch(lon, lat))


@app.route("/api/weather")
@login_required
def api_weather():
    rows = query("""select distinct on (p.element) p.element, p.value, p.ts, e.name, e.unit, p.station
                    from hydro.production p join hydro.element e on e.code=p.element
                    where p.station='M01'
                    order by p.element, p.ts desc""")
    data = {r["element"]: {"value": round(float(r["value"]), 1), "name": r["name"], "unit": r["unit"]} for r in rows}
    last = max((r["ts"] for r in rows), default=None)
    rain = query("""select value, ts from hydro.production where element='rain_intensity'
                    order by ts desc limit 1""", one=True)
    wet = query("""select coalesce(sum(v),0) v from (
                     select station, max(value) v from hydro.production
                     where element='rain_accum' and ts > date_trunc('day', now()) group by station) t""", one=True)
    return jsonify({"station": "M01", "time": last.strftime("%m-%d %H:%M") if last else "-", "data": data,
                    "raining": bool(rain and rain["value"] and float(rain["value"]) > 0.05),
                    "rain_intensity": round(float(rain["value"]), 2) if rain and rain["value"] is not None else 0,
                    "rain_today": round(float(wet["v"]), 1) if wet else 0})


@app.route("/api/realtime")
@login_required
def api_realtime():
    rows = query("""select d.station, d.name, d.dev_type, d.sub_type, d.status, d.last_seen, d.instruments, d.install_date, d.selection, d.comm,
                           jsonb_object_agg(p.element, p.value) filter (where p.element is not null) as vals,
                           max(p.ts) as ts,
                           exists(select 1 from hydro.alarm a where a.station=d.station
                                  and a.ts > now() - interval '10 minutes') as has_alarm
                    from hydro.device d
                    left join hydro.production p on p.station=d.station
                         and p.ts > now() - interval '6 hours'
                    where d.registered
                    group by d.station, d.name, d.dev_type, d.sub_type, d.status, d.last_seen, d.instruments, d.install_date, d.selection, d.comm
                    order by d.station""")
    out = []
    for r in rows:
        online = bool(r["last_seen"]) and (datetime.now(CST) - r["last_seen"]).total_seconds() < 3600
        out.append({
            "station": r["station"], "name": r["name"], "type": r["dev_type"],
            "sub_type": r["sub_type"] or "",
            "status": "online" if online else "offline",
            "selection": r["selection"] or "-", "comm": r["comm"] or "-",
            "alarm": bool(r["has_alarm"]),
            "instruments": r["instruments"] or "-",
            "install_date": r["install_date"].strftime("%Y-%m-%d") if r["install_date"] else "-",
            "ts": r["ts"].strftime("%m-%d %H:%M") if r["ts"] else "-",
            "values": r["vals"] or {},
        })
    return jsonify(out)


@app.route("/api/query")
@login_required
def api_query():
    station = request.args.get("station") or ""
    stations = request.args.get("stations") or ""
    element = request.args.get("element") or ""
    t1 = request.args.get("from") or ""
    t2 = request.args.get("to") or ""
    limit = min(int(request.args.get("limit", 500)), 2000)
    sql = """select p.id, p.station, d.name, p.element, e.name as element_name, e.unit,
                    p.value, p.ts, p.quality
             from hydro.production p
             join hydro.device d on d.station=p.station
             join hydro.element e on e.code=p.element
             where d.registered"""
    args = []
    if stations:
        names = [x.strip().upper() for x in stations.split(",") if x.strip()]
        if names:
            sql += " and p.station = ANY(%s)"; args.append(names)
    elif station:
        sql += " and p.station=%s"; args.append(station)
    if element:
        sql += " and p.element=%s"; args.append(element)
    if t1:
        sql += " and p.ts >= %s"; args.append(t1)
    if t2:
        sql += " and p.ts <= %s"; args.append(t2)
    sql += " order by p.ts desc, p.id desc limit %s"
    args.append(limit)
    rows = query(sql, args)
    return jsonify([{
        "id": r["id"], "station": r["station"], "name": r["name"],
        "element": r["element"], "element_name": r["element_name"], "unit": r["unit"],
        "value": round(float(r["value"]), 3), "ts": r["ts"].strftime("%Y-%m-%d %H:%M:%S"),
        "quality": r["quality"],
    } for r in rows])


@app.route("/api/query.csv")
@login_required
def api_query_csv():
    data = json.loads(api_query().get_data(as_text=True))
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["站码", "站名", "要素", "要素名", "数值", "单位", "时间", "质量"])
    for r in data:
        w.writerow([r["station"], r["name"], r["element"], r["element_name"], r["value"], r["unit"], r["ts"], r["quality"]])
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=query.csv"})


@app.route("/api/stations", methods=["GET", "POST"])
@login_required
def api_stations():
    if request.method == "GET":
        rows = query("""select station, name, dev_type, sub_type, subbasin, lon, lat, elev_m,
                               registered, status, last_seen, created_by, created_at,
                               instruments, install_date, selection, comm,
                               exists(select 1 from hydro.alarm a where a.station=d.station
                                      and a.ts > now() - interval '10 minutes') as has_alarm
                        from hydro.device d where registered order by station""")
        return jsonify([{
            "station": r["station"], "name": r["name"], "type": r["dev_type"],
            "sub_type": r["sub_type"] or "", "subbasin": r["subbasin"] or "",
            "lon": float(r["lon"]) if r["lon"] is not None else None,
            "lat": float(r["lat"]) if r["lat"] is not None else None,
            "elev": float(r["elev_m"]) if r["elev_m"] is not None else None,
            "registered": r["registered"], "status": r["status"],
            "last_seen": r["last_seen"].strftime("%m-%d %H:%M") if r["last_seen"] else "-",
            "created_by": r["created_by"] or "-",
            "instruments": r["instruments"] or "-",
            "install_date": r["install_date"].strftime("%Y-%m-%d") if r["install_date"] else "-",
            "selection": r["selection"] or "-",
            "comm": r["comm"] or "-",
            "alarm": bool(r["has_alarm"]),
        } for r in rows])

    body = request.get_json(force=True) or {}
    code = (body.get("station") or "").strip().upper()
    name = (body.get("name") or "").strip()
    dev_type = body.get("type") or "rain"
    lon = body.get("lon"); lat = body.get("lat")
    elev = body.get("elev")
    subbasin = body.get("subbasin") or ""
    if not code or not name:
        return jsonify({"ok": False, "error": "站码和站名必填"}), 400
    if len(code) > 8 or not code.isalnum():
        return jsonify({"ok": False, "error": "站码最多 8 位字母数字"}), 400
    if lon is None or lat is None:
        return jsonify({"ok": False, "error": "请在地图上拾取经纬度"}), 400
    exists = query("select 1 from hydro.device where station=%s", (code,), one=True)
    if exists:
        return jsonify({"ok": False, "error": "站码已存在"}), 409
    execute("""insert into hydro.device
               (station, name, dev_type, sub_type, subbasin, lon, lat, elev_m, topic, registered, status, created_by, registered_at)
               values (%s,%s,%s,%s,%s,%s,%s,%s,%s,true,'offline',%s,now())""",
            (code, name, dev_type, body.get("sub_type") or "", subbasin, lon, lat, elev,
             "hydro/kunes/%s/data" % code, session.get("user")))
    return jsonify({"ok": True, "station": code})


@app.route("/api/password", methods=["POST"])
@login_required
def api_change_password():
    """修改当前登录用户的密码"""
    body = request.get_json(silent=True) or {}
    old = body.get("old") or ""
    new = (body.get("new") or "").strip()
    if len(new) < 6:
        return jsonify({"ok": False, "error": "新密码至少 6 位"}), 400
    row = query("select * from hydro.app_user where username=%s", (session.get("user"),), one=True)
    if not row or not check_pwd(old, row["password_hash"]):
        return jsonify({"ok": False, "error": "原密码不正确"}), 400
    execute("update hydro.app_user set password_hash=%s where username=%s", (hash_pwd(new), session.get("user")))
    return jsonify({"ok": True})


@app.route("/api/users/<username>/password", methods=["POST"])
@login_required
def api_reset_password(username):
    """管理员重置他人密码"""
    if session.get("role") != "admin":
        return jsonify({"ok": False, "error": "仅管理员可重置"}), 403
    body = request.get_json(silent=True) or {}
    new = (body.get("new") or "").strip()
    if len(new) < 6:
        return jsonify({"ok": False, "error": "新密码至少 6 位"}), 400
    if not query("select 1 from hydro.app_user where username=%s", (username,), one=True):
        return jsonify({"ok": False, "error": "用户不存在"}), 404
    execute("update hydro.app_user set password_hash=%s where username=%s", (hash_pwd(new), username))
    return jsonify({"ok": True})


@app.route("/api/users", methods=["GET", "POST"])
@login_required
def api_users():
    if request.method == "GET":
        rows = query("select id, username, display_name, role, created_at, last_login from hydro.app_user order by id")
        return jsonify([{
            "id": r["id"], "username": r["username"], "display": r["display_name"] or "",
            "role": r["role"],
            "created": r["created_at"].strftime("%Y-%m-%d"),
            "last_login": r["last_login"].strftime("%m-%d %H:%M") if r["last_login"] else "-",
        } for r in rows])
    if session.get("role") != "admin":
        return jsonify({"ok": False, "error": "需要管理员权限"}), 403
    body = request.get_json(force=True) or {}
    u = (body.get("username") or "").strip()
    p = body.get("password") or ""
    if not u or len(p) < 6:
        return jsonify({"ok": False, "error": "用户名必填，密码至少 6 位"}), 400
    if query("select 1 from hydro.app_user where username=%s", (u,), one=True):
        return jsonify({"ok": False, "error": "用户名已存在"}), 409
    execute("insert into hydro.app_user (username, display_name, password_hash, role) values (%s,%s,%s,%s)",
            (u, body.get("display") or u, hash_pwd(p), body.get("role") or "viewer"))
    return jsonify({"ok": True})


@app.route("/api/broker/test")
@login_required
def api_broker_test():
    import time as _t
    import paho.mqtt.client as mqtt
    t0 = _t.time()
    try:
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="web-probe")
        c.username_pw_set(os.getenv("MQTT_USER", "center"), os.getenv("MQTT_PASS", "Center@2026"))
        c.connect(os.getenv("MQTT_HOST", "127.0.0.1"), int(os.getenv("MQTT_PORT", "1883")), 5)
        c.disconnect()
        return jsonify({"ok": True, "latency": int((_t.time() - t0) * 1000)})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})


_emqx_cache = {"token": None, "ts": 0}


def _emqx_token():
    """登录 EMQX 控制台拿 JWT（缓存 50 分钟）"""
    import time as _t
    import urllib.request as _u
    if _emqx_cache["token"] and _t.time() - _emqx_cache["ts"] < 1200:
        return _emqx_cache["token"]
    host = os.getenv("EMQX_HOST", "emqx")
    port = os.getenv("EMQX_API_PORT", "18083")
    body = json.dumps({"username": os.getenv("EMQX_USER", "admin"),
                       "password": os.getenv("EMQX_PASS", "Kunes@2026")}).encode()
    req = _u.Request("http://%s:%s/api/v5/login" % (host, port), data=body,
                     headers={"Content-Type": "application/json"})
    with _u.urlopen(req, timeout=4) as r:
        tok = json.loads(r.read().decode()).get("token")
    _emqx_cache["token"], _emqx_cache["ts"] = tok, _t.time()
    return tok


def _emqx_get(path):
    """带重试的 EMQX API GET（token 过期自动重登，网络抖动重试 3 次）"""
    import time as _t
    import urllib.request as _u
    import urllib.error as _ue
    host = os.getenv("EMQX_HOST", "emqx")
    port = os.getenv("EMQX_API_PORT", "18083")
    url = "http://%s:%s/api/v5%s" % (host, port, path)
    last = None
    for attempt in range(3):
        tok = _emqx_token()
        try:
            with _u.urlopen(_u.Request(url, headers={"Authorization": "Bearer " + tok}), timeout=6) as r:
                return json.loads(r.read().decode())
        except _ue.HTTPError as e:
            last = "HTTP %s" % e.code
            if e.code == 401:
                _emqx_cache["token"] = None
                continue
        except Exception as e:
            last = str(e)
        _t.sleep(0.4)
    raise RuntimeError(last or "EMQX API 不可用")


def _emqx_stats():
    """EMQX 节点统计（连接数/主题数）+ 累计收发指标（messages.* 在 /metrics）"""
    try:
        nodes = _emqx_get("/stats")
        if not nodes:
            raise RuntimeError("EMQX /stats 返回空")
        def total(key):
            return int(sum(n.get(key, 0) or 0 for n in nodes))
        out = {
            "ok": True,
            "connections": total("connections.count"),
            "sessions": total("sessions.count"),
            "topics": total("topics.count"),
            "subscriptions": total("subscriptions.count"),
            "msg_received": 0, "msg_sent": 0, "msg_dropped": 0, "bytes_received": 0,
        }
        try:
            met = _emqx_get("/metrics") or []
            def m(key):
                return int(sum(n.get(key, 0) or 0 for n in met))
            out["msg_received"] = m("messages.received")
            out["msg_sent"] = m("messages.sent")
            out["msg_dropped"] = m("messages.dropped")
            out["bytes_received"] = m("bytes.received")
        except Exception:
            pass
        return out
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.route("/api/mqtt/stats")
@login_required
def api_mqtt_stats():
    """MQTT 数据总览：EMQX 实时计数 + 库内报文统计"""
    db = query("""select
        (select count(*) from hydro.raw_message where received_at > now() - interval '24 hours') raw24,
        (select count(*) from hydro.production   where ts       > now() - interval '24 hours') prod24,
        (select count(*) from hydro.reject_log   where received_at > now() - interval '24 hours') drop24,
        (select count(distinct station) from hydro.raw_message where received_at > now() - interval '24 hours') stations24,
        (select count(*) from hydro.raw_message) raw_all,
        (select max(received_at) from hydro.raw_message) last_raw""", one=True)

    # 近 2 小时、每 10 分钟一格的报文量
    buckets = query("""select to_char(date_trunc('hour', received_at) + floor(extract(minute from received_at)/10)*interval '10 min', 'HH24:MI') t,
                              count(*) n
                       from hydro.raw_message
                       where received_at > now() - interval '2 hours'
                       group by 1 order by 1""")
    got = {b["t"]: int(b["n"]) for b in buckets}
    # 补齐近 2 小时的 12 个 10 分钟格子，没有报文的补 0，曲线才连续
    base = datetime.now(CST).replace(second=0, microsecond=0)
    base = base.replace(minute=base.minute - base.minute % 10)
    rate = []
    for i in range(11, -1, -1):
        t = base - timedelta(minutes=10 * i)
        key = t.strftime("%H:%M")
        rate.append({"station": key, "value": got.get(key, 0)})

    topics = query("""select topic, count(*) n, count(distinct station) s
                      from hydro.raw_message
                      where received_at > now() - interval '24 hours'
                      group by topic order by n desc limit 12""")

    recent = query("""select station, topic, qos, seq, msg_time, received_at,
                             length(payload::text) size
                      from hydro.raw_message order by id desc limit 20""")

    emqx = _emqx_stats()
    return jsonify({
        "emqx": emqx,
        "db": {
            "raw24": int(db["raw24"]), "prod24": int(db["prod24"]), "drop24": int(db["drop24"]),
            "stations24": int(db["stations24"]), "raw_all": int(db["raw_all"]),
            "last_raw": db["last_raw"].strftime("%m-%d %H:%M:%S") if db["last_raw"] else "-",
        },
        "rate": rate,
        "topics": [{"topic": t["topic"], "n": int(t["n"]), "stations": int(t["s"])} for t in topics],
        "recent": [{"station": r["station"], "topic": r["topic"], "qos": r["qos"], "seq": r["seq"],
                    "time": r["msg_time"].strftime("%m-%d %H:%M:%S") if r["msg_time"] else "-",
                    "recv": r["received_at"].strftime("%m-%d %H:%M:%S"),
                    "size": int(r["size"] or 0)} for r in recent],
    })


@app.route("/api/broker/info")
@login_required
def api_broker_info():
    """页面展示用：公网地址由请求 host 推断，端口与账号来自环境变量"""
    host = (request.host or "").split(":")[0]
    local = host in ("127.0.0.1", "localhost")
    return jsonify({
        "host": host,
        "mqtt_port": int(os.getenv("MQTT_PORT", "1883")),
        "ws_port": 8083,
        "console": "http://%s:18083" % host,
        "user": os.getenv("MQTT_USER", "center"),
        "pass": os.getenv("MQTT_PASS", "Center@2026"),
        "up_topic": "hydro/kunes/{站码}/data",
        "down_topic": "hydro/kunes/{站码}/cmd",
        "local": local,
        "console_hint": "" if local else "腾讯云防火墙需放行 18083 才能打开；不放行时仅服务器内部可访问",
    })


@app.route("/api/broker/status")
@login_required
def api_broker_status():
    import socket
    row = query("""select
                     (select count(*) from hydro.production where ts > now() - interval '24 hours') rows24,
                     (select count(*) from hydro.reject_log where received_at > now() - interval '24 hours') drop24""", one=True)
    hb = None
    try:
        r2 = query("select max(ts) hb from hydro.bridge_heartbeat", one=True)
        hb = r2["hb"] if r2 else None
    except Exception:
        hb = None
    broker_ok = False
    try:
        s = socket.create_connection((os.getenv("MQTT_HOST", "127.0.0.1"), int(os.getenv("MQTT_PORT", "1883"))), timeout=1.5)
        s.close()
        broker_ok = True
    except Exception:
        broker_ok = False
    ingest_ok = bool(hb) and (datetime.now(CST) - hb).total_seconds() < 120
    return jsonify({
        "broker": broker_ok,
        "ingest_online": ingest_ok,
        "today_rows": row["rows24"],
        "today_drop": row["drop24"],
        "mqtt_host": os.getenv("MQTT_HOST", "127.0.0.1"),
    })


@app.route("/alarms")
@login_required
def alarms_page():
    return render_template("alarms.html", page="alarms")


@app.route("/api/alarms")
@login_required
def api_alarms():
    hours = min(int(request.args.get("hours", 24)), 720)
    rows = query("""select a.id, a.station, d.name, a.element, e.name as element_name, e.unit,
                           a.ts, a.level, a.value, a.message
                    from hydro.alarm a
                    join hydro.device d on d.station=a.station
                    join hydro.element e on e.code=a.element
                    where a.ts > now() - (%s || ' hours')::interval
                    order by a.ts desc, a.level desc limit 300""", (hours,))
    stat_rows = query("""select level, count(*) c from hydro.alarm
                         where ts > now() - (%s || ' hours')::interval
                         group by level order by level""", (hours,))
    stats = {1: 0, 2: 0, 3: 0, 4: 0}
    for r in stat_rows:
        stats[r["level"]] = r["c"]
    return jsonify({
        "items": [{
            "id": r["id"], "station": r["station"], "name": r["name"],
            "element": r["element"], "element_name": r["element_name"], "unit": r["unit"] or "",
            "ts": r["ts"].strftime("%m-%d %H:%M:%S"), "level": r["level"],
            "value": round(float(r["value"]), 3) if r["value"] is not None else None,
            "message": r["message"] or "",
        } for r in rows],
        "stats": stats,
    })


@app.route("/api/alarm/rules", methods=["GET", "POST"])
@login_required
def api_alarm_rules():
    if request.method == "GET":
        rows = query("""select r.id, r.element, e.name as element_name, e.unit, r.level, r.op, r.threshold, r.enabled
                        from hydro.alarm_rule r join hydro.element e on e.code=r.element
                        order by r.element, r.level""")
        return jsonify([{
            "id": r["id"], "element": r["element"], "element_name": r["element_name"],
            "unit": r["unit"] or "", "level": r["level"], "op": r["op"],
            "threshold": float(r["threshold"]), "enabled": r["enabled"],
        } for r in rows])
    if session.get("role") not in ("admin", "operator"):
        return jsonify({"ok": False, "error": "需要操作员或管理员权限"}), 403
    body = request.get_json(force=True) or {}
    items = body.get("rules") or []
    n = 0
    for it in items:
        rid = it.get("id")
        th = it.get("threshold")
        if rid is None or th is None:
            continue
        execute("update hydro.alarm_rule set threshold=%s, enabled=%s where id=%s",
                (float(th), bool(it.get("enabled", True)), rid))
        n += 1
    return jsonify({"ok": True, "updated": n})


@app.route("/api/station/<code>")
@login_required
def api_station(code):
    d = query("""select * from hydro.device where station=%s""", (code.upper(),), one=True)
    if not d:
        return jsonify({"ok": False, "error": "测站不存在"}), 404
    vals = query("""select distinct on (element) element, value, ts from hydro.production
                    where station=%s order by element, ts desc""", (d["station"],))
    alarms = query("""select ts, element, level, value from hydro.alarm
                      where station=%s order by ts desc limit 10""", (d["station"],))
    return jsonify({
        "ok": True,
        "station": d["station"], "name": d["name"], "type": d["dev_type"],
        "sub_type": d["sub_type"] or "", "subbasin": d["subbasin"] or "",
        "lon": float(d["lon"]) if d["lon"] is not None else None,
        "lat": float(d["lat"]) if d["lat"] is not None else None,
        "elev": float(d["elev_m"]) if d["elev_m"] is not None else None,
        "instruments": d["instruments"] or "-",
        "install_date": d["install_date"].strftime("%Y-%m-%d") if d["install_date"] else "-",
        "selection": d.get("selection") or "-",
        "comm": d.get("comm") or "-",
        "status": d["status"],
        "last_seen": d["last_seen"].strftime("%Y-%m-%d %H:%M") if d["last_seen"] else "-",
        "values": [{"element": v["element"], "value": round(float(v["value"]), 3),
                    "ts": v["ts"].strftime("%m-%d %H:%M")} for v in vals],
        "alarms": [{"ts": a["ts"].strftime("%m-%d %H:%M"), "element": a["element"],
                    "level": a["level"], "value": round(float(a["value"]), 3) if a["value"] is not None else None}
                   for a in alarms],
    })


@app.route("/api/stations/<code>", methods=["DELETE"])
@login_required
def api_station_delete(code):
    """删除测站及其观测数据（仅管理员）"""
    if session.get("role") != "admin":
        return jsonify({"ok": False, "error": "仅管理员可删除"}), 403
    code = code.upper()
    if not query("select 1 from hydro.device where station=%s", (code,), one=True):
        return jsonify({"ok": False, "error": "测站不存在"}), 404
    with get_db().cursor() as cur:
        cur.execute("delete from hydro.alarm where station=%s", (code,))
        cur.execute("delete from hydro.production where station=%s", (code,))
        cur.execute("delete from hydro.raw_message where station=%s", (code,))
        cur.execute("delete from hydro.reject_log where station=%s", (code,))
        cur.execute("delete from hydro.device where station=%s", (code,))
    return jsonify({"ok": True})


@app.route("/api/users/<username>", methods=["DELETE"])
@login_required
def api_user_delete(username):
    if session.get("role") != "admin":
        return jsonify({"ok": False, "error": "仅管理员可删除"}), 403
    if username == session.get("user"):
        return jsonify({"ok": False, "error": "不能删除当前登录账号"}), 400
    if not query("select 1 from hydro.app_user where username=%s", (username,), one=True):
        return jsonify({"ok": False, "error": "用户不存在"}), 404
    execute("delete from hydro.app_user where username=%s", (username,))
    return jsonify({"ok": True})


@app.route("/api/mqtt/pause", methods=["POST"])
@login_required
def api_mqtt_pause():
    """断点续传演示：让模拟器暂停上报 N 秒（缓存），恢复后补传"""
    if session.get("role") not in ("admin", "operator"):
        return jsonify({"ok": False, "error": "仅管理员/操作员可操作"}), 403
    body = request.get_json(silent=True) or {}
    sec = int(body.get("seconds") or 30)
    sec = max(5, min(600, sec))
    execute("""update hydro.sim_control
               set paused_until = now() + (%s || ' seconds')::interval, buffered = 0, updated_at = now()
               where id = 1""", (sec,))
    return jsonify({"ok": True, "seconds": sec})


@app.route("/api/mqtt/retransmit")
@login_required
def api_mqtt_retransmit():
    row = query("select paused_until, buffered, updated_at from hydro.sim_control where id=1", one=True) or {}
    paused_until = row.get("paused_until")
    paused = bool(paused_until) and paused_until > datetime.now(CST)
    logs = query("""select ts, buffered, flushed, note from hydro.retransmit_log
                    order by id desc limit 10""")
    return jsonify({
        "paused": paused,
        "paused_until": paused_until.strftime("%H:%M:%S") if paused_until else "-",
        "buffered": int(row.get("buffered") or 0),
        "logs": [{"ts": l["ts"].strftime("%m-%d %H:%M:%S"), "buffered": int(l["buffered"]),
                  "flushed": int(l["flushed"]), "note": l["note"] or ""} for l in logs],
    })


@app.route("/api/schema")
@login_required
def api_schema():
    """数据库表结构（供网页展示）"""
    tabs = query("""select table_name from information_schema.tables
                    where table_schema='hydro' and table_type='BASE TABLE' order by table_name""")
    out = []
    for t in tabs:
        name = t["table_name"]
        cols = query("""select column_name, data_type, character_maximum_length, is_nullable, column_default
                        from information_schema.columns
                        where table_schema='hydro' and table_name=%s order by ordinal_position""", (name,))
        cnt = query("select count(*) c from hydro.%s" % name, one=True)["c"]
        out.append({"table": name, "rows": int(cnt), "columns": [
            {"name": c["column_name"], "type": c["data_type"] +
             (("(%s)" % c["character_maximum_length"]) if c["character_maximum_length"] else ""),
             "nullable": c["is_nullable"], "default": c["column_default"] or ""} for c in cols]})
    rels = [
        ("device", "station", "production", "station"),
        ("device", "station", "raw_message", "station"),
        ("device", "station", "alarm", "station"),
        ("device", "station", "reject_log", "station"),
        ("element", "code", "production", "element"),
        ("element", "code", "alarm", "element"),
        ("element", "code", "alarm_rule", "element"),
        ("production", "id", "—", "—"),
    ]
    return jsonify({"tables": out, "relations": rels})


@app.route("/api/quality/summary")
@login_required
def api_quality_summary():
    q = query("""select
        count(*) total,
        count(*) filter (where quality = 1) ok,
        count(*) filter (where quality = 2) suspect,
        count(*) filter (where quality = 3) missing
        from hydro.production where ts > now() - interval '24 hours'""", one=True)
    bad = query("""select station, element, value, quality, ts from hydro.production
                   where quality <> 1 and ts > now() - interval '7 days'
                   order by ts desc limit 20""")
    offline = query("""select station, name, last_seen from hydro.device
                       where not registered = false
                         and (last_seen is null or last_seen < now() - interval '1 hour')
                       order by station""")
    return jsonify({
        "total": int(q["total"]), "ok": int(q["ok"]), "suspect": int(q["suspect"]), "missing": int(q["missing"]),
        "bad": [{"station": b["station"], "element": b["element"], "value": round(float(b["value"]), 3),
                 "quality": int(b["quality"]), "ts": b["ts"].strftime("%m-%d %H:%M")} for b in bad],
        "offline": [{"station": o["station"], "name": o["name"],
                     "last_seen": o["last_seen"].strftime("%m-%d %H:%M") if o["last_seen"] else "-"} for o in offline],
    })


@app.route("/api/alarms/trend")
@login_required
def api_alarms_trend():
    days = max(1, min(30, int(request.args.get("days", 7))))
    rows = query("""select to_char(ts, 'MM-DD') d, level, count(*) n from hydro.alarm
                    where ts > now() - (%s || ' days')::interval group by 1,2 order by 1""", (days,))
    series = {"1": [], "2": [], "3": [], "4": []}
    seen = []
    for r in rows:
        if r["d"] not in seen:
            seen.append(r["d"])
    seen.sort()
    for d in seen:
        for lv in ("1", "2", "3", "4"):
            n = sum(int(r["n"]) for r in rows if r["d"] == d and str(r["level"]) == lv)
            series[lv].append([d, n])
    return jsonify({"days": days, "series": series})


@app.route("/api/map/bounds")
@login_required
def api_map_bounds():
    with open(os.path.join(BASE, "static", "map", "bounds.json"), encoding="utf-8") as f:
        return jsonify(json.load(f))


@app.route("/api/amap_key")
@login_required
def api_amap_key():
    return jsonify({"key": os.getenv("AMAP_KEY", "")})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")), debug=False)
