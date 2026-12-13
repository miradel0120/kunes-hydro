-- ============================================================
-- Web 应用扩展：用户、生产表、丢弃记录
-- ============================================================
SET search_path TO hydro, public;

CREATE TABLE IF NOT EXISTS hydro.app_user (
    id            serial PRIMARY KEY,
    username      varchar(32) UNIQUE NOT NULL,
    display_name  varchar(64),
    password_hash text NOT NULL,
    role          varchar(16) NOT NULL DEFAULT 'viewer',   -- admin / operator / viewer
    created_at    timestamptz NOT NULL DEFAULT now(),
    last_login    timestamptz
);
COMMENT ON TABLE hydro.app_user IS 'Web 用户表';

ALTER TABLE hydro.device ADD COLUMN IF NOT EXISTS created_by varchar(32);
ALTER TABLE hydro.device ADD COLUMN IF NOT EXISTS remark text;
ALTER TABLE hydro.device ADD COLUMN IF NOT EXISTS registered_at timestamptz;

-- 生产表：只接收“已注册测站”的数据，前端只读这张表
CREATE TABLE IF NOT EXISTS hydro.production (
    id         bigserial PRIMARY KEY,
    station    varchar(8) NOT NULL REFERENCES hydro.device(station),
    ts         timestamptz NOT NULL,
    element    varchar(16) NOT NULL REFERENCES hydro.element(code),
    value      double precision,
    quality    smallint NOT NULL DEFAULT 1,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT production_uniq UNIQUE (station, element, ts)
);
CREATE INDEX IF NOT EXISTS production_station_ts_idx ON hydro.production (station, ts DESC);
CREATE INDEX IF NOT EXISTS production_element_ts_idx ON hydro.production (element, ts DESC);
COMMENT ON TABLE hydro.production IS '生产表：仅存已注册测站的观测数据';

-- 丢弃记录：未注册站点的报文在此留痕，不进入生产表
CREATE TABLE IF NOT EXISTS hydro.reject_log (
    id          bigserial PRIMARY KEY,
    station     varchar(32),
    topic       varchar(128),
    payload     jsonb,
    reason      varchar(64),
    received_at timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE hydro.reject_log IS '未注册站点报文丢弃记录（仅留痕，不展示）';

GRANT SELECT, INSERT, UPDATE, DELETE ON hydro.app_user, hydro.production, hydro.reject_log TO hydro_app;
GRANT USAGE, SELECT ON SEQUENCE hydro.app_user_id_seq, hydro.production_id_seq, hydro.reject_log_id_seq TO hydro_app;
GRANT SELECT ON hydro.device, hydro.element TO hydro_app;
