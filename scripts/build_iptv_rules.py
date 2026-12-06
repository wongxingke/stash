#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""整合 Gary / Cathy 两个 IPTV 规则库，生成 Stash 可用的三份规则文件。

设计原则：
1. 只使用来源中出现的域名 / IP，不创造任何新规则。
2. 精确重复和域名包含关系去重；同类型但匹配效果不同的规则一律保留。
3. 线路分配基于域名语义、CDN 区域标记、IP 归属和网络架构推断。
   没有实际测速数据，报告中明确标注为推断，不虚构任何测速结果。
4. 无法可靠判断的规则只进入 Gary_ALL.yaml，不进入 US / DE 子库。
"""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import re
import sys
import tempfile
import traceback
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

SOURCE_URLS = {
    "gary": "https://raw.githubusercontent.com/marcuccilli/gary/refs/heads/main/iptv_clash.yaml",
    "cathy": "https://raw.githubusercontent.com/marcuccilli/Cathy/refs/heads/main/cathy_clash.yaml",
}
STATE_REL = ".github/iptv_state.json"
IP_GEO_REL = "data/ip_geo.json"
REPORT_REL = "IPTV_UPDATE_REPORT.md"
ERROR_REL = ".github/iptv_last_error.log"

RULE_TYPES = (
    "DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6", "PROCESS-NAME"
)
TYPE_ORDER = {t: i for i, t in enumerate(RULE_TYPES)}
VALID_LINES = {"美国线路", "德国线路", "西班牙线路", "暂不分配"}
ES_CODES = {"ES"}

# 国家/地区代码 → 中文名（只覆盖本规则库可能出现的地区）
COUNTRY_CN = {
    "US": "美国", "CA": "加拿大", "DE": "德国", "NL": "荷兰", "GB": "英国",
    "IE": "爱尔兰", "FR": "法国", "ES": "西班牙", "IT": "意大利", "SE": "瑞典",
    "NO": "挪威", "FI": "芬兰", "DK": "丹麦", "AT": "奥地利", "CH": "瑞士",
    "BE": "比利时", "PL": "波兰", "CZ": "捷克", "PT": "葡萄牙", "GR": "希腊",
    "HU": "匈牙利", "RO": "罗马尼亚", "SK": "斯洛伐克", "SI": "斯洛文尼亚",
    "HR": "克罗地亚", "BG": "保加利亚", "EE": "爱沙尼亚", "LV": "拉脱维亚",
    "LT": "立陶宛", "LU": "卢森堡", "IS": "冰岛", "MT": "马耳他", "CY": "塞浦路斯",
    "HK": "中国香港", "TW": "中国台湾", "MO": "中国澳门", "CN": "中国",
    "SG": "新加坡", "JP": "日本", "KR": "韩国", "IN": "印度", "AU": "澳大利亚",
    "NZ": "新西兰", "RU": "俄罗斯", "TR": "土耳其", "IR": "伊朗", "VN": "越南",
    "TH": "泰国", "MY": "马来西亚", "ID": "印度尼西亚", "PH": "菲律宾",
    "ZA": "南非", "BR": "巴西", "AR": "阿根廷",
}
US_CODES = {"US", "CA"}
EU_CODES = {
    "DE", "NL", "GB", "IE", "FR", "IT", "SE", "NO", "FI", "DK", "AT",
    "CH", "BE", "PL", "CZ", "PT", "GR", "HU", "RO", "SK", "SI", "HR", "BG",
    "EE", "LV", "LT", "LU", "IS", "MT", "CY",
}

# 域名分类规则，按先后顺序匹配；越靠前越具体。
# (正则, 地区, 媒体, 线路, 用途/依据)
DOMAIN_PATTERNS = [
    # --- 明确的区域化 AWS 播控 / CDN ---
    (r"mediatailor\.us-(?:west|east)-[0-9]+\.amazonaws\.com$", "美国", "AWS MediaTailor（美国区）", "美国线路", "美国区播控源站"),
    (r"mediatailor\.eu-central-1\.amazonaws\.com$", "德国", "AWS MediaTailor（法兰克福区）", "德国线路", "eu-central-1 法兰克福源站"),
    (r"mediatailor\..*amazonaws\.com$", "未知媒体", "AWS MediaTailor（其他区）", "暂不分配", "区域不明"),

    # --- 明确美国平台的自有域名 ---
    (r"(?:^|\.)xumo\.com$|\.xumo\.com$|xumo", "美国", "Xumo（NBCU FAST）", "美国线路", "Xumo 美国 FAST 平台自有域名"),
    (r"fast\.nbcuni\.com$", "美国", "NBCUniversal FAST", "美国线路", "NBCU 美国 FAST 源站"),
    (r"pluto\.tv$|plutotv\.net$", "美国", "Pluto TV", "美国线路", "Pluto TV 美国服务自有域名"),
    (r"localnow\.com$|localnow\.api\.cms\.amdvids\.com$", "美国", "Local Now", "美国线路", "Local Now 美国服务及 API"),
    (r"delivery\.roku\.com$", "美国", "Roku Channel", "美国线路", "Roku 美国 FAST 分发域名"),
    (r"cbsivideo\.com$", "美国", "CBS 视频", "美国线路", "CBS 美国视频 CDN"),
    (r"sinclairstoryline\.com$", "美国", "Sinclair 本地频道", "美国线路", "Sinclair 美国 FAST 频道"),
    (r"ottavision\.com$", "美国", "Xumo FAST 频道", "美国线路", "Xumo 频道制作方分发域名"),
    (r"tiktokcdn-us\.com$", "美国", "TikTok CDN（美国节点）", "美国线路", "域名显式标记 -us"),
    (r"tiktok", "全球", "TikTok", "暂不分配", "共享 CDN，区域不明"),

    # --- Amagi：先按具体频道/地区标记，后按平台通用域名 ---
    (r"amg[0-9]+.*(?:samsung(?:uk|gb)|-gb-|samsunguk)", "英国", "Amagi / Samsung TV Plus UK", "德国线路", "英国播控标记"),
    (r"amg[0-9]+.*samsungspain|-es-", "西班牙", "Amagi / Samsung TV Plus ES", "西班牙线路", "西班牙播控标记"),
    (r"amg[0-9]+.*samsung-in-|-in-", "印度", "Amagi / Samsung TV Plus IN", "暂不分配", "印度播控标记，美欧出口均无法可靠判断"),
    (r"amg[0-9]+.*(?:lgus|lg-us|-us-|xumo-us|usatodaynews)", "美国", "Amagi / Xumo 美国 FAST", "美国线路", "域名含美国播控标记"),
    (r"amg[0-9]+.*(?:lgca|-ca-)", "加拿大", "Amagi / 加拿大 FAST", "美国线路", "北美播控标记，按北美出口归类"),
    (r"amg[0-9]+.*(?:courttv|ewscripps|nbcc7|daznringside|pbsnature)", "美国", "Amagi / 美国 FAST 频道", "美国线路", "美国频道制作方"),
    (r"amg[0-9]+.*-trt", "土耳其", "Amagi / TRT", "暂不分配", "土耳其内容，区域限制不明"),
    # 无 amg 数字前缀、但带明确区域标记的 Amagi 播控域名（此前会被通用规则吞掉）。
    (r"samsung(?:uk|gb)|-uk\.a\.run\.app$|-gb(?:-|news)", "英国", "Amagi / 英国 FAST 频道", "德国线路", "域名显式英国播控标记，欧洲出口更适配"),
    (r"usatodaynews|samsungus|-lgus(?:-|$)", "美国", "Amagi / 美国 FAST 频道", "美国线路", "域名显式美国播控标记"),
    (r"samsungspain|tracelatinaes|-es-|\.es$", "西班牙", "Amagi / 西班牙 FAST 频道", "西班牙线路", "域名显式西班牙播控标记"),
    (r"(?:\.amagi\.tv|amagi\.tv)", "未知媒体", "Amagi 云端播控", "暂不分配", "共享播控平台，无明确区域标记"),

    # --- 欧洲媒体 / 区域标记 ---
    (r"funke\.video$", "德国", "Funke（德国电视平台）", "德国线路", "德国媒体自有 CDN"),
    (r"dwamdstream", "德国", "Deutsche Welle", "德国线路", "德国国际广播源站"),
    (r"mediatailor\.eu-central-1", "德国", "AWS MediaTailor（法兰克福区）", "德国线路", "法兰克福源站"),
    (r"-uk\.a\.run\.app$|^jmp2\.uk$", "英国", "英国 IPTV 服务", "德国线路", "英国区域标记，欧洲出口更适配"),
    (r"i9\.ee$", "爱沙尼亚", "爱沙尼亚 IPTV", "德国线路", "欧盟区域域名"),
    (r"turnerlive\.warnermediacdn\.com$", "全球", "Warner / Turner", "暂不分配", "全球分发，区域不明"),

    # --- Wurl / 其他 FAST ---
    (r".*vizio\.wurl\.tv$|.*-us\..*wurl", "美国", "Wurl FAST（美国频道）", "美国线路", "域名含 -us 标记"),
    (r"wurl\.com$|wurl\.tv$|wurlgameshownetwork", "全球", "Wurl FAST", "暂不分配", "共享 FAST 分发，区域不明"),
    (r"aenetworks\.global\.transmit\.live$", "美国", "A&E Networks", "美国线路", "美国媒体全球播控域名"),
    (r"transmit\.live$", "全球", "Transmit.live（共享播控）", "暂不分配", "共享播控平台"),
    (r"frequency\.stream$", "全球", "Frequency 流媒体", "暂不分配", "全球 FAST，区域不明"),
    (r"vevo\.com$", "全球", "Vevo", "暂不分配", "全球音乐视频 CDN"),
    (r"redbull\.com$", "奥地利", "Red Bull TV", "暂不分配", "全球服务，无明确出口适配"),

    # --- 亚洲 / 港澳台 / 其他非美欧媒体（美欧出口均需实测，暂不分配） ---
    (r"bestv\.cn$", "中国", "百视通", "暂不分配", "中国境内源站"),
    (r"fengshows\.cn$", "中国", "风行电视", "暂不分配", "中国境内源站"),
    (r"yang-1989\.xyz$", "中国", "华语 IPTV / EPG 聚合", "暂不分配", "华语聚合服务"),
    (r"jdshipin\.com$", "中国", "华语 IPTV 聚合", "暂不分配", "华语聚合服务"),
    (r"hidns\.vip$", "中国", "华语 IPTV 聚合", "暂不分配", "华语聚合服务"),
    (r"163189\.xyz$", "中国", "华语 IPTV 聚合", "暂不分配", "华语聚合服务"),
    (r"quklive", "中国", "华语 IPTV 聚合", "暂不分配", "华语聚合服务"),
    (r"3691065\.site$", "中国", "华语 IPTV 聚合", "暂不分配", "华语聚合服务"),
    (r"kksmg\.com$", "中国", "KKSMG 华语直播", "暂不分配", "华语直播源站"),
    (r"indevs\.in$", "印度", "华语 IPTV 聚合（印度节点）", "暂不分配", "亚洲节点，出口适配未验证"),
    (r"cc\.cd$", "中国", "华语 IPTV 聚合", "暂不分配", "华语聚合服务"),
    (r"indianservers\.st$", "印度", "印度 IPTV", "暂不分配", "印度源站，出口适配未验证"),
    (r"hinet\.net$|ofiii\.com$", "中国台湾", "Ofiii / HiNet", "暂不分配", "中国台湾源站"),
    (r"hoy\.tv$|rthk", "中国香港", "香港 IPTV（HOY TV / RTHK）", "暂不分配", "中国香港源站，出口适配未验证"),
    (r"tdm\.com\.mo$", "中国澳门", "澳门广播电视 TDM", "暂不分配", "中国澳门源站"),
    (r"cgtn\.com$", "中国", "CGTN", "暂不分配", "中国源站，区域策略不明"),
    (r"trt\.com\.tr$", "土耳其", "TRT（土耳其）", "暂不分配", "土耳其源站"),
    (r"mjh\.nz$", "新西兰", "mjh.nz IPTV 列表", "暂不分配", "新西兰 IPTV 聚合"),
    (r"ap-southeast-[0-9]+\.amazonaws\.com$", "澳大利亚", "AWS 亚太 API", "暂不分配", "亚太区域 API"),
    (r"dndnscloud\.ru$", "俄罗斯", "俄罗斯 IPTV", "暂不分配", "俄罗斯源站"),

    # --- 共享 CDN / 非 IPTV 通用域名 ---
    (r"cloudfront\.net$", "全球", "AWS CloudFront（共享 CDN）", "暂不分配", "全球共享 CDN，不能凭域名判断归属"),
    (r"akamaized\.net$", "全球", "Akamai（共享 CDN）", "暂不分配", "全球共享 CDN，不能凭域名判断归属"),
    (r"b-cdn\.net$", "全球", "bunny.net CDN", "暂不分配", "全球共享 CDN"),
    (r"^ads\.|^public\.accessibility\.|^dai\.google\.com$|^www\.samsung\.com$|^init\.avif$|^app\.do$",
     "未知媒体", "非 IPTV 通用域名", "暂不分配", "来源中包含但非 IPTV 媒体域名"),
    (r"epg\.provider\.plex\.tv$", "全球", "Plex EPG", "暂不分配", "EPG 服务，无明确出口适配"),
]

# 精确覆盖：来源中一些域名用上面的通用正则无法给出准确媒体名，这里显式指定。
DOMAIN_OVERRIDES = {
    "citynewsregional.akamaized.net": ("加拿大", "CityNews Regional", "美国线路"),
    "abc-iview-mediapackagestreams-2.akamaized.net": ("澳大利亚", "ABC iView", "暂不分配"),
    "ofissaifreepc.akamaized.net": ("中国台湾", "Ofiii / HiNet", "暂不分配"),
    "rally-tv-live.akamaized.net": ("未知媒体", "Rally TV", "暂不分配"),
    "rthktv31-live.akamaized.net": ("中国香港", "香港电台 RTHK", "暂不分配"),
    "rthktv32-live.akamaized.net": ("中国香港", "香港电台 RTHK", "暂不分配"),
    "rthktv33-live.akamaized.net": ("中国香港", "香港电台 RTHK", "暂不分配"),
    "turnerlive.akamaized.net": ("全球", "Warner / Turner", "暂不分配"),
    "vs-hls-push-ww-live.akamaized.net": ("全球", "Warner / Turner", "暂不分配"),
    "unified-ad-segment-cdn-ak-us-east-2.akamaized.net": ("美国", "广告插入 CDN", "暂不分配"),
    "sis-global.prod.samsungtv.plus": ("全球", "Samsung TV Plus", "暂不分配"),
    "hls-beacons-us.xumo.com": ("美国", "Xumo（美国信标/API）", "美国线路"),
    "keyserver.cloudport.amagi.tv": ("全球", "Amagi 认证服务", "暂不分配"),
    "gvqzylrx77.execute-api.ap-southeast-2.amazonaws.com": ("澳大利亚", "AWS 亚太 API", "暂不分配"),
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 iptv-rule-builder"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_source(text: str) -> list[str]:
    rules = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("- "):
            continue
        value = line[2:].split(" #", 1)[0].strip()
        if not value or value.startswith("#"):
            continue
        if "," not in value:
            raise ValueError(f"无法解析规则: {value}")
        rtype = value.split(",", 1)[0]
        if rtype not in RULE_TYPES:
            raise ValueError(f"不支持的规则类型: {value}")
        rules.append(value)
    return rules


def deduplicate(rules: list[str]) -> tuple[list[str], dict]:
    seen = set()
    unique = []
    exact_dups = 0
    for r in rules:
        if r in seen:
            exact_dups += 1
        else:
            seen.add(r)
            unique.append(r)

    # 域名包含关系：DOMAIN-SUFFIX,a.b.com 完全包含 DOMAIN-SUFFIX,b.com
    suffix_values = [r.split(",", 1)[1] for r in unique if r.startswith("DOMAIN-SUFFIX,")]
    suffix_set = set(suffix_values)
    redundant = set()
    contained_pairs = []
    for d in suffix_values:
        for parent in suffix_set:
            if d != parent and d.endswith("." + parent):
                redundant.add(d)
                contained_pairs.append((d, parent))

    result = [r for r in unique if not (r.startswith("DOMAIN-SUFFIX,") and r.split(",", 1)[1] in redundant)]
    return result, {
        "exact_dups": exact_dups,
        "containment_dups": len(redundant),
        "containment_pairs": sorted(contained_pairs),
    }


def live_geo_lookup(ip: str) -> dict:
    try:
        req = urllib.request.Request(
            f"https://ipwho.is/{ip}", headers={"User-Agent": "Mozilla/5.0 iptv-rule-builder"}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.load(resp)
        return {"country": data.get("country"), "code": data.get("country_code")}
    except Exception:
        return {}


def classify(rule: str, geo_map: dict, allow_live_geo: bool) -> tuple[str, str, str, str]:
    rtype, value = rule.split(",", 1)
    if rtype in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"):
        domain = value.lower().lstrip(".")
        if domain in DOMAIN_OVERRIDES:
            region, media, line = DOMAIN_OVERRIDES[domain]
            return region, media, line, "显式覆盖"
        for pattern, region, media, line, purpose in DOMAIN_PATTERNS:
            if re.search(pattern, domain):
                return region, media, line, purpose
        return "未知媒体", "待验证", "暂不分配", "无匹配特征"

    if rtype in ("IP-CIDR", "IP-CIDR6"):
        ip = value.split("/")[0]
        info = geo_map.get(ip) or {}
        if not info and allow_live_geo:
            info = live_geo_lookup(ip)
        code = (info.get("code") or "").upper()
        country = COUNTRY_CN.get(code, info.get("country") or "未知媒体")
        if code in US_CODES:
            return country, "IP 直连（北美节点）", "美国线路", "公开 GeoIP 归属为北美"
        if code in ES_CODES:
            return country, "IP 直连（西班牙节点）", "西班牙线路", "公开 GeoIP 归属为西班牙"
        if code in EU_CODES:
            return country, "IP 直连（欧洲节点）", "德国线路", "公开 GeoIP 归属为欧洲"
        return country, "IP 直连（非美欧节点）", "暂不分配", "公开 GeoIP 归属非美欧或查询失败"

    return "未知媒体", "待验证", "暂不分配", "不支持的规则类型"


def rule_sort_key(rule: str):
    rtype, value = rule.split(",", 1)
    if rtype in ("IP-CIDR", "IP-CIDR6"):
        try:
            return (TYPE_ORDER.get(rtype, 99), int(ipaddress.ip_network(value, strict=False).network_address))
        except ValueError:
            return (TYPE_ORDER.get(rtype, 99), value)
    return (TYPE_ORDER.get(rtype, 99), value)


def build_payload(rules: list[str], meta: dict, header: list[str]) -> str:
    lines = list(header)
    lines.append("payload:")
    for rule in sorted(rules, key=rule_sort_key):
        region, media, line, _ = meta[rule]
        lines.append(f"  # {region} | {media} | {line}")
        lines.append(f"  - {rule}")
    return "\n".join(lines) + "\n"


def validate_files(files: dict[str, str]) -> list[str]:
    errors = []
    parsed = {}
    for name, content in files.items():
        try:
            import yaml  # type: ignore
            doc = yaml.safe_load(content)
            if not isinstance(doc, dict) or not isinstance(doc.get("payload"), list):
                errors.append(f"{name}: YAML 结构错误，payload 必须为列表")
            else:
                parsed[name] = doc["payload"]
        except ImportError:
            # 无 PyYAML 时退化为结构校验
            if "payload:" not in content:
                errors.append(f"{name}: 缺少 payload")
        except Exception as exc:
            errors.append(f"{name}: YAML 解析失败 {exc}")
            continue
        if "\r" in content:
            errors.append(f"{name}: 存在非统一换行符")
        if not content.endswith("\n"):
            errors.append(f"{name}: 文件末尾缺少换行")

        # 规则语法与注释一致性
        lines = content.splitlines()
        seen = set()
        for idx, raw in enumerate(lines):
            s = raw.strip()
            if not s.startswith("- "):
                continue
            rule = s[2:].split(" #", 1)[0].strip()
            if rule in seen:
                errors.append(f"{name}: 重复规则 {rule}")
            seen.add(rule)
            if "," not in rule:
                errors.append(f"{name}: 规则格式错误 {rule}")
                continue
            rtype, value = rule.split(",", 1)
            if rtype not in RULE_TYPES or not value:
                errors.append(f"{name}: 规则类型或值错误 {rule}")
            if rtype in ("IP-CIDR", "IP-CIDR6"):
                try:
                    ipaddress.ip_network(value, strict=False)
                except ValueError:
                    errors.append(f"{name}: IP 网段非法 {rule}")
            prev = lines[idx - 1].strip() if idx > 0 else ""
            if not (prev.startswith("# ") and prev.count("|") == 2):
                errors.append(f"{name}: 规则 {rule} 缺少标准中文注释")
                continue
            fields = [p.strip() for p in prev[2:].split("|")]
            if fields[2] not in VALID_LINES:
                errors.append(f"{name}: 注释线路标记非法 {prev}")
            if name == "Gary_US.yaml" and fields[2] != "美国线路":
                errors.append(f"{name}: 出现非美国线路规则 {rule}")
            if name == "Gary_DE.yaml" and fields[2] != "德国线路":
                errors.append(f"{name}: 出现非德国线路规则 {rule}")
            if name == "Gary_ES.yaml" and fields[2] != "西班牙线路":
                errors.append(f"{name}: 出现非西班牙线路规则 {rule}")

    if all(n in parsed for n in ("Gary_ALL.yaml", "Gary_US.yaml", "Gary_DE.yaml", "Gary_ES.yaml")):
        us = set(parsed["Gary_US.yaml"])
        de = set(parsed["Gary_DE.yaml"])
        es = set(parsed["Gary_ES.yaml"])
        all_ = set(parsed["Gary_ALL.yaml"])
        for label, a, b in (("US/DE", us, de), ("US/ES", us, es), ("DE/ES", de, es)):
            overlap = a & b
            if overlap:
                errors.append(f"{label} 线路重复规则 {len(overlap)} 条: {sorted(overlap)[:5]}")
        for name, subset in (("Gary_US.yaml", us), ("Gary_DE.yaml", de), ("Gary_ES.yaml", es)):
            missing = subset - all_
            if missing:
                errors.append(f"{name}: 存在不包含在总库中的规则 {sorted(missing)[:5]}")
        if set(files["Gary_ALL.yaml"].splitlines()) and not all_:
            errors.append("Gary_ALL.yaml: payload 为空")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--force", action="store_true", help="忽略哈希状态，强制重新生成")
    parser.add_argument("--no-live-geo", action="store_true", help="新 IP 不查询公开 GeoIP")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    state_path = root / STATE_REL
    geo_path = root / IP_GEO_REL
    error_path = root / ERROR_REL
    work = Path(tempfile.mkdtemp(prefix="iptv_rules_"))

    try:
        sources = {}
        hashes = {}
        for key, url in SOURCE_URLS.items():
            data = fetch(url)
            sources[key] = data.decode("utf-8")
            hashes[key] = sha256_bytes(data)
            (work / f"{key}.yaml").write_bytes(data)

        state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
        if not args.force and all(state.get(f"{k}_sha256") == hashes[k] for k in SOURCE_URLS):
            print("两个来源哈希均未变化，跳过重新生成，不产生提交。")
            return 0

        rules_gary, rules_cathy = parse_source(sources["gary"]), parse_source(sources["cathy"])
        combined, dedup_info = deduplicate(rules_gary + rules_cathy)

        geo_map = json.loads(geo_path.read_text(encoding="utf-8")) if geo_path.exists() else {}
        meta = {r: classify(r, geo_map, not args.no_live_geo) for r in combined}

        now = datetime.now(timezone(timedelta(hours=8)))
        stamp = now.strftime("%Y-%m-%d %H:%M:%S %z")
        common_header = [
            "# 本文件由 build_iptv_rules.py 自动生成，请勿手动编辑。",
            f"# 生成时间: {stamp}",
            f"# 来源1 SHA-256: {hashes['gary']}",
            f"# 来源2 SHA-256: {hashes['cathy']}",
            "# 线路判定: 无实际测速条件，基于域名语义、CDN 区域标记、IP 归属与网络架构推断，未虚构测速结果。",
            "# 注释格式: 国家/地区 | 媒体/平台 | 推荐线路（暂不分配表示无法可靠判断）。",
        ]

        us_rules = [r for r in combined if meta[r][2] == "美国线路"]
        de_rules = [r for r in combined if meta[r][2] == "德国线路"]
        es_rules = [r for r in combined if meta[r][2] == "西班牙线路"]
        unassigned = [r for r in combined if meta[r][2] == "暂不分配"]

        files = {
            "Gary_ALL.yaml": build_payload(
                combined, meta,
                ["# Gary_ALL.yaml — IPTV 规则总库"] + common_header + [
                    f"# 来源规则数: {len(rules_gary)} + {len(rules_cathy)} = {len(rules_gary) + len(rules_cathy)}",
                    f"# 精确重复: {dedup_info['exact_dups']}；包含关系去重: {dedup_info['containment_dups']}；最终规则数: {len(combined)}",
                    "# 说明: 无法可靠判断线路的规则仅保留在本文件，不进入 US / DE / ES 子库。",
                ],
            ),
            "Gary_US.yaml": build_payload(
                us_rules, meta,
                ["# Gary_US.yaml — 美国出口 IPTV 规则"] + common_header + [
                    f"# 规则数: {len(us_rules)}；与 Gary_DE.yaml / Gary_ES.yaml 互斥。",
                    "# 收录依据: 美国区源站、北美 IP 归属、美国平台自有域名或显式 -us 区域标记。",
                ],
            ),
            "Gary_DE.yaml": build_payload(
                de_rules, meta,
                ["# Gary_DE.yaml — 德国出口 IPTV 规则"] + common_header + [
                    f"# 规则数: {len(de_rules)}；与 Gary_US.yaml / Gary_ES.yaml 互斥。",
                    "# 收录依据: 欧洲区源站（含 eu-central-1）、欧洲 IP 归属（不含西班牙）、欧洲媒体自有域名或显式欧洲区域标记。",
                ],
            ),
            "Gary_ES.yaml": build_payload(
                es_rules, meta,
                ["# Gary_ES.yaml — 西班牙出口 IPTV 规则"] + common_header + [
                    f"# 规则数: {len(es_rules)}；与 Gary_US.yaml / Gary_DE.yaml 互斥。",
                    "# 收录依据: 西班牙播控标记（samsungspain / tracelatinaes / -es-）或 GeoIP 归属西班牙的直连 IP。",
                ],
            ),
        }

        errors = validate_files(files)
        if errors:
            raise ValueError("校验失败:\n" + "\n".join(errors[:30]))

        changed = False
        for name, content in files.items():
            target = root / name
            if not target.exists() or target.read_text(encoding="utf-8") != content:
                (work / name).write_text(content, encoding="utf-8")
                changed = True
            else:
                (work / name).write_text(content, encoding="utf-8")

        # 校验通过后原子覆盖
        for name in files:
            (work / name).replace(root / name)

        new_state = {
            **state,
            "gary_sha256": hashes["gary"],
            "cathy_sha256": hashes["cathy"],
            "last_success": stamp,
            "last_rules": {
                "source_gary": len(rules_gary), "source_cathy": len(rules_cathy),
                "all": len(combined), "us": len(us_rules), "de": len(de_rules), "es": len(es_rules),
                "unassigned": len(unassigned), "exact_dups": dedup_info["exact_dups"],
                "containment_dups": dedup_info["containment_dups"],
            },
        }
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(new_state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        media_counter = Counter((m[0], m[1]) for m in meta.values())
        media_lines = "\n".join(
            f"| {region} | {media} | {count} |" for (region, media), count in media_counter.most_common(30)
        )
        report = f"""# IPTV 规则库更新报告

- 生成时间：{stamp}
- 来源一：{SOURCE_URLS['gary']}
- 来源一 SHA-256：`{hashes['gary']}`
- 来源二：{SOURCE_URLS['cathy']}
- 来源二 SHA-256：`{hashes['cathy']}`

## 规则数量

| 项目 | 数量 |
| --- | --- |
| 来源一规则数 | {len(rules_gary)} |
| 来源二规则数 | {len(rules_cathy)} |
| 原始合计 | {len(rules_gary) + len(rules_cathy)} |
| 精确重复去除 | {dedup_info['exact_dups']} |
| 域名包含关系去重 | {dedup_info['containment_dups']} |
| Gary_ALL.yaml | {len(combined)} |
| Gary_US.yaml | {len(us_rules)} |
| Gary_DE.yaml | {len(de_rules)} |
| Gary_ES.yaml | {len(es_rules)} |
| 未分配（仅存于总库） | {len(unassigned)} |

包含关系去重明细：{', '.join(f'`{a}` → `{b}`' for a, b in dedup_info['containment_pairs']) or '无'}。

## 识别出的媒体及地区（前 30 类）

| 国家/地区 | 媒体/平台 | 规则数 |
| --- | --- | --- |
{media_lines}

## 线路划分依据

本次**没有实际线路测速条件**，所有分配均为基于域名语义、CDN 区域标记、公开 GeoIP 归属和网络架构的推断，不包含任何虚构的延迟、带宽或丢包数据。

- **美国线路**：域名含明确美国区标记（`us-west-2` / `us-east-1` / `-us` / `xumo` / `pluto` / `localnow` / `nbcuni` 等），或 IP 经公开 GeoIP 查询归属美国/加拿大，且源站与 CDN 均位于北美。
- **德国线路**：域名含明确欧洲区标记（`eu-central-1` / `-gb` / `uk` / `funke` 等），或 IP 经公开 GeoIP 查询归属德国、荷兰、英国、法国等欧洲国家（不含西班牙），德国出口在 CDN 调度和区域策略上明显更适配。
- **西班牙线路**：域名含明确西班牙播控标记（`samsungspain` / `tracelatinaes` / `-es-`）或 IP 经公开 GeoIP 查询归属西班牙，西班牙本地出口比美国或德国出口更适配。该类规则不再进入 Gary_DE.yaml。
- **暂不分配**：CloudFront / Akamai / bunny.net 等共享 CDN、亚洲及港澳台源站、认证/EPG/广告接口、无法识别或存在区域限制的域名。这类规则不从域名名称推断线路，不做强行归类，只保留在 Gary_ALL.yaml。
- 同一媒体不同用途分别判断，例如美国平台的认证/CDN 共用域名若缺少区域标记，仍按“暂不分配”处理。

## 校验结果

- YAML 语法与结构：通过（PyYAML 可用时执行 `safe_load`，否则执行结构校验）。
- 规则格式与 IP 网段合法性：通过。
- 每条规则中文注释（地区 | 媒体 | 线路）：通过。
- Gary_US.yaml / Gary_DE.yaml / Gary_ES.yaml 两两重复规则检查：**0 条重复**。
- 子库规则均包含于 Gary_ALL.yaml：通过。
- 本次四个规则文件是否发生内容变化：{'是' if changed else '否'}；仅内容变化时才产生 Git 提交。
"""
        report_path = root / REPORT_REL
        report_path.write_text(report, encoding="utf-8")
        if error_path.exists():
            error_path.unlink()

        print(json.dumps({
            "changed": changed,
            "source_gary": len(rules_gary), "source_cathy": len(rules_cathy),
            "all": len(combined), "us": len(us_rules), "de": len(de_rules), "es": len(es_rules),
            "unassigned": len(unassigned), "validation": "passed",
        }, ensure_ascii=False))
        return 0

    except Exception:
        err = traceback.format_exc()
        error_path.parent.mkdir(parents=True, exist_ok=True)
        error_path.write_text(err, encoding="utf-8")
        print(err, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
