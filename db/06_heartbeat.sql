-- 06_heartbeat.sql：入库程序心跳（Web 页面用来判断入库链路是否在线）
CREATE TABLE IF NOT EXISTS hydro.bridge_heartbeat (
    id   bigserial PRIMARY KEY,
    note text,
    ts   timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT, INSERT ON hydro.bridge_heartbeat TO hydro_app;
GRANT USAGE, SELECT ON SEQUENCE hydro.bridge_heartbeat_id_seq TO hydro_app;
