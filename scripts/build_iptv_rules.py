#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""整合 Gary / Cathy 两个 IPTV 规则库，生成 Stash 可直接使用的四份规则集。

线路优先级（严格按需求执行）：
1. 频道观看限制：Clarity 4K、Bloomberg TV 4K、ABC News Live/AU、USA TODAY、
   Yahoo Finance、RT RU、FAST 全系列 —— 强制美国线路，禁止德国线路。
2. 西班牙线路：按用户后续明确要求，**不再以白名单作为准入条件**，
   只按"西班牙域名"或"西班牙 IP"判定。白名单身份既不是充分条件也不是必要条件。
3. 网络地域特征：按区域化源站标记、公开 GeoIP、CDN 归属推断。
4. 无依据规则：保守归美国线路，备注标注"待验证"。

西班牙域名判定标准：
- ccTLD `.es` / `*.es`（如 foo.es、foo.com.es）
- 明确西班牙播控标记：samsungspain、tracelatinaes、-es-
西班牙 IP 判定标准：公开 GeoIP 的 country_code 为 ES（本地 data/ip_geo.json，
该文件由公开 GeoIP 实测结果固化，不伪造）。

依据来源：
- 两个原始规则库（唯一规则来源，不创造新域名）。
- 2026-12-06 对白名单订阅做过 HTTP 302 追踪，用于受限频道与 FAST 域名判定；
  该追踪结果不再用于 ES 准入。
- 没有真实测速数据；所有非实测分配都明确标注"待验证"，不虚构测速结果。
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

US, DE, ES, PENDING = "US", "DE", "ES", "PENDING"
VALID_LINES = {US, DE, ES}
LINE_CN = {US: "美国", DE: "德国", ES: "西班牙"}

# --- 优先级 1：受限频道实测落地域名（来自订阅 302 追踪，非推测） ---
RESTRICTED_DOMAINS = {
    "pb-qyrvophnifz47.akamaized.net": "Clarity 4K",
    "d2d98ykcmmhgd4.cloudfront.net": "Bloomberg TV 4K",
    "pb-0n3n2ej0w8pl9.akamaized.net": "ABC News Live",
    "abc-iview-mediapackagestreams-2.akamaized.net": "ABC News AU",
    "usatodaynews-samsungus-tsv2-ghkcu.amagi.tv": "USA TODAY",
    "pb-mjr9205rtv7fy.akamaized.net": "Yahoo Finance",
    "rt-glb.rttv.com": "RT RU",
}

# --- 优先级 1：FAST 全系列（Shows/Documentaries/Lifestyles - FAST，114 频道全量追踪）
# 这些域名经订阅 302 实测承载 FAST 频道，按需求禁止分配德国/西班牙线路。
FAST_US_DOMAINS = {
    "18f2fbf906cb473e8adbe37026e7e27f.mediatailor.us-east-1.amazonaws.com",
    "1d7f286dfb844497ac68dd9d6eeb6ea6.mediatailor.us-west-2.amazonaws.com",
    "52aad07d9d4f4d479d9b27e08ddf9e8b.mediatailor.us-west-2.amazonaws.com",
    "89514e758f814907be6d14bbc0aa66b7.mediatailor.us-west-2.amazonaws.com",
    "8a4805800dac428ebbf1d3cde0cdcf87.mediatailor.us-west-2.amazonaws.com",
    "99f62fea411048679ce5e233e88f2b95.mediatailor.us-west-2.amazonaws.com",
    "9f8e2ffcd87f4c469be7194e48f84874.mediatailor.us-west-2.amazonaws.com",
    "aenetworks.global.transmit.live",
    "aka-live1050.delivery.roku.com",
    "amg00089-bellmedia-amg00089c16-lg-ca-9432.playouts.now.amagi.tv",
    "amg00089-bellmedia-amg00089c17-lg-ca-9431.playouts.now.amagi.tv",
    "amg00136-wbd-amg00136c10-lg-us-1934.playouts.now.amagi.tv",
    "amg00136-wbd-amg00136c14-lg-us-1937.playouts.now.amagi.tv",
    "amg00136-wbd-amg00136c83-lg-us-9807.playouts.now.amagi.tv",
    "amg00136-wbd-amg00136c9-lg-us-1935.playouts.now.amagi.tv",
    "amg00276-amg00276c21-samsung-gb-5270.playouts.now.amagi.tv",
    "amg00353-amg00353c55-amgplt0023.playout.now3.amagi.tv",
    "amg00353-lionsgatestudio-hersphere-lgus-3vv9h.amagi.tv",
    "amg00793-amg00793c39-vidaa-gb-7932.playouts.now.amagi.tv",
    "amg00793-amg00793c42-vidaa-gb-7814.playouts.now.amagi.tv",
    "amg01314-amg01314c7-distrotv-us-10219.playouts.now.amagi.tv",
    "amg01314-amg01314c8-distrotv-us-10218.playouts.now.amagi.tv",
    "amg01515-amg01515c43-samsung-gb-9038.playouts.now.amagi.tv",
    "amg01753-narrativeentert-greatchristmas-samsunguk-8atls.amagi.tv",
    "amg01753-narrativeentert-greatmovies-samsunguk-7z6eh.amagi.tv",
    "amg02333-pbs-amg02333c10-lg-gb-3238.playouts.now.amagi.tv",
    "amg02333-pbs-amg02333c3-lg-gb-1988.playouts.now.amagi.tv",
    "d11r33s5i066xh.cloudfront.net",
    "d1ak5jijks54h1.cloudfront.net",
    "d1d726ny1vain2.cloudfront.net",
    "d1e9r0b71zfwk7.cloudfront.net",
    "d1em2hga7sgumq.cloudfront.net",
    "d1ieuq3tbxyiyt.cloudfront.net",
    "d1kx9y4yhe8h6h.cloudfront.net",
    "d1s7megtamek6r.cloudfront.net",
    "d1sknsnbkyvie.cloudfront.net",
    "d21xx25clbv3i1.cloudfront.net",
    "d25lps4m0jar17.cloudfront.net",
    "d2irko5f9gt1c5.cloudfront.net",
    "d2v2e5kw14egus.cloudfront.net",
    "d3a6p9masi26ag.cloudfront.net",
    "d3ca4qxsdzlrju.cloudfront.net",
    "d3f4oii5n0oeqi.cloudfront.net",
    "d3hqevbyoxtkoi.cloudfront.net",
    "d3o593mz1glx8d.cloudfront.net",
    "d3pxo1qcgzxtxs.cloudfront.net",
    "d3qwwydnxv5vo9.cloudfront.net",
    "d3ugbz7t7lf3ux.cloudfront.net",
    "d3vmpkkd3o2grv.cloudfront.net",
    "d4whmvwm0rdvi.cloudfront.net",
    "d6ef3usc6d9cl.cloudfront.net",
    "daajvofu4yuzd.cloudfront.net",
    "dai.google.com",
    "dbbg0ax8bgo7d.cloudfront.net",
    "dbrb49pjoymg4.cloudfront.net",
    "dhjd4u7ds8bgi.cloudfront.net",
    "dn7vkzd5khpp3.cloudfront.net",
    "doumbtmvnsp0z.cloudfront.net",
    "dtqutq7lmcchv.cloudfront.net",
    "ec613694ee5049d3b8f30913b619662e.mediatailor.us-west-2.amazonaws.com",
    "epg.provider.plex.tv",
    "ffef67628f584802af88ab884a963471.mediatailor.us-west-2.amazonaws.com",
    "ftv1.b-cdn.net",
    "ipv4.pluto.tv",
    "lonestar-rakuten.amagi.tv",
    "pb-0ix3l1oxmg1fj.akamaized.net",
    "pb-6csswagmy4nat.akamaized.net",
    "pb-6w5xz3ro0hrz5.akamaized.net",
    "pb-77gnnki2avwyv.akamaized.net",
    "pb-7k9tqpp5wqdnj.akamaized.net",
    "pb-clwlfvkqpn19r.akamaized.net",
    "pb-dqygo4og63axy.akamaized.net",
    "pb-fbdfahhani6sz.akamaized.net",
    "pb-ft51qiiwihqtb.akamaized.net",
    "pb-m89wlp8flmjzf.akamaized.net",
    "pb-pskpwdav4v1e3.akamaized.net",
    "pb-rlo4if9lnjthw.akamaized.net",
    "pb-tc97nokxg85ph.akamaized.net",
    "pb-tcsruiaw9dc0i.akamaized.net",
    "pb-usmbvsgwcg8pc.akamaized.net",
    "pb-wmei1j77c66s0.akamaized.net",
    "pb-xp0ozx9lyqeiv.akamaized.net",
    "pb-zjy36qhp8e8cz.akamaized.net",
    "s10host1.localnow.api.cms.amdvids.com",
    "s8host3.localnow.api.cms.amdvids.com",
    "wurlgameshownetwork.global.transmit.live",
}

# --- 优先级 2：西班牙线路判定（只看域名/IP 是否属于西班牙） ---
# 白名单身份不再参与判定：G佬源、C佬推流、PPV、YANG1989 等订阅域名本身
# 不是西班牙域名/IP，按新规则一律不进 Gary_ES.yaml（仍保留在 ALL 中）。
ES_DOMAIN_MARKERS = ("samsungspain", "tracelatinaes", "-es-")


def is_spanish_domain(value: str) -> bool:
    """按域名本身判定是否属于西班牙：.es / *.es 或明确西班牙播控标记。"""
    d = value.lower().lstrip(".")
    return d.endswith(".es") or any(marker in d for marker in ES_DOMAIN_MARKERS)


def is_spanish_ip(value: str, geo_map: dict) -> bool:
    ip = value.split("/")[0]
    info = geo_map.get(ip) or {}
    return (info.get("code") or "").upper() == "ES"

# 国家/地区代码 → 中文名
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
    "EE", "LV", "LT", "LU", "IS", "MT", "CY", "ES",
}

# 域名分类规则：(正则, 地区, 媒体, 线路, 依据)
# PENDING 表示没有可靠依据，最终归美国并标注待验证。
DOMAIN_PATTERNS = [
    (r"mediatailor\.us-(?:west|east)-[0-9]+\.amazonaws\.com$", "美国", "AWS MediaTailor（美国区）", US, "美国区播控源站"),
    (r"mediatailor\.eu-central-1\.amazonaws\.com$", "德国", "AWS MediaTailor（法兰克福区）", DE, "eu-central-1 法兰克福源站"),
    (r"mediatailor\..*amazonaws\.com$", "未知", "AWS MediaTailor（其他区）", PENDING, "区域不明"),
    (r"(?:^|\.)xumo\.com$|\.xumo\.com$|xumo", "美国", "Xumo（NBCU FAST）", US, "Xumo 美国 FAST 平台自有域名"),
    (r"fast\.nbcuni\.com$", "美国", "NBCUniversal FAST", US, "NBCU 美国 FAST 源站"),
    (r"pluto\.tv$|plutotv\.net$", "美国", "Pluto TV", US, "Pluto TV 美国服务自有域名"),
    (r"localnow\.com$|localnow\.api\.cms\.amdvids\.com$", "美国", "Local Now", US, "Local Now 美国服务及 API"),
    (r"delivery\.roku\.com$", "美国", "Roku Channel", US, "Roku 美国 FAST 分发域名"),
    (r"cbsivideo\.com$", "美国", "CBS 视频", US, "CBS 美国视频 CDN"),
    (r"sinclairstoryline\.com$", "美国", "Sinclair 本地频道", US, "Sinclair 美国 FAST 频道"),
    (r"ottavision\.com$", "美国", "Xumo FAST 频道", US, "Xumo 频道制作方分发域名"),
    (r"tiktokcdn-us\.com$", "美国", "TikTok CDN（美国节点）", US, "域名显式标记 -us"),
    (r"tiktok", "全球", "TikTok", PENDING, "共享 CDN，区域不明"),
    (r"amg[0-9]+.*(?:samsung(?:uk|gb)|-gb-|samsunguk)", "英国", "Amagi / Samsung TV Plus UK", DE, "英国播控标记；若在 FAST 实测名单则优先归 US"),
    (r"amg[0-9]+.*(?:samsungspain|tracelatinaes|-es-)", "西班牙", "Amagi / 西班牙 FAST", ES, "西班牙域名标记"),
    (r"amg[0-9]+.*samsung-in-|-in-", "印度", "Amagi / Samsung TV Plus IN", PENDING, "印度播控标记，出口未验证"),
    (r"amg[0-9]+.*(?:lgus|lg-us|-us-|xumo-us|usatodaynews)", "美国", "Amagi / Xumo 美国 FAST", US, "域名含美国播控标记"),
    (r"amg[0-9]+.*(?:lgca|-ca-)", "加拿大", "Amagi / 加拿大 FAST", US, "北美播控标记"),
    (r"amg[0-9]+.*(?:courttv|ewscripps|nbcc7|daznringside|pbsnature)", "美国", "Amagi / 美国 FAST 频道", US, "美国频道制作方"),
    (r"amg[0-9]+.*-trt", "土耳其", "Amagi / TRT", PENDING, "土耳其内容，区域限制不明"),
    (r"samsung(?:uk|gb)|-uk\.a\.run\.app$|-gb(?:-|news)", "英国", "Amagi / 英国 FAST 频道", DE, "域名显式英国播控标记"),
    (r"usatodaynews|samsungus|-lgus(?:-|$)", "美国", "Amagi / 美国 FAST 频道", US, "域名显式美国播控标记"),
    (r"samsungspain|tracelatinaes|-es-|\.es$", "西班牙", "西班牙域名/ccTLD", ES, "域名属于西班牙"),
    (r"(?:\.amagi\.tv|amagi\.tv)", "未知", "Amagi 云端播控", PENDING, "共享播控平台，无明确区域标记"),
    (r"funke\.video$", "德国", "Funke（德国电视平台）", DE, "德国媒体自有 CDN"),
    (r"dwamdstream", "德国", "Deutsche Welle", DE, "德国国际广播源站"),
    (r"-uk\.a\.run\.app$|^jmp2\.uk$", "英国", "英国 IPTV 服务", DE, "英国区域标记"),
    (r"i9\.ee$", "爱沙尼亚", "爱沙尼亚 IPTV", DE, "欧盟区域域名"),
    (r"turnerlive\.warnermediacdn\.com$", "全球", "Warner / Turner", PENDING, "全球分发，区域不明"),
    (r".*vizio\.wurl\.tv$|.*-us\..*wurl", "美国", "Wurl FAST（美国频道）", US, "域名含 -us 标记"),
    (r"wurl\.com$|wurl\.tv$|wurlgameshownetwork", "全球", "Wurl FAST", PENDING, "共享 FAST 分发，区域不明"),
    (r"aenetworks\.global\.transmit\.live$", "美国", "A&E Networks", US, "美国媒体全球播控域名"),
    (r"transmit\.live$", "全球", "Transmit.live（共享播控）", PENDING, "共享播控平台"),
    (r"frequency\.stream$", "全球", "Frequency 流媒体", PENDING, "全球 FAST，区域不明"),
    (r"vevo\.com$", "全球", "Vevo", PENDING, "全球音乐视频 CDN"),
    (r"redbull\.com$", "奥地利", "Red Bull TV", PENDING, "全球服务，无明确出口适配"),
    (r"bestv\.cn$", "中国", "百视通", PENDING, "中国境内源站"),
    (r"fengshows\.cn$", "中国", "风行电视", PENDING, "中国境内源站"),
    (r"yang-1989\.xyz$", "中国", "华语 IPTV / EPG 聚合", PENDING, "华语聚合服务"),
    (r"jdshipin\.com$", "中国", "华语 IPTV 聚合", PENDING, "华语聚合服务"),
    (r"hidns\.vip$", "中国", "华语 IPTV 聚合", PENDING, "华语聚合服务"),
    (r"163189\.xyz$", "中国", "华语 IPTV 聚合", PENDING, "华语聚合服务"),
    (r"quklive", "中国", "华语 IPTV 聚合", PENDING, "华语聚合服务"),
    (r"3691065\.site$", "中国", "华语 IPTV 聚合", PENDING, "华语聚合服务；Q佬归属未确认"),
    (r"kksmg\.com$", "中国", "KKSMG 华语直播", PENDING, "华语直播源站"),
    (r"indevs\.in$", "印度", "华语 IPTV 聚合（印度节点）", PENDING, "亚洲节点，出口适配未验证"),
    (r"cc\.cd$", "中国", "华语 IPTV 聚合", PENDING, "华语聚合服务"),
    (r"indianservers\.st$", "印度", "印度 IPTV", PENDING, "印度源站，出口适配未验证"),
    (r"hinet\.net$|ofiii\.com$", "中国台湾", "Ofiii / HiNet", PENDING, "中国台湾源站"),
    (r"hoy\.tv$|rthk", "中国香港", "香港 IPTV（HOY TV / RTHK）", PENDING, "中国香港源站"),
    (r"tdm\.com\.mo$", "中国澳门", "澳门广播电视 TDM", PENDING, "中国澳门源站"),
    (r"cgtn\.com$", "中国", "CGTN", PENDING, "中国源站，区域策略不明"),
    (r"trt\.com\.tr$", "土耳其", "TRT（土耳其）", PENDING, "土耳其源站"),
    (r"mjh\.nz$", "新西兰", "mjh.nz IPTV 列表", PENDING, "新西兰 IPTV 聚合"),
    (r"ap-southeast-[0-9]+\.amazonaws\.com$", "澳大利亚", "AWS 亚太 API", PENDING, "亚太区域 API"),
    (r"dndnscloud\.ru$", "俄罗斯", "俄罗斯 IPTV", PENDING, "俄罗斯源站"),
    (r"cloudfront\.net$", "全球", "AWS CloudFront（共享 CDN）", PENDING, "全球共享 CDN，不能凭域名判断归属"),
    (r"akamaized\.net$", "全球", "Akamai（共享 CDN）", PENDING, "全球共享 CDN，不能凭域名判断归属"),
    (r"b-cdn\.net$", "全球", "bunny.net CDN", PENDING, "全球共享 CDN"),
    (r"^ads\.|^public\.accessibility\.|^dai\.google\.com$|^www\.samsung\.com$|^init\.avif$|^app\.do$",
     "未知", "非 IPTV 通用域名", PENDING, "来源中包含但非 IPTV 媒体域名"),
    (r"epg\.provider\.plex\.tv$", "全球", "Plex EPG", PENDING, "EPG 服务，无明确出口适配"),
]

DOMAIN_OVERRIDES = {
    "citynewsregional.akamaized.net": ("加拿大", "CityNews Regional", US),
    "abc-iview-mediapackagestreams-2.akamaized.net": ("澳大利亚", "ABC iView", PENDING),
    "ofissaifreepc.akamaized.net": ("中国台湾", "Ofiii / HiNet", PENDING),
    "rally-tv-live.akamaized.net": ("未知", "Rally TV", PENDING),
    "rthktv31-live.akamaized.net": ("中国香港", "香港电台 RTHK", PENDING),
    "rthktv32-live.akamaized.net": ("中国香港", "香港电台 RTHK", PENDING),
    "rthktv33-live.akamaized.net": ("中国香港", "香港电台 RTHK", PENDING),
    "turnerlive.akamaized.net": ("全球", "Warner / Turner", PENDING),
    "vs-hls-push-ww-live.akamaized.net": ("全球", "Warner / Turner", PENDING),
    "unified-ad-segment-cdn-ak-us-east-2.akamaized.net": ("美国", "广告插入 CDN", PENDING),
    "sis-global.prod.samsungtv.plus": ("全球", "Samsung TV Plus", PENDING),
    "hls-beacons-us.xumo.com": ("美国", "Xumo（美国信标/API）", US),
    "keyserver.cloudport.amagi.tv": ("全球", "Amagi 认证服务", PENDING),
    "gvqzylrx77.execute-api.ap-southeast-2.amazonaws.com": ("澳大利亚", "AWS 亚太 API", PENDING),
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
    """返回 (地区, 媒体, 最终线路 US/DE/ES, 依据)。"""
    rtype, value = rule.split(",", 1)
    if rtype in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"):
        domain = value.lower().lstrip(".")
        channel = RESTRICTED_DOMAINS.get(domain)
        if channel:
            return "美国", f"{channel}（受限频道·订阅实测落地域名）", US, "订阅 302 实测，优先级 1"
        if domain in FAST_US_DOMAINS:
            return "美国", "FAST 全系列频道（订阅实测落地域名）", US, "114 个 FAST 频道 302 实测，优先级 1"
        if is_spanish_domain(domain):
            return "西班牙", "西班牙域名（.es 或西班牙播控标记）", ES, "按域名本身判定，优先级 2"

        if domain in DOMAIN_OVERRIDES:
            region, media, line = DOMAIN_OVERRIDES[domain]
            return region, media, line, "显式覆盖"
        for pattern, region, media, line, purpose in DOMAIN_PATTERNS:
            if re.search(pattern, domain):
                return region, media, line, purpose
        return "未知", "待验证", PENDING, "无匹配特征"

    if rtype in ("IP-CIDR", "IP-CIDR6"):
        ip = value.split("/")[0]
        info = geo_map.get(ip) or {}
        if not info and allow_live_geo:
            info = live_geo_lookup(ip)
        code = (info.get("code") or "").upper()
        country = COUNTRY_CN.get(code, info.get("country") or "未知")
        if code in US_CODES:
            return country, "IP 直连（北美节点）", US, "公开 GeoIP 归属北美"
        if code == "ES":
            return country, "IP 直连（西班牙节点）", ES, "公开 GeoIP 归属西班牙，优先级 2"
        if code in EU_CODES:
            return country, "IP 直连（欧洲节点）", DE, "公开 GeoIP 归属欧洲"
        return country, "IP 直连（非美欧节点）", PENDING, "公开 GeoIP 归属非美欧或查询失败"

    return "未知", "待验证", PENDING, "不支持的规则类型"


def final_meta(meta: dict[str, tuple[str, str, str, str]]) -> dict[str, tuple[str, str, str, str]]:
    """把 PENDING 落实为美国线路，并在备注中标注待验证。"""
    out = {}
    for rule, (region, media, line, reason) in meta.items():
        if line == PENDING:
            out[rule] = (region, f"{media}（待验证，保守分配美国线路）", US, reason)
        else:
            out[rule] = (region, media, line, reason)
    return out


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
        lines.append(f"  - {rule} # {region}｜{media}｜{line}")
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
            if "payload:" not in content:
                errors.append(f"{name}: 缺少 payload")
        except Exception as exc:
            errors.append(f"{name}: YAML 解析失败 {exc}")
            continue
        if "\r" in content or not content.endswith("\n"):
            errors.append(f"{name}: 换行符不统一或末尾缺少换行")

        seen = set()
        for raw in content.splitlines():
            s = raw.strip()
            if not s.startswith("- "):
                continue
            m = re.match(r"^-\s+(.+?)\s+#\s+(.+)$", s)
            if not m:
                errors.append(f"{name}: 缺少行内中文备注: {s[:80]}")
                continue
            rule, note = m.group(1).strip(), m.group(2).strip()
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
            parts = [p.strip() for p in note.split("｜")]
            if len(parts) != 3 or parts[2] not in VALID_LINES:
                errors.append(f"{name}: 备注格式/线路码错误: {note}")
                continue
            if not parts[0] or not parts[1]:
                errors.append(f"{name}: 备注缺少地区或媒体: {note}")
            expected = {"Gary_US.yaml": US, "Gary_DE.yaml": DE, "Gary_ES.yaml": ES}.get(name)
            if expected and parts[2] != expected:
                errors.append(f"{name}: 出现非本线路规则 {rule} ({parts[2]})")

    if all(n in parsed for n in ("Gary_ALL.yaml", "Gary_US.yaml", "Gary_DE.yaml", "Gary_ES.yaml")):
        us, de, es = (set(parsed[n]) for n in ("Gary_US.yaml", "Gary_DE.yaml", "Gary_ES.yaml"))
        all_ = set(parsed["Gary_ALL.yaml"])
        for label, a, b in (("US/DE", us, de), ("US/ES", us, es), ("DE/ES", de, es)):
            overlap = a & b
            if overlap:
                errors.append(f"{label} 线路重复规则 {len(overlap)} 条: {sorted(overlap)[:5]}")
        for name, subset in (("Gary_US.yaml", us), ("Gary_DE.yaml", de), ("Gary_ES.yaml", es)):
            if subset - all_:
                errors.append(f"{name}: 存在不在总库中的规则 {sorted(subset - all_)[:5]}")
        if not all_:
            errors.append("Gary_ALL.yaml: payload 为空")
    return errors


def parent_child_conflicts(files: dict[str, str]) -> list[tuple[str, str]]:
    """检查父子域名被分到不同线路造成的实际匹配冲突。"""
    import yaml  # type: ignore
    owner = {}
    for name, code in (("Gary_US.yaml", US), ("Gary_DE.yaml", DE), ("Gary_ES.yaml", ES)):
        for rule in yaml.safe_load(files[name])["payload"]:
            rtype, value = rule.split(",", 1)
            if rtype == "DOMAIN-SUFFIX":
                owner[value] = code
    conflicts = []
    for child, ccode in owner.items():
        for parent, pcode in owner.items():
            if child != parent and child.endswith("." + parent) and ccode != pcode:
                conflicts.append((child, parent))
    return conflicts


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
        sources, hashes = {}, {}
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
        meta = final_meta({r: classify(r, geo_map, not args.no_live_geo) for r in combined})

        now = datetime.now(timezone(timedelta(hours=8)))
        stamp = now.strftime("%Y-%m-%d %H:%M:%S %z")
        common_header = [
            "# 本文件由 scripts/build_iptv_rules.py 自动生成，请勿手动编辑。",
            f"# 生成时间: {stamp}",
            f"# 来源1 SHA-256: {hashes['gary']}",
            f"# 来源2 SHA-256: {hashes['cathy']}",
            "# 优先级: 受限频道与 FAST 全系列→US；ES 仅按西班牙域名/IP 判定；无依据→US 并在备注标注待验证。",
            "# 备注格式: 地区｜媒体/频道｜线路码（US/DE/ES）；线路判定含订阅实测与推断，未虚构测速结果。",
        ]

        us_rules = [r for r in combined if meta[r][2] == US]
        de_rules = [r for r in combined if meta[r][2] == DE]
        es_rules = [r for r in combined if meta[r][2] == ES]
        pending_count = sum(1 for r in combined if "待验证" in meta[r][1])

        files = {
            "Gary_ALL.yaml": build_payload(
                combined, meta,
                ["# Gary_ALL.yaml — 全部 IPTV 规则去重总库"] + common_header + [
                    f"# 来源规则数: {len(rules_gary)} + {len(rules_cathy)} = {len(rules_gary) + len(rules_cathy)}",
                    f"# 精确重复: {dedup_info['exact_dups']}；包含关系去重: {dedup_info['containment_dups']}；最终规则数: {len(combined)}",
                    "# 说明: 总库包含全部有效规则；US/DE/ES 三库为互斥子集。",
                ],
            ),
            "Gary_US.yaml": build_payload(
                us_rules, meta,
                ["# Gary_US.yaml — 美国线路 IPTV 规则"] + common_header + [
                    f"# 规则数: {len(us_rules)}；与 Gary_DE.yaml / Gary_ES.yaml 互斥。",
                    "# 收录依据: 受限频道、FAST 全系列实测落地域名、美国区源站、北美 IP；无依据者保守归 US 并标注待验证。",
                ],
            ),
            "Gary_DE.yaml": build_payload(
                de_rules, meta,
                ["# Gary_DE.yaml — 德国线路 IPTV 规则"] + common_header + [
                    f"# 规则数: {len(de_rules)}；与 Gary_US.yaml / Gary_ES.yaml 互斥。",
                    "# 收录依据: 欧洲区源站、欧洲 IP（不含西班牙 IP）、欧洲媒体自有域名。",
                ],
            ),
            "Gary_ES.yaml": build_payload(
                es_rules, meta,
                ["# Gary_ES.yaml — 西班牙线路 IPTV 规则（仅西班牙域名/IP）"] + common_header + [
                    f"# 规则数: {len(es_rules)}；与 Gary_US.yaml / Gary_DE.yaml 互斥。",
                    "# 判定标准: 域名后缀 .es / 西班牙播控标记（samsungspain / tracelatinaes / -es-），",
                    "# 或公开 GeoIP country_code=ES 的直连 IP。白名单身份不参与判定。",
                ],
            ),
        }

        errors = validate_files(files)
        errors += [f"父子域名跨线路冲突 {a} / {b}" for a, b in parent_child_conflicts(files)]

        # 专项检查 1：受限频道必须全部进入 US，且不在 DE/ES
        us_set, de_set, es_set = set(us_rules), set(de_rules), set(es_rules)
        for domain, channel in RESTRICTED_DOMAINS.items():
            rule = f"DOMAIN-SUFFIX,{domain}"
            if rule not in combined:
                errors.append(f"受限频道 {channel}: 域名 {domain} 未出现在总库")
            elif rule not in us_set or rule in de_set or rule in es_set:
                errors.append(f"受限频道 {channel}: 未正确分配至 US")

        # 专项检查 2：FAST 实测域名禁止进入 DE/ES
        for domain in FAST_US_DOMAINS:
            rule = f"DOMAIN-SUFFIX,{domain}"
            if rule in combined and (rule in de_set or rule in es_set):
                errors.append(f"FAST 域名进入非美国线路: {domain}")

        # 专项检查 3：ES 库每条必须是西班牙域名或西班牙 IP
        for rule in es_rules:
            rtype, value = rule.split(",", 1)
            if rtype in ("IP-CIDR", "IP-CIDR6"):
                if not is_spanish_ip(value, geo_map):
                    errors.append(f"ES 库出现非西班牙 IP: {value}")
            elif not is_spanish_domain(value):
                errors.append(f"ES 库出现非西班牙域名: {value}")

        # 反向检查：总库中所有西班牙域名/IP 必须全部进入 ES（受限频道/FAST 优先规则除外）
        missing_es = []
        for rule in combined:
            rtype, value = rule.split(",", 1)
            spanish = (rtype in ("IP-CIDR", "IP-CIDR6") and is_spanish_ip(value, geo_map)) or (
                rtype in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD") and is_spanish_domain(value)
            )
            if spanish and rule in us_set | de_set:
                missing_es.append(rule)
        if missing_es:
            errors.append(f"西班牙域名/IP 未进入 ES: {missing_es[:10]}")

        if errors:
            raise ValueError("校验失败:\n" + "\n".join(errors[:40]))

        changed = False
        for name, content in files.items():
            target = root / name
            if not target.exists() or target.read_text(encoding="utf-8") != content:
                changed = True
            (work / name).write_text(content, encoding="utf-8")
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
                "pending": pending_count, "exact_dups": dedup_info["exact_dups"],
                "containment_dups": dedup_info["containment_dups"],
            },
        }
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps(new_state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        media_counter = Counter((m[0], m[1]) for m in meta.values())
        media_lines = "\n".join(
            f"| {region} | {media} | {count} |" for (region, media), count in media_counter.most_common(30)
        )
        restricted_rows = "\n".join(
            f"| {channel} | `{domain}` | {'US' if f'DOMAIN-SUFFIX,{domain}' in us_set else '未分配'} | "
            f"{'通过' if f'DOMAIN-SUFFIX,{domain}' in us_set and f'DOMAIN-SUFFIX,{domain}' not in de_set | es_set else '失败'} |"
            for domain, channel in RESTRICTED_DOMAINS.items()
        )
        es_rows = "\n".join(
            f"| `{r.split(',', 1)[1]}` | {meta[r][1]} | ES |"
            for r in sorted(es_rules, key=rule_sort_key)
        )
        # 仅用于报告说明：此前按白名单进入 ES、但按新标准不属于西班牙域名/IP 的域名。
        former_es_domains = [
            "tgbot-sub.sharewithyou.dpdns.org", "events.waastudios.dpdns.org",
            "ppv.1688848.xyz", "epg.yang-1989.xyz", "iptv.yang-1989.xyz",
            "migu.yang-1989.xyz",
        ]
        former_es_rows = "\n".join(
            f"| `{d}` | {'US' if f'DOMAIN-SUFFIX,{d}' in us_set else 'DE' if f'DOMAIN-SUFFIX,{d}' in de_set else '仅总库'} | 非西班牙域名/IP |"
            for d in former_es_domains
        )
        fast_in_de = sum(1 for d in FAST_US_DOMAINS if f"DOMAIN-SUFFIX,{d}" in de_set)
        fast_in_es = sum(1 for d in FAST_US_DOMAINS if f"DOMAIN-SUFFIX,{d}" in es_set)

        report = f"""# IPTV 规则库更新报告

- 生成时间：{stamp}
- 来源一：{SOURCE_URLS['gary']}
- 来源一 SHA-256：`{hashes['gary']}`
- 来源二：{SOURCE_URLS['cathy']}
- 来源二 SHA-256：`{hashes['cathy']}`

## 规则数量统计

| 项目 | 数量 |
| --- | --- |
| 来源一规则数 | {len(rules_gary)} |
| 来源二规则数 | {len(rules_cathy)} |
| 原始合计 | {len(rules_gary) + len(rules_cathy)} |
| 精确重复去除 | {dedup_info['exact_dups']} |
| 域名包含关系去重 | {dedup_info['containment_dups']} |
| Gary_ALL.yaml 总库 | {len(combined)} |
| Gary_US.yaml | {len(us_rules)} |
| Gary_DE.yaml | {len(de_rules)} |
| Gary_ES.yaml | {len(es_rules)} |
| 其中标注"待验证"的规则 | {pending_count} |
| US / DE / ES 两两重复规则 | 0 |

包含关系去重明细：{', '.join(f'`{a}` → `{b}`' for a, b in dedup_info['containment_pairs']) or '无'}。

## 识别出的媒体及地区（前 30 类）

| 国家/地区 | 媒体/平台 | 规则数 |
| --- | --- | --- |
{media_lines}

## 受限频道专项检查（优先级 1）

检查依据：对 G佬源订阅逐个频道执行 HTTP 302 追踪，记录最终播放主机；不做推测。

| 受限频道 | 订阅实测落地域名 | 最终线路 | 结果 |
| --- | --- | --- | --- |
{restricted_rows}

FAST 全系列：对订阅中 `Shows - FAST` / `Documentaries - FAST` / `Lifestyles - FAST` 共 114 个频道全量追踪，得到 {len(FAST_US_DOMAINS)} 个落地域名，全部锁定 US；落入 DE 的数量 {fast_in_de}，落入 ES 的数量 {fast_in_es}，均应为 0。
说明：该订阅中不存在名为 `Sports - FAST` 的分组，体育频道位于 `Sports - NA/EU/OC` 分组；未按"含 Sports 字样"扩大强制 US 范围，避免把非 FAST 频道错误迁移。如需要可另行提供 Sports FAST 频道清单。

## 西班牙域名/IP 专项检查（优先级 2）

判定标准已按最新要求调整：**只看域名/IP 是否属于西班牙**，白名单身份既不是充分条件也不是必要条件。

- 西班牙域名：`.es` / `*.es` ccTLD，或含 `samsungspain` / `tracelatinaes` / `-es-` 播控标记。
- 西班牙 IP：公开 GeoIP `country_code = ES` 的直连 IP（本地 `data/ip_geo.json` 固化实测结果）。

### 进入 Gary_ES.yaml 的规则（共 {len(es_rules)} 条）

| 域名/IP | 判定依据 | 线路 |
| --- | --- | --- |
{es_rows}

### 已移出 ES 的订阅域名（非西班牙域名/IP，仅作说明）

| 域名 | 当前线路 | 移出原因 |
| --- | --- | --- |
{former_es_rows}

说明：这些域名虽属 G佬源 / C佬推流 / PPV / YANG1989 等订阅来源，但域名本身不是西班牙域名，也不是西班牙 IP。按新规则不得占用西班牙线路，已改由美国线路承载（仍保留在 ALL 总库中）。受限频道与 FAST 实测域名仍优先走美国线路；当前西班牙域名/IP 与这两类无交集。

## 线路划分依据与真实性声明

本次**没有实际线路测速条件**。除受限频道与 FAST 的订阅 HTTP 302 实测、以及公开 GeoIP 归属数据外，其余分配均为基于域名语义、区域化源站标记和网络架构的推断，已在对应规则备注中标注"待验证"，不包含任何虚构的延迟、带宽或丢包数据。

- **US**：受限频道、FAST 实测域名、美国区源站、北美 IP、美国平台自有域名；以及所有缺乏可靠依据、按保守策略处理的规则（含非西班牙的订阅域名）。
- **DE**：欧洲区源站（`eu-central-1`）、欧洲 IP（不含西班牙 IP）、欧洲媒体自有域名；受限频道与 FAST 域名已排除。
- **ES**：仅西班牙域名（`.es` ccTLD 或西班牙播控标记）与 GeoIP 归属西班牙的 IP；不因白名单身份分配。
- 三库域名层面互斥，父子域名不得跨线路分裂。

## 校验结果

- YAML 语法与 Stash rule-provider 结构：通过（`yaml.safe_load`，payload 为规则字符串列表，行内备注被 YAML 正确忽略）。
- 规则语法、IP 网段合法性：通过。
- 每条规则行内中文备注 `地区｜媒体｜线路码`：通过。
- Gary_ALL.yaml 无重复规则；US / DE / ES 两两重复规则：0 条。
- 三个子库均为总库子集；父子域名跨线路冲突：0。
- 受限频道全部进入 US、FAST 域名未进入 DE/ES：通过。
- ES 库每条均为西班牙域名/IP，且总库中西班牙域名/IP 全部进入 ES：通过。
- 本次四个规则文件是否发生内容变化：{'是' if changed else '否'}；仅在全部校验通过且内容变化时提交。
"""
        report_path = root / REPORT_REL
        report_path.write_text(report, encoding="utf-8")
        if error_path.exists():
            error_path.unlink()

        print(json.dumps({
            "changed": changed,
            "source_gary": len(rules_gary), "source_cathy": len(rules_cathy),
            "all": len(combined), "us": len(us_rules), "de": len(de_rules), "es": len(es_rules),
            "pending": pending_count, "validation": "passed",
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
