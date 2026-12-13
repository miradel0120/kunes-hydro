# -*- coding: utf-8 -*-
"""MQTT → PostgreSQL 入库（注册制）：未注册测站的报文一律丢弃，只把已注册测站的数据写入生产表 hydro.production"""
import json
import os
import threading
import time
from datetime import datetime, timedelta, timezone

import paho.mqtt.client as mqtt
import psycopg2

MQTT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "center")
MQTT_PASS = os.getenv("MQTT_PASS", "Center@2026")
TOPIC = os.getenv("MQTT_TOPIC", "hydro/kunes/+/data")
PG_DSN = os.getenv("PG_DSN", "host=127.0.0.1 port=5432 dbname=hydro user=hydro_app password=Hydro@2026")

CST = timezone(timedelta(hours=8))
ELEMENT_BY_TYPE = {
    "rain": ["rain_accum", "rain_intensity"],
    "flow": ["level", "velocity", "flow", "water_temp"],
    "level": ["level", "water_temp"],
    "quality": ["ph", "do", "nh3n", "codmn", "turbidity"],
    "met": ["temp", "humidity", "wind_speed", "radiation", "evaporation"],
}
REQUIRED = ["ver", "station", "type", "time", "seq", "data"]


def parse_time(s):
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=CST)
        except ValueError:
            pass
    raise ValueError("bad time: %s" % s)


class Store:
    def __init__(self, dsn):
        self.conn = psycopg2.connect(dsn)
        self.conn.autocommit = True
        self.ranges = {}
        self.devices = {}
        self.rules = {}
        self.load()

    def load(self):
        with self.conn.cursor() as cur:
            cur.execute("select code, min_val, max_val from hydro.element")
            self.ranges = {c: (lo, hi) for c, lo, hi in cur.fetchall()}
            cur.execute("select station, registered from hydro.device")
            self.devices = dict(cur.fetchall())
            cur.execute("select element, level, op, threshold from hydro.alarm_rule where enabled order by element, level")
            self.rules = {}
            for el, lv, op, th in cur.fetchall():
                self.rules.setdefault(el, []).append((lv, op, float(th)))
        print("[cache] devices=%d (registered=%d)" % (len(self.devices), sum(1 for v in self.devices.values() if v)), flush=True)

    def reject(self, station, topic, payload, reason):
        with self.conn.cursor() as cur:
            cur.execute("""insert into hydro.reject_log (station, topic, payload, reason)
                           values (%s,%s,%s,%s)""", (station, topic, json.dumps(payload, ensure_ascii=False), reason))

    def store(self, station, topic, qos, payload):
        ts = parse_time(payload["time"])
        seq = payload.get("seq")
        data = payload.get("data") or {}
        with self.conn.cursor() as cur:
            cur.execute("""insert into hydro.raw_message (station, topic, qos, seq, msg_time, payload)
                           values (%s,%s,%s,%s,%s,%s) on conflict (station, seq) do nothing returning id""",
                        (station, topic, qos, seq, ts, json.dumps(payload, ensure_ascii=False)))
            row = cur.fetchone()
            if row is None:
                return 0
            raw_id = row[0]
            cur.execute("update hydro.device set status='online', last_seen=now() where station=%s", (station,))
            n = 0
            for el in ELEMENT_BY_TYPE.get(payload.get("type"), []) + ["battery", "signal"]:
                if el not in data:
                    continue
                try:
                    val = float(data[el])
                except (TypeError, ValueError):
                    continue
                lo, hi = self.ranges.get(el, (None, None))
                q = 2 if (lo is not None and (val < lo or val > hi)) else 1
                cur.execute("""insert into hydro.production (station, ts, element, value, quality)
                               values (%s,%s,%s,%s,%s) on conflict (station, element, ts) do nothing""",
                            (station, ts, el, val, q))
                n += cur.rowcount
                if el in self.rules:
                    level = 0
                    for lv, op, th in self.rules[el]:
                        if (op == "gt" and val > th) or (op == "lt" and val < th):
                            level = max(level, lv)
                    if level:
                        cur.execute("""select level, ts from hydro.alarm
                                       where station=%s and element=%s order by ts desc limit 1""",
                                    (station, el))
                        last = cur.fetchone()
                        # 同一站同一要素 15 min 内只记一条（避免阈值抖动刷屏；级别升级也合并）
                        if last and (ts - last[1]).total_seconds() < 900:
                            pass
                        else:
                            cur.execute("""insert into hydro.alarm (station, element, ts, level, value, message)
                                           values (%s,%s,%s,%s,%s,%s)""",
                                        (station, el, ts, level, val,
                                         "%s 站 %s 触发 %d 级预警" % (station, el, level)))
            return n

    def close(self):
        self.conn.close()


def heartbeat(store):
    while True:
        try:
            with store.conn.cursor() as cur:
                cur.execute("insert into hydro.bridge_heartbeat (note) values ('ingest')")
        except Exception:
            try:
                store.conn.rollback()
            except Exception:
                pass
        time.sleep(20)


def main():
    store = Store(PG_DSN)
    threading.Thread(target=heartbeat, args=(store,), daemon=True).start()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="kunes-ingest")
    client.username_pw_set(MQTT_USER, MQTT_PASS)
    stats = {"msg": 0, "rows": 0, "drop": 0, "bad": 0}
    last_reload = time.time()

    def on_connect(c, u, flags, rc, props=None):
        print("[mqtt] connected rc=%s, subscribe %s" % (rc, TOPIC), flush=True)
        c.subscribe(TOPIC, qos=1)

    def on_message(c, u, msg):
        nonlocal last_reload
        stats["msg"] += 1
        if time.time() - last_reload > 30:      # 每 30 s 刷新一次注册表，新注册的站立即生效
            store.load(); last_reload = time.time()
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            miss = [k for k in REQUIRED if k not in payload]
            if miss:
                raise ValueError("missing: %s" % ",".join(miss))
            station = payload["station"]
            if not store.devices.get(station, False):
                store.reject(station, msg.topic, payload, "未注册测站，数据丢弃")
                stats["drop"] += 1
                print("[drop] %s 未注册，丢弃" % station, flush=True)
                return
            stats["rows"] += store.store(station, msg.topic, msg.qos, payload)
            if stats["msg"] % 20 == 0:
                print("[stat] msg=%d rows=%d drop=%d bad=%d" % (stats["msg"], stats["rows"], stats["drop"], stats["bad"]), flush=True)
        except Exception as e:
            stats["bad"] += 1
            print("[skip] %s" % e, flush=True)

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
    client.loop_forever()


if __name__ == "__main__":
    main()
