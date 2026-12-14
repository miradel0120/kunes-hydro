# -*- coding: utf-8 -*-
"""演示数据源：按“时间的函数”生成各站观测，定时上报。
默认启动不补历史（BACKFILL_DAYS=0），只上报当前时刻的数据；需要补历史可设环境变量 BACKFILL_DAYS。"""
import json
import math
import os
import time
from datetime import datetime, timedelta, timezone

import paho.mqtt.client as mqtt
import psycopg2
from psycopg2.extras import execute_values

CST = timezone(timedelta(hours=8))
MQTT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "center")
MQTT_PASS = os.getenv("MQTT_PASS", "Center@2026")
PG_DSN = os.getenv("PG_DSN", "host=127.0.0.1 port=5432 dbname=hydro user=hydro_app password=Hydro@2026")
INTERVAL = int(os.getenv("INTERVAL", "30"))
BACKFILL_DAYS = int(os.getenv("BACKFILL_DAYS", "0"))   # 0 = 启动不补历史，只保留最新数据

RATIO = {"G05": 0.21, "G04": 0.24, "G03": 0.36, "G02": 0.38, "G01": 0.51, "C01": 1.00}


def hydrograph(ts):
    """全流域流量过程：以 12 h 为周期的双峰洪水，基流 300、峰值 420"""
    hours = (ts.hour + ts.minute / 60.0) % 12
    return 300 + 120 * (0.5 + 0.5 * math.sin(2 * math.pi * (hours - 3) / 12))


def build(dev_type, ts, station):
    base = hydrograph(ts)
    if dev_type == "flow":
        ratio = RATIO.get(station)
        if ratio is None:                                   # 支流入口站
            ratio = 0.05 + (sum(ord(c) for c in station) % 7) * 0.01
        return {"level": round(2.05 + 0.75 * (base - 300) / 120, 3),
                "velocity": round(0.35 + 0.25 * ratio, 3),
                "flow": round(base * ratio, 1),
                "water_temp": round(4.0 + 0.4 * math.sin(ts.hour / 3.0), 1)}
    if dev_type == "level":
        return {"level": round(2.05 + 0.75 * (base - 300) / 120, 3),
                "water_temp": round(3.9 + 0.4 * math.sin(ts.hour / 3.0), 1)}
    if dev_type == "rain":
        # 与流量过程同相位：涨水段下雨
        wet = (base - 300) / 120
        k = 0.55 + (sum(ord(c) for c in station) % 8) * 0.11   # 各站雨量差异 0.55~1.32
        return {"rain_accum": round(max(0.0, (2 + 10 * wet) * k), 1),
                "rain_intensity": round(max(0.0, (0.1 + 0.9 * wet) * k), 2)}
    if dev_type == "quality":
        return {"ph": round(7.6 + 0.2 * math.sin(ts.hour / 4.0), 2),
                "do": round(9.2 + 0.4 * math.sin(ts.hour / 5.0), 2),
                "nh3n": round(0.28 + 0.05 * math.sin(ts.hour / 6.0), 3),
                "codmn": round(2.0 + 0.2 * math.sin(ts.hour / 7.0), 2),
                "turbidity": round(18 + 4 * math.sin(ts.hour / 3.0), 1)}
    if dev_type == "met":
        return {"temp": round(-6 + 5 * math.sin((ts.hour - 6) / 24 * 2 * math.pi), 1),
                "humidity": round(60 + 6 * math.sin(ts.hour / 5.0), 1),
                "wind_speed": round(2.2 + 0.6 * math.sin(ts.hour / 2.0), 1),
                "radiation": round(max(0, 380 * math.sin(math.pi * (ts.hour - 6) / 12)), 1),
                "evaporation": round(0.2 + 0.08 * math.sin(ts.hour / 6.0), 2)}
    return {}


def load_devices(conn):
    cur = conn.cursor()
    cur.execute("select station, dev_type from hydro.device where registered order by station")
    rows = cur.fetchall()
    cur.close()
    return rows


def backfill(conn, devices):
    """把 [now - BACKFILL_DAYS, now] 里缺的点补齐（10 分钟一点，已存在的不动）"""
    now = datetime.now(CST).replace(second=0, microsecond=0)
    start = (now - timedelta(days=BACKFILL_DAYS)).replace(minute=(now.minute // 10) * 10)
    rows = []
    ts = start
    while ts <= now:
        for station, dev_type in devices:
            for el, val in build(dev_type, ts, station).items():
                rows.append((station, ts, el, val))
        ts += timedelta(minutes=10)
    cur = conn.cursor()
    execute_values(
        cur,
        """insert into hydro.production (station, ts, element, value, quality) values %s
           on conflict (station, element, ts) do nothing""",
        [(st, ts, el, val, 1) for st, ts, el, val in rows],
        page_size=2000,
    )
    n = cur.rowcount
    cur.close()
    return len(rows), n


def main():
    conn = psycopg2.connect(PG_DSN)
    conn.autocommit = True
    devices = load_devices(conn)
    print("[keepalive] %d devices" % len(devices), flush=True)

    tried, inserted = backfill(conn, devices)
    print("[keepalive] backfill tried %d rows, inserted %d" % (tried, inserted), flush=True)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="kunes-keepalive")
    client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.connect(MQTT_HOST, MQTT_PORT, 60)
    client.loop_start()

    seq = int(time.time()) % 100000
    i = 0
    buffered = []                 # 断网期间缓存待发的报文
    pause_until = None
    last_poll = 0.0

    def read_control():
        """读 sim_control：暂停到什么时候"""
        try:
            with conn.cursor() as cur:
                cur.execute("select paused_until from hydro.sim_control where id=1")
                row = cur.fetchone()
                return row[0] if row else None
        except Exception:
            return None

    def publish_all(items):
        for topic, payload in items:
            client.publish(topic, payload, qos=1)

    while True:
        ts = datetime.now(CST).replace(microsecond=0)
        now = time.time()
        if now - last_poll > 5:                 # 每 5 s 看一次控制表
            pause_until = read_control()
            last_poll = now
        paused = bool(pause_until) and pause_until > ts

        batch = []
        for station, dev_type in devices:
            data = build(dev_type, ts, station)
            if not data:
                continue
            seq += 1
            payload = {"ver": "1.0", "station": station, "type": dev_type,
                       "time": ts.strftime("%Y-%m-%d %H:%M:%S"), "seq": seq,
                       "data": data, "battery": 12.6, "signal": 22}
            batch.append(("hydro/kunes/%s/data" % station, json.dumps(payload, ensure_ascii=False)))

        if paused:
            # 模拟断网：只缓存不发
            buffered.extend(batch)
            try:
                with conn.cursor() as cur:
                    cur.execute("update hydro.sim_control set buffered=%s, updated_at=now() where id=1",
                                (len(buffered),))
            except Exception:
                pass
        else:
            if buffered:
                # 网络恢复：先把缓存的报文补发，再发当前批次
                publish_all(buffered)
                n = len(buffered)
                try:
                    with conn.cursor() as cur:
                        cur.execute("insert into hydro.retransmit_log (buffered, flushed, note) values (%s,%s,%s)",
                                    (n, n, "网络恢复，补传缓存报文"))
                        cur.execute("update hydro.sim_control set buffered=0, updated_at=now() where id=1")
                except Exception:
                    pass
                buffered = []
            publish_all(batch)

        i += 1
        if i % 20 == 0:
            print("[keepalive] %s ok buffered=%d" % (ts.strftime("%H:%M:%S"), len(buffered)), flush=True)
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
