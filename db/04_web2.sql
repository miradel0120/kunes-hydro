-- ============================================================
-- 网站改进：仪器清单、安装日期、预警阈值与告警
-- ============================================================
SET search_path TO hydro, public;

ALTER TABLE hydro.device ADD COLUMN IF NOT EXISTS instruments text;
ALTER TABLE hydro.device ADD COLUMN IF NOT EXISTS install_date date;

-- 仪器清单按站类统一填（用户可在测站管理中修改）
UPDATE hydro.device SET instruments = CASE dev_type
    WHEN 'rain'    THEN '翻斗式雨量计 SL3-1（0.2 mm）、遥测终端 RTU、4G 模块、30 W 太阳能板 + 24 Ah 蓄电池、防雷组件'
    WHEN 'flow'    THEN '雷达水位计 26 GHz、ADCP 600 kHz 流速仪、遥测终端 RTU、4G/北斗双通道、100 W 太阳能板 + 65 Ah 蓄电池、水尺与断面标志'
    WHEN 'level'   THEN '雷达水位计 26 GHz、水温传感器、遥测终端 RTU、4G 模块、30 W 太阳能板 + 24 Ah 蓄电池'
    WHEN 'quality' THEN '多参数水质仪（pH/溶解氧/氨氮/高锰酸盐指数/浊度）、采样泵、遥测终端 RTU、4G 模块、市电供电'
    WHEN 'met'     THEN '自动气象站（气温、湿度、风速、太阳辐射、蒸发）、遥测终端 RTU、4G 模块、50 W 太阳能板 + 38 Ah 蓄电池'
    ELSE instruments END
WHERE instruments IS NULL;

UPDATE hydro.device SET install_date = DATE '2026-05-20' WHERE install_date IS NULL;

-- 预警规则：每个要素 4 级阈值
CREATE TABLE IF NOT EXISTS hydro.alarm_rule (
    id        serial PRIMARY KEY,
    element   varchar(16) NOT NULL REFERENCES hydro.element(code),
    level     smallint    NOT NULL CHECK (level BETWEEN 1 AND 4),   -- 1 蓝 2 黄 3 橙 4 红
    op        varchar(2)  NOT NULL DEFAULT 'gt',                    -- gt / lt
    threshold double precision NOT NULL,
    enabled   boolean     NOT NULL DEFAULT true,
    UNIQUE (element, level)
);
COMMENT ON TABLE hydro.alarm_rule IS '预警阈值规则：1 蓝 2 黄 3 橙 4 红';

INSERT INTO hydro.alarm_rule (element, level, op, threshold) VALUES
 ('level', 1, 'gt', 2.85), ('level', 2, 'gt', 3.15), ('level', 3, 'gt', 3.45), ('level', 4, 'gt', 3.75),
 ('flow',  1, 'gt', 200),  ('flow',  2, 'gt', 280),  ('flow',  3, 'gt', 360),  ('flow',  4, 'gt', 450),
 ('rain_accum', 1, 'gt', 8), ('rain_accum', 2, 'gt', 15), ('rain_accum', 3, 'gt', 25), ('rain_accum', 4, 'gt', 40),
 ('rain_intensity', 1, 'gt', 0.8), ('rain_intensity', 2, 'gt', 1.5), ('rain_intensity', 3, 'gt', 2.5), ('rain_intensity', 4, 'gt', 4.0),
 ('ph', 1, 'lt', 6.5), ('ph', 2, 'lt', 6.0), ('ph', 3, 'lt', 5.5), ('ph', 4, 'lt', 5.0),
 ('do', 1, 'lt', 6.0), ('do', 2, 'lt', 5.0), ('do', 3, 'lt', 4.0), ('do', 4, 'lt', 3.0),
 ('nh3n', 1, 'gt', 0.5), ('nh3n', 2, 'gt', 1.0), ('nh3n', 3, 'gt', 1.5), ('nh3n', 4, 'gt', 2.0)
ON CONFLICT (element, level) DO NOTHING;

GRANT SELECT, INSERT, UPDATE, DELETE ON hydro.alarm_rule TO hydro_app;
GRANT USAGE, SELECT ON SEQUENCE hydro.alarm_rule_id_seq TO hydro_app;
GRANT SELECT ON hydro.alarm TO hydro_app;
