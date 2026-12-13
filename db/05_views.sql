-- 05_views.sql：在 production 之上重建视图（可重复执行）
CREATE OR REPLACE VIEW hydro.v_latest AS
SELECT DISTINCT ON (m.station, m.element)
       m.station, d.name, d.dev_type, d.sub_type, m.element, e.name AS element_name,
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

GRANT SELECT ON hydro.v_latest, hydro.v_recent TO hydro_app;
