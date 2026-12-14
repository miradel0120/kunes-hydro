# -*- coding: utf-8 -*-
"""寤哄簱鑴氭湰锛氱瓑寰?PostgreSQL銆佷緷娆℃墽琛?01—04 鍙?SQL锛屽彲閲嶅椾笂鎵ц"""
import os
import sys
import time

import psycopg2

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ("01_schema.sql", "02_devices.sql", "03_app.sql", "04_web2.sql", "05_views.sql", "06_heartbeat.sql", "07_extra.sql", "08_delete_grant.sql")
DSN = os.getenv("PG_DSN", "")
PARAMS = dict(
    host=os.getenv("PGHOST", "127.0.0.1"),
    port=int(os.getenv("PGPORT", "5432")),
    dbname=os.getenv("PGDATABASE", "hydro"),
    user=os.getenv("PGUSER", "postgres"),
    password=os.getenv("PGPASSWORD", "Postgres@2026"),
)


def wait(timeout=180):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            (psycopg2.connect(DSN) if DSN else psycopg2.connect(**PARAMS)).close()
            return True
        except Exception:
            time.sleep(3)
    return False


def main():
    if not wait():
        print("postgres not ready")
        sys.exit(1)
    conn = psycopg2.connect(DSN) if DSN else psycopg2.connect(**PARAMS)
    conn.autocommit = True
    cur = conn.cursor()

    # 已建过库就不再重建表（01_schema.sql 开头有 DROP，重复执行会清空数据）
    cur.execute("select to_regclass('hydro.device') is not null as ok")
    exists = cur.fetchone()[0]
    files = ("05_views.sql", "06_heartbeat.sql", "07_extra.sql", "08_delete_grant.sql") if exists else FILES
    if exists:
        print("schema exists, 只更新视图与心跳表（不重建）")

    for fn in files:
        path = os.path.join(HERE, fn)
        if not os.path.exists(path):
            continue
        sql = open(path, encoding="utf-8").read()
        print("running", fn, len(sql), "bytes")
        try:
            cur.execute(sql)
        except Exception as e:
            print("  skip/failed:", fn, str(e)[:120])
            conn.rollback()
    cur.execute("select count(*) from hydro.device")
    print("devices:", cur.fetchone()[0])
    cur.execute("select count(*) from hydro.element")
    print("elements:", cur.fetchone()[0])


if __name__ == "__main__":
    main()
