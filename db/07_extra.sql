-- 07_extra.sql：仪器选型依据、通信方式、断点续传演示控制
SET search_path TO hydro, public;

ALTER TABLE hydro.device ADD COLUMN IF NOT EXISTS selection text;
ALTER TABLE hydro.device ADD COLUMN IF NOT EXISTS comm varchar(32);

UPDATE hydro.device SET comm = CASE
    WHEN station = 'C01' THEN '4G + 北斗'
    WHEN station LIKE 'R%' THEN '4G / 北斗'
    WHEN station LIKE 'F0%' AND station BETWEEN 'F01' AND 'F08' THEN '4G / 北斗'
    WHEN station LIKE 'F%' THEN '4G'
    ELSE '4G' END
WHERE comm IS NULL;

UPDATE hydro.device SET selection = CASE dev_type
    WHEN 'rain' THEN '翻斗式雨量计 0.2 mm：结构简单、功耗低，适合无人值守；翻斗不锈钢/工程塑料，承水口加防风圈降低山区大风承水损失，进水口滤网防树叶泥沙堵塞；整机按 -40℃ 低温设计，轴承低温润滑（低温、防风、防泥沙、精度、成本、国产自主）。'
    WHEN 'flow' THEN '雷达水位计 26 GHz + ADCP（多普勒流速仪）：非接触测水位，不怕泥沙淤积和漂浮物；ADCP 适应含沙量变化、可测断面流速分布；低功耗 RTU + 太阳能，寒区 -35℃ 可用（精度、防泥沙、防冰、国产替代）。'
    WHEN 'level' THEN '雷达水位计 26 GHz（压力式备用）：非接触测量，冬季不结冰、不受泥沙影响；量程 10 m、精度 ±3 mm，成本低于雷达+气泡双套方案（低温、防风、精度、成本）。'
    WHEN 'quality' THEN '多参数水质在线仪（pH / 溶解氧 / 氨氮 / 高锰酸盐指数 / 浊度）：每月 1 次、汛期加密；带自动清洗和防冻取样泵，适合饮用水源地监测（精度、成本、国产）。'
    WHEN 'met' THEN '小型自动气象站：气温、湿度、风速风向、辐射、蒸发；-40℃ 低温传感器、防辐射罩、防风圈，太阳能供电（低温、防风、防冰、成本）。'
    ELSE selection END
WHERE selection IS NULL;

-- 断点续传演示：模拟器暂停控制 + 补传记录
CREATE TABLE IF NOT EXISTS hydro.sim_control (
    id           integer PRIMARY KEY DEFAULT 1,
    paused_until timestamptz,
    buffered     integer DEFAULT 0,
    updated_at   timestamptz DEFAULT now()
);
INSERT INTO hydro.sim_control (id, paused_until, buffered) VALUES (1, NULL, 0)
ON CONFLICT (id) DO NOTHING;

CREATE TABLE IF NOT EXISTS hydro.retransmit_log (
    id        bigserial PRIMARY KEY,
    ts        timestamptz NOT NULL DEFAULT now(),
    buffered  integer NOT NULL,
    flushed   integer NOT NULL,
    note      text
);

GRANT SELECT, INSERT, UPDATE ON hydro.sim_control TO hydro_app;
GRANT SELECT, INSERT ON hydro.retransmit_log TO hydro_app;
GRANT USAGE, SELECT ON SEQUENCE hydro.retransmit_log_id_seq TO hydro_app;
