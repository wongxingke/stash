#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""域名归属决策引擎。本地与 GitHub Actions 共用。"""
import json, re, ipaddress
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent
TARGETS = ("us", "de", "es", "hk", "tw", "jp")
CC_NAME = {"us":"美国","de":"德国","es":"西班牙","hk":"香港","tw":"台湾","jp":"日本"}

GROUP2CC = {"United States":"us","Canada":"ca","United Kingdom":"gb","Germany":"de",
 "Spain":"es","France":"fr","Italy":"it","Denmark":"dk","Sweden":"se","Norway":"no",
 "Chile":"cl","Mexico":"mx","Argentina":"ar","Brazil":"br","India":"in","Switzerland":"ch",
 "Austria":"at","South Korea":"kr"}

BLOCK = {"jmp2.uk","ipv4.pluto.tv","dai.google.com","a-cdn.klowdtv.com",
 "88.212.15.50","45.134.141.161","31.148.48.15","r.eu.cdn-redge.media","r.il.cdn-redge.media"}
BLOCK_SUFFIX = (".cloudfront.net", ".akamaized.net", ".amagi.tv", ".wurl.com", ".wurl.tv",
 ".transmit.live", ".pluto.tv", ".cdn-redge.media", ".otteravision.com", ".zype.com",
 ".cdn77.org", ".wowza.com", ".streamlock.net", ".frequency.stream", ".getpublica.com",
 ".lura.app", ".pontiscloud.com", ".boldmss.com", ".smartplaytv.in", ".vgcdn.net")
CDN_SUB_ALLOW = (".cloudfront.net", ".akamaized.net", ".amagi.tv", ".wurl.tv", ".wurl.com", ".transmit.live")

LATAM_SIGNAL = re.compile(r"latin\s*america|panregional|argentina|colombia|mexico|south\b|brazil|chile|peru|uruguay|español|en espanol", re.I)
OVERSEAS_SIGNAL = re.compile(r"emea|samsung-au|samsung-nz|samsunguk|samsung-uk|-uk-|samsung-it|poland|worldwide|australia|new.?zealand|samsung-ca|samsung-br|samsung-mx|scl-\d+-eu|scl-\d+-gb|global\.transmit\.live|\.global\.", re.I)

FORCE = {
 "live-content.xumo.com":("us","Xumo Play","Xumo Play 系列频道(72)","DOMAIN-SUFFIX"),
 "rpn.bozztv.com":("us","RPN / TVS","TVS Bowling、Boxing、Classic 等美国体育频道","DOMAIN-SUFFIX"),
 "tvsen6.aynaott.com":("us","Ayna OTT","Golf Channel US、Marquee、NFL Network、beIN USA","DOMAIN-SUFFIX"),
 "tvsen7.aynascope.net":("us","Ayna OTT","ESPN US、Fox Sports 2","DOMAIN-SUFFIX"),
 "tvsen5.aynascope.net":("us","Ayna OTT","Willow","DOMAIN-SUFFIX"),
 "85.237.89.160":("us","ESPN / FOX","ESPN、ESPN2、ESPNU、Fox Sports 1 美国版","IP-CIDR"),
 "168.228.44.241":("us","ESPN","ESPN Deportes HD","IP-CIDR"),
 "23.237.104.106":("us","NBA","NBA TV","IP-CIDR"),
 "107.167.16.138":("us","Fubo","Fubo Sports Network HD","IP-CIDR"),
 "30a-tv.com":("us","30A TV","30A Golf Kingdom","DOMAIN-SUFFIX"),
 "ottcms.weathergroup.com":("us","Weather Group","Local Now","DOMAIN-SUFFIX"),
 "live-manifest.production-public.tubi.io":("us","Tubi / FOX","Fox Deportes","DOMAIN-SUFFIX"),
 "94.130.48.67":("de","Sky Sport 德国","Sky Sport F1/Golf/Mix/News/Tennis/Top Event","IP-CIDR"),
 "mts1.iptv-playoutcenter.de":("de","More Than Sports TV","More Than Sports TV","DOMAIN-SUFFIX"),
 "3catdirectes.cat":("es","3Cat (加泰罗尼亚)","Esport3、Esport3 Originals","DOMAIN-SUFFIX"),
 "rtve.es":("es","RTVE 西班牙国家台","Teledeporte","DOMAIN-SUFFIX"),
 "90.163.85.113":("es","Real Madrid TV","Real Madrid TV","IP-CIDR"),
 "live.enfoque.media":("es","Vinx TV","Vinx TV","DOMAIN-SUFFIX"),
 "rmtv.akamaized.net":("es","Real Madrid TV","Real Madrid TV / English","DOMAIN-SUFFIX"),
}

def cc_of(ch, src):
    if src == "iptvorg":
        m = re.search(r"\.([a-z]{2})(?:@|$)", ch["tvg_id"])
        return m.group(1) if m else ""
    if src == "streamline":
        return (ch.get("tvg_country") or "").lower()
    if src == "xumo":
        return "us"
    if src in ("samsung", "plutotv"):
        return GROUP2CC.get(ch["group"], "")
    return ""

def is_ip(h):
    try: ipaddress.ip_address(h); return True
    except ValueError: return False

def load_hosts():
    parsed = json.loads((BASE / "parsed.json").read_text(encoding="utf-8"))
    hosts = defaultdict(lambda: defaultdict(list))
    for src, d in parsed.items():
        for ch in d["channels"]:
            cc = cc_of(ch, src)
            for u in ch["urls"]:
                h = u["host"]
                if h and cc:
                    hosts[h][cc].append((ch["name"], ch["tvg_id"]))
    return parsed, hosts

def decide(host, votes):
    if host in BLOCK:
        return None
    pairs = [(n, t) for ns in votes.values() for (n, t) in ns]
    all_names = [n for (n, t) in pairs]
    all_signals = " ".join(n + " " + t for (n, t) in pairs)
    if host in FORCE:
        cc, media, chnote, rtype = FORCE[host]
        return (cc, media, chnote, rtype)
    for fh, (cc, media, chnote, rtype) in FORCE.items():
        if fh.endswith(".cat") or fh.endswith(".es"):
            if host.endswith("." + fh):
                return (cc, media, chnote, rtype)
    if OVERSEAS_SIGNAL.search(host) or OVERSEAS_SIGNAL.search(all_signals):
        return None
    if all(LATAM_SIGNAL.search(n) for n in all_names):
        return None
    if LATAM_SIGNAL.search(all_signals) and len(pairs) <= 3:
        return None
    countries = [c for c in votes if c]
    if len(countries) != 1:
        return None
    cc = countries[0]
    if cc not in TARGETS:
        return None
    if host in {s.lstrip('.') for s in BLOCK_SUFFIX}:
        return None
    is_cdn_sub = any(host.endswith(s) for s in CDN_SUB_ALLOW)
    if any(host.endswith(s) for s in BLOCK_SUFFIX) and not is_cdn_sub:
        return None
    names = sorted(set(all_names))
    chnote = "、".join(names[:4]) + (f" 等{len(names)}频道" if len(names) > 4 else "")
    media = guess_media(host, names, is_cdn_sub)
    rtype = "IP-CIDR" if is_ip(host) else "DOMAIN-SUFFIX"
    return (cc, media, chnote, rtype)

def guess_media(host, names, is_cdn_sub):
    s = " ".join(names).lower()
    if len(names) > 10:
        if "xumo" in host or "cloudfront" in host: return "Xumo/Pluto 多频道分发"
        if "akamaized" in host: return "Akamai 多频道分发"
        if "amagi" in host: return "Amagi 多频道分发"
        return "未知媒体多频道分发"
    if "usa network" in s: return "USA Network"
    if "monster jam" in s: return "Monster Jam"
    if "glory" in s: return "GLORY Kickboxing"
    if "pfl" in s: return "PFL MMA"
    if "shop" in s or "qvc" in s or "hsn" in s: return "购物频道"
    if "nascar" in s: return "NASCAR"
    if "ufc" in s: return "UFC"
    if "mlb" in s: return "MLB"
    if "pbs" in s: return "PBS"
    if "xumo" in host: return "Xumo Play"
    if "espn" in s: return "ESPN"
    if "fox" in s: return "FOX Sports"
    if "nba" in s: return "NBA"
    if "bein" in s: return "beIN Sports"
    if "sky" in s: return "Sky Sport"
    if "tnt" in s: return "TNT Sports"
    if "nhl" in s: return "NHL"
    if "pga" in s or "golf" in s: return "高尔夫频道"
    if "wpt" in s or "poker" in s: return "World Poker Tour"
    if "amagi" in host: return "Amagi 分发"
    if "akamaized" in host: return "Akamai 分发"
    if "cloudfront" in host: return "Xumo/Pluto 分发"
    if is_cdn_sub: return "未知媒体"
    return "未知媒体"

def main():
    parsed, hosts = load_hosts()
    decisions = {}
    for host, votes in hosts.items():
        r = decide(host, votes)
        if r:
            decisions[host] = r
    PARENT_MERGE = {"3catdirectes.cat"}
    for parent in PARENT_MERGE:
        subs = [h for h in decisions if h.endswith("." + parent)]
        if subs:
            cc, media, chnote, rtype = decisions[subs[0]]
            for s in subs: del decisions[s]
            decisions[parent] = (cc, media, chnote, rtype)
    out = {}
    for host,(cc,media,chnote,rtype) in decisions.items():
        out.setdefault(cc, {})[host] = {"media":media,"channels":chnote,"type":rtype}
    (BASE / "decisions.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for cc in TARGETS:
        items = out.get(cc, {})
        print(f"\n=== {CC_NAME[cc]} ({cc}) 规则数={len(items)} ===")
        for h,v in sorted(items.items()):
            print(f"  {v['type']:14s} {h:52s} | {v['media']} | {v['channels'][:42]}")
    print(f"\n总计: {sum(len(out.get(c,{})) for c in TARGETS)}")

if __name__ == "__main__":
    main()
