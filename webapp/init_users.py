# -*- coding: utf-8 -*-
"""初始化 Web 用户，并把历史 measurement 数据回填到 production（仅已注册测站）"""
import hashlib
import os
import secrets

import psycopg2


def hash_pwd(password, salt=None):
    salt = salt or secrets.token_hex(8)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120000)
    return "pbkdf2$%s$%s" % (salt, dk.hex())


DSN = os.getenv("PG_DSN") or "host=%s port=%s dbname=%s user=%s password=%s" % (
    os.getenv("PGHOST", "127.0.0.1"), os.getenv("PGPORT", "5432"),
    os.getenv("PGDATABASE", "hydro"), os.getenv("PGUSER", "postgres"),
    os.getenv("PGPASSWORD", "Postgres@2026"))
conn = psycopg2.connect(DSN)
conn.autocommit = True
cur = conn.cursor()

users = [
    ("admin", "系统管理员", "admin123", "admin"),
    ("operator", "值班员", "op123456", "operator"),
    ("viewer", "查看用户", "view123456", "viewer"),
]
for u, d, p, r in users:
    cur.execute("""insert into hydro.app_user (username, display_name, password_hash, role)
                   values (%s,%s,%s,%s) on conflict (username) do nothing""", (u, d, hash_pwd(p), r))
cur.execute("select username, role from hydro.app_user order by id")
print("users:", cur.fetchall())

# 回填：只回填已注册且不在生产表中的历史数据
cur.execute("""
insert into hydro.production (station, ts, element, value, quality)
select m.station, m.ts, m.element, m.value, m.quality
from hydro.measurement m
join hydro.device d on d.station = m.station and d.registered
on conflict (station, element, ts) do nothing
""")
print("backfilled:", cur.rowcount)
cur.execute("select count(*) from hydro.production")
print("production rows:", cur.fetchone()[0])
conn.close()
