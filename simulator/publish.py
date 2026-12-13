# -*- coding: utf-8 -*-
"""模拟测站上报：按统一报文格式向 MQTT 发布数据（用于联调与演示）"""
import argparse
import json
import random
import time
from datetime import datetime, timedelta, timezone

import paho.mqtt.client as mqtt

CST = timezone(timedelta(hours=8))
HOST = "127.0.0.1"
PORT = 1883
USER = "center"
PWD = "Center@2026"

# 各站的基础值（贴近实际量级）
BASE = {
    "R01": ("rain", {"rain_accum": 12.4, "rain_intensity": 0.8}),
    "R02": ("rain", {"rain_accum": 8.1, "rain_intensity": 0.4}),
    "R05": ("rain", {"rain_accum": 25.6, "rain_intensity": 1.6}),
    "R09": ("rain", {"rain_accum": 3.2, "rain_intensity": 0.2}),
    "F01": ("flow", {"level": 2.13, "velocity": 0.35, "flow": 41.2, "water_temp": 3.8}),
    "F10": ("flow", {"level": 2.50, "velocity": 0.41, "flow": 62.5, "water_temp": 4.1}),
    "G01": ("flow", {"level": 2.347, "velocity": 0.42, "flow": 98.6, "water_temp": 4.2}),
    "G03": ("flow", {"level": 2.472, "velocity": 0.46, "flow": 120.4, "water_temp": 4.0}),
    "C01": ("flow", {"level": 2.114, "velocity": 0.55, "flow": 412.8, "water_temp": 4.1}),
    "W01": ("level", {"level": 2.179, "water_temp": 3.9}),
    "W02": ("level", {"level": 2.480, "water_temp": 4.0}),
    "Q01": ("quality", {"ph": 7.8, "do": 9.6, "nh3n": 0.32, "codmn": 2.1, "turbidity": 18}),
    "M01": ("met", {"temp": -6.2, "humidity": 62, "wind_speed": 2.4, "radiation": 35, "evaporation": 0.3}),
}


def payload_for(station, seq, ts):
    dev_type, data = BASE[station]
    d = {k: round(v * random.uniform(0.97, 1.03), 3) for k, v in data.items()}
    return {
        "ver": "1.0",
        "station": station,
        "type": dev_type,
        "time": ts.strftime("%Y-%m-%d %H:%M:%S"),
        "seq": seq,
        "data": d,
        "battery": round(random.uniform(12.2, 12.9), 2),
        "signal": random.randint(15, 28),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--interval", type=float, default=0.05)
    ap.add_argument("--stations", default=",".join(BASE.keys()))
    args = ap.parse_args()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="kunes-sim")
    client.username_pw_set(USER, PWD)
    client.connect(HOST, PORT, 60)
    client.loop_start()

    stations = [s.strip() for s in args.stations.split(",") if s.strip()]
    seq = int(time.time()) % 100000
    total = 0
    for r in range(args.rounds):
        ts = datetime.now(CST) - timedelta(minutes=(args.rounds - 1 - r) * 5)
        for st in stations:
            if st not in BASE:
                continue
            seq += 1
            p = payload_for(st, seq, ts)
            topic = "hydro/kunes/%s/data" % st
            client.publish(topic, json.dumps(p, ensure_ascii=False), qos=1)
            total += 1
            time.sleep(args.interval)
    time.sleep(1.0)
    client.loop_stop()
    client.disconnect()
    print("published", total, "messages")


if __name__ == "__main__":
    main()
