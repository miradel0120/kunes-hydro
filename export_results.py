# -*- coding: utf-8 -*-
"""从数据库导出查询结果，供《程序设计》文档使用"""
import csv
import io
import json
import subprocess

PSQL = ["docker", "exec", "kunes-pg", "psql", "-U", "postgres", "-d", "hydro", "--csv", "-c"]


def q(sql):
    out = subprocess.run(PSQL + [sql], capture_output=True, text=True, encoding="utf-8").stdout
    return list(csv.DictReader(io.StringIO(out)))


recent = q("select id, station, element, element_name, value, unit, ts, quality from hydro.v_recent limit 20;")
stats = q("""select (select count(*) from hydro.device) devices,
                    (select count(*) from hydro.raw_message) raw,
                    (select count(*) from hydro.production) meas,
                    (select count(distinct station) from hydro.production) stations,
                    (select count(distinct element) from hydro.production) elements,
                    (select min(ts) from hydro.production) tmin,
                    (select max(ts) from hydro.production) tmax;""")[0]
per_station = q("""select station, count(*) rows, min(ts) first_ts, max(ts) last_ts
                   from hydro.production group by station order by station;""")

data = {
    "recent": [
        {
            "id": int(r["id"]),
            "station": r["station"],
            "element": r.get("element_name") or r["element"],
            "value": round(float(r["value"]), 3),
            "unit": r["unit"],
            "ts": r["ts"][:19],
            "quality": int(r["quality"]),
        }
        for r in recent
    ],
    "stations": int(stats["stations"]),
    "elements": int(stats["elements"]),
    "tmin": stats["tmin"][:19],
    "tmax": stats["tmax"][:19],
    "counts": {
        "devices": int(stats["devices"]),
        "raw": int(stats["raw"]),
        "meas": int(stats["meas"]),
    },
    "per_station": [
        {"station": r["station"], "rows": int(r["rows"])} for r in per_station
    ],
}
json.dump(data, open(r"work\kunes_iot\results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("results.json written:", data["counts"], "stations", data["stations"])
