# -*- coding: utf-8 -*-
"""和风天气（QWeather）接入：读取配置、带缓存的实况与 3 天预报"""

import json
import os
import time
import gzip
import urllib.parse
import urllib.request
import urllib.error

BASE = os.path.dirname(os.path.abspath(__file__))
CONF_PATHS = [
    os.path.join(BASE, "qweather.json"),
    os.path.join(os.path.expanduser("~"), ".qweather.json"),
]

_cache = {"ts": 0, "data": None}
CACHE_SECONDS = 600          # 10 分钟，省配额


def load_config():
    """key 与 host 可从配置文件或环境变量取；host 用于新版账号的专属域名"""
    key = os.getenv("QWEATHER_KEY", "").strip()
    host = os.getenv("QWEATHER_HOST", "").strip()
    for p in CONF_PATHS:
        if os.path.exists(p):
            try:
                cfg = json.load(open(p, encoding="utf-8"))
                key = key or (cfg.get("key") or "").strip()
                host = host or (cfg.get("host") or "").strip()
            except Exception:
                pass
            break
    host = (host or "https://devapi.qweather.com").rstrip("/")
    if host and not host.startswith("http"):
        host = "https://" + host
    return key, host


def _get(url, timeout=8):
    req = urllib.request.Request(url, headers={
        "User-Agent": "kunes-hydro/1.0",
        "Accept": "application/json",
        "Accept-Encoding": "identity",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        return json.loads(raw.decode("utf-8"))


ICON_TEXT = {
    "100": "晴", "101": "多云", "102": "少云", "103": "晴间多云", "104": "阴",
    "150": "晴", "151": "多云", "152": "少云", "153": "晴间多云",
    "300": "阵雨", "301": "强阵雨", "302": "雷阵雨", "303": "强雷阵雨",
    "304": "雷阵雨伴冰雹", "305": "小雨", "306": "中雨", "307": "大雨", "308": "极端降雨",
    "309": "毛毛雨", "310": "暴雨", "311": "大暴雨", "312": "特大暴雨", "313": "冻雨",
    "314": "小到中雨", "315": "中到大雨", "316": "大到暴雨", "317": "暴雨到大暴雨",
    "318": "大暴雨到特大暴雨", "399": "雨",
    "400": "小雪", "401": "中雪", "402": "大雪", "403": "暴雪", "404": "雨夹雪",
    "405": "雨雪天气", "406": "阵雨夹雪", "407": "阵雪", "408": "小到中雪",
    "409": "中到大雪", "410": "大到暴雪", "499": "雪",
    "500": "薄雾", "501": "雾", "502": "霾", "503": "扬沙", "504": "浮尘",
    "507": "沙尘暴", "508": "强沙尘暴", "509": "浓雾", "510": "强浓雾",
    "511": "中度霾", "512": "重度霾", "513": "严重霾", "514": "大雾", "515": "特强浓雾",
    "900": "热", "901": "冷", "999": "未知",
}


def fetch(lon=84.50, lat=43.60):
    """返回 {ok, source, ...}；失败时 ok=False 并带原因"""
    key, host = load_config()
    if not key:
        return {"ok": False, "reason": "未配置和风天气 Key（webapp/qweather.json 或环境变量 QWEATHER_KEY）"}

    now = time.time()
    if _cache["data"] and now - _cache["ts"] < CACHE_SECONDS:
        return _cache["data"]

    loc = "%.2f,%.2f" % (lon, lat)
    try:
        now_d = _get("%s/v7/weather/now?location=%s&key=%s" % (host, loc, urllib.parse.quote(key)))
        if now_d.get("code") != "200":
            return {"ok": False, "reason": "和风天气返回 code=%s" % now_d.get("code")}
        n = now_d.get("now", {})
        result = {
            "ok": True, "source": "和风天气 QWeather",
            "update_time": now_d.get("updateTime", "")[:16].replace("T", " "),
            "obs_time": n.get("obsTime", "")[:16].replace("T", " "),
            "temp": n.get("temp"), "feels_like": n.get("feelsLike"),
            "text": n.get("text") or ICON_TEXT.get(n.get("icon", ""), ""),
            "icon": n.get("icon"),
            "wind_dir": n.get("windDir"), "wind_scale": n.get("windScale"),
            "wind_speed": n.get("windSpeed"),
            "humidity": n.get("humidity"), "precip": n.get("precip"),
            "pressure": n.get("pressure"), "vis": n.get("vis"), "cloud": n.get("cloud"),
            "daily": [],
        }
        try:
            d3 = _get("%s/v7/weather/3d?location=%s&key=%s" % (host, loc, urllib.parse.quote(key)))
            if d3.get("code") == "200":
                for d in d3.get("daily", [])[:3]:
                    result["daily"].append({
                        "date": d.get("fxDate"),
                        "tmax": d.get("tempMax"), "tmin": d.get("tempMin"),
                        "text": d.get("textDay"),
                        "icon": d.get("iconDay"),
                        "precip": d.get("precip"),
                        "wind": "%s %s" % (d.get("windDirDay", ""), d.get("windScaleDay", "")),
                        "sunrise": (d.get("sunrise") or "")[11:16],
                        "sunset": (d.get("sunset") or "")[11:16],
                    })
        except Exception:
            pass
        _cache["ts"], _cache["data"] = time.time(), result
        return result
    except urllib.error.HTTPError as e:
        msg = {401: "Key 无效（401）", 403: "Key 无权限或未开通该接口（403）",
               402: "本月配额已用尽（402）", 404: "接口地址不存在（404），新版账号请填专属 API Host"}.get(
                   e.code, "HTTP %s" % e.code)
        return {"ok": False, "reason": "和风天气：" + msg}
    except urllib.error.URLError as e:
        return {"ok": False, "reason": "无法连接和风天气：%s" % (e.reason,)}
    except Exception as e:
        return {"ok": False, "reason": "调用和风天气失败：%s" % e}
