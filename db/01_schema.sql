-- ============================================================
-- 巩乃斯河上游流域水文自动测报系统  ——  数据库结构
-- PostgreSQL 16，mode: docker
-- ============================================================
CREATE SCHEMA IF NOT EXISTS hydro;
SET search_path TO hydro, public;

-- ---------- 1. 设备（测站）注册表 ----------
DROP TABLE IF EXISTS hydro.measurement CASCADE;
DROP TABLE IF EXISTS hydro.raw_message CASCADE;
DROP TABLE IF EXISTS hydro.alarm CASCADE;
DROP TABLE IF EXISTS hydro.device CASCADE;
DROP TABLE IF EXISTS hydro.element CASCADE;

CREATE TABLE hydro.device (
    station     varchar(8)  PRIMARY KEY,              -- 站码：R01 / F01 / G01 / C01 / W01 / Q01 / M01
    name        varchar(64) NOT NULL,                 -- 站名
    dev_type    varchar(16) NOT NULL,                 -- rain / flow / level / quality / met
    sub_type    varchar(32),                          -- 支流入口站 / 干流站 / 干流控制站 ...
    subbasin    varchar(8),                           -- 所在子流域 S01—S10
    lon         numeric(9,5),
    lat         numeric(9,5),
    elev_m      numeric(7,1),
    topic       varchar(64) NOT NULL,                 -- 数据上报主题
    registered  boolean NOT NULL DEFAULT true,        -- 是否完成注册
    status      varchar(10) NOT NULL DEFAULT 'offline',
    last_seen   timestamptz,
    created_at  timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT device_type_chk CHECK (dev_type IN ('rain','flow','level','quality','met'))
);
COMMENT ON TABLE  hydro.device IS '测站设备档案（设备注册表）';
COMMENT ON COLUMN hydro.device.registered IS 'true=已注册；false=收到报文但未登记，待人工确认';

-- ---------- 2. 要素字典 ----------
CREATE TABLE hydro.element (
    code     varchar(16) PRIMARY KEY,                 -- level / flow / rain_accum ...
    name     varchar(32) NOT NULL,
    unit     varchar(16),
    dev_type varchar(16),
    min_val  double precision,                        -- 合理性下限
    max_val  double precision                         -- 合理性上限
);
COMMENT ON TABLE hydro.element IS '监测要素字典与合理值范围（用于质控）';

INSERT INTO hydro.element (code, name, unit, dev_type, min_val, max_val) VALUES
 ('level',          '水位',           'm',      'flow',    0,    20),
 ('flow',           '流量',           'm³/s',   'flow',    0,  5000),
 ('velocity',       '流速',           'm/s',    'flow',    0,    15),
 ('water_temp',     '水温',           '℃',      'level',  -5,    40),
 ('rain_accum',     '累计雨量',       'mm',     'rain',    0,   300),
 ('rain_intensity', '降水强度',       'mm/min', 'rain',    0,     5),
 ('ph',             'pH',             '—',      'quality', 0,    14),
 ('do',             '溶解氧',         'mg/L',   'quality', 0,    20),
 ('nh3n',           '氨氮',           'mg/L',   'quality', 0,    50),
 ('codmn',          '高锰酸盐指数',   'mg/L',   'quality', 0,   100),
 ('turbidity',      '浊度',           'NTU',    'quality', 0,  1000),
 ('temp',           '气温',           '℃',      'met',   -45,    45),
 ('humidity',       '相对湿度',       '%',      'met',     0,   100),
 ('wind_speed',     '风速',           'm/s',    'met',     0,    40),
 ('radiation',      '太阳辐射',       'W/m²',   'met',     0,  1400),
 ('evaporation',    '蒸发量',         'mm',     'met',     0,    50),
 ('battery',        '电池电压',       'V',      NULL,    8,    15),
 ('signal',         '信号强度',       'CSQ',    NULL,    0,    31);

-- ---------- 3. 原始报文表 ----------
CREATE TABLE hydro.raw_message (
    id          bigserial PRIMARY KEY,
    station     varchar(8) REFERENCES hydro.device(station),
    topic       varchar(128) NOT NULL,
    qos         smallint,
    seq         bigint,
    msg_time    timestamptz,
    payload     jsonb NOT NULL,
    received_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX raw_message_station_idx ON hydro.raw_message (station, received_at DESC);
ALTER TABLE hydro.raw_message ADD CONSTRAINT raw_message_station_seq_uk UNIQUE (station, seq);
COMMENT ON TABLE hydro.raw_message IS 'MQTT 原始报文（原样留存，便于追溯与重放）';

-- ---------- 4. 要素观测表（长表） ----------
CREATE TABLE hydro.measurement (
    id          bigserial PRIMARY KEY,
    station     varchar(8)  NOT NULL REFERENCES hydro.device(station),
    ts          timestamptz NOT NULL,
    element     varchar(16) NOT NULL REFERENCES hydro.element(code),
    value       double precision,
    quality     smallint NOT NULL DEFAULT 1,          -- 1 正常 2 可疑 3 缺失
    raw_id      bigint REFERENCES hydro.raw_message(id),
    created_at  timestamptz NOT NULL DEFAULT now(),
    UNIQUE (station, element, ts)
);
CREATE INDEX measurement_station_ts_idx ON hydro.measurement (station, ts DESC);
CREATE INDEX measurement_element_ts_idx ON hydro.measurement (element, ts DESC);
COMMENT ON TABLE hydro.measurement IS '要素观测长表：一行一个要素值，便于按站/要素/时间查询';

-- ---------- 5. 告警表 ----------
CREATE TABLE hydro.alarm (
    id         bigserial PRIMARY KEY,
    station    varchar(8) REFERENCES hydro.device(station),
    element    varchar(16) REFERENCES hydro.element(code),
    ts         timestamptz NOT NULL,
    level      smallint NOT NULL,                     -- 1 蓝 2 黄 3 橙 4 红
    value      double precision,
    message    text,
    created_at timestamptz NOT NULL DEFAULT now()
);

-- ---------- 6. 视图 ----------
CREATE OR REPLACE VIEW hydro.v_latest AS
SELECT DISTINCT ON (m.station, m.element)
       m.station, d.name, d.dev_type, m.element, e.name AS element_name,
       m.value, e.unit, m.ts
FROM hydro.production m
JOIN hydro.device  d ON d.station = m.station
JOIN hydro.element e ON e.code    = m.element
ORDER BY m.station, m.element, m.ts DESC;

CREATE OR REPLACE VIEW hydro.v_recent AS
SELECT m.id, m.station, d.name, m.element, e.name AS element_name,
       m.value, e.unit, m.ts, m.quality
FROM hydro.production m
JOIN hydro.device  d ON d.station = m.station
JOIN hydro.element e ON e.code    = m.element
ORDER BY m.id DESC;

-- ---------- 7. 应用账号 ----------
DO $$
BEGIN
   IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'hydro_app') THEN
      CREATE ROLE hydro_app LOGIN PASSWORD 'Hydro@2026';
   END IF;
END $$;
GRANT USAGE ON SCHEMA hydro TO hydro_app;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA hydro TO hydro_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA hydro TO hydro_app;
GRANT SELECT ON hydro.v_latest, hydro.v_recent TO hydro_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA hydro GRANT SELECT, INSERT, UPDATE ON TABLES TO hydro_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA hydro GRANT USAGE, SELECT ON SEQUENCES TO hydro_app;
