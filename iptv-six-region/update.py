#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""主入口：下载五源→哈希比对→(有变化)解析→决策→生成→验证→记录哈希。
本地与 GitHub Actions 共用同一套逻辑。"""
import hashlib, json, re, ipaddress, sys, urllib.request, time
from collections import defaultdict
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
CACHE = BASE / "cache"; STATE = BASE / "state"; REPORTS = BASE / "reports"
for d in (CACHE, STATE, REPORTS): d.mkdir(parents=True, exist_ok=True)

SOURCES = {
 "plutotv":"https://raw.githubusercontent.com/BuddyChewChew/app-m3u-generator/refs/heads/main/playlists/plutotv_all.m3u",
 "streamline":"https://cdn.jsdelivr.net/gh/streamline-iptv/iptv-playlists@dist/categories/sports.m3u",
 "iptvorg":"https://iptv-org.github.io/iptv/categories/sports.m3u",
 "samsung":"https://raw.githubusercontent.com/BuddyChewChew/app-m3u-generator/refs/heads/main/playlists/samsungtvplus_all.m3u",
 "xumo":"https://raw.githubusercontent.com/BuddyChewChew/xumo-playlist-generator/refs/heads/main/playlists/xumo_playlist.m3u",
}
GROUP2CC = {"United States":"us","Canada":"ca","United Kingdom":"gb","Germany":"de","Spain":"es",
 "France":"fr","Italy":"it","Denmark":"dk","Sweden":"se","Norway":"no","Chile":"cl","Mexico":"mx",
 "Argentina":"ar","Brazil":"br","India":"in","Switzerland":"ch","Austria":"at","South Korea":"kr"}
ATTR_RE = re.compile(r'([\w-]+)="([^"]*)"')

def log(msg):
    print(f"[{datetime.now(timezone.utc).strftime('%H:%M:%S')}Z] {msg}", flush=True)

def download_all():
    """下载五个源到 cache，返回 {key: sha256}。失败抛出。"""
    hashes = {}
    for key, url in SOURCES.items():
        last = None
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 iptv-stash-bot"})
                with urllib.request.urlopen(req, timeout=90) as r:
                    data = r.read()
                if len(data) < 1000:
                    raise ValueError(f"内容过短 {len(data)}B")
                (CACHE / f"{key}.m3u").write_bytes(data)
                hashes[key] = hashlib.sha256(data).hexdigest()
                log(f"下载 {key}: {len(data)}B sha256={hashes[key][:16]}")
                break
            except Exception as e:
                last = e
                log(f"下载 {key} 第{attempt+1}次失败: {e}")
                time.sleep(2)
        else:
            raise RuntimeError(f"下载失败 {key}: {last}")
    return hashes

def parse_m3u():
    """返回 {src: {channels:[...]}}。"""
    result = {}
    for key in SOURCES:
        text = (CACHE / f"{key}.m3u").read_text(encoding="utf-8", errors="replace")
        channels, cur = [], None
        for raw in text.splitlines():
            line = raw.strip().lstrip("\ufeff")
            if line.startswith("#EXTINF"):
                attrs = {k:v for k,v in ATTR_RE.findall(line)}
                name = line.rsplit(",",1)[1].strip() if "," in line else ""
                cur = {"name":name,"tvg_id":attrs.get("tvg-id",""),
                       "tvg_name":attrs.get("tvg-name",""),"tvg_logo":attrs.get("tvg-logo",""),
                       "group":attrs.get("group-title",""),"tvg_country":attrs.get("tvg-country",""),
                       "tvg_language":attrs.get("tvg-language",""),"urls":[]}
                channels.append(cur)
            elif line and not line.startswith("#"):
                try:
                    from urllib.parse import urlparse
                    p = urlparse(line); h = p.hostname
                    port = p.port
                    is_ip = False
                    try: ipaddress.ip_address(h); is_ip = True
                    except (ValueError, TypeError): pass
                    if h and cur is not None:
                        cur["urls"].append({"host":h.lower(),"port":port,"is_ip":is_ip})
                except Exception: pass
        result[key] = channels
    return result

def cc_of(ch, src):
    if src == "iptvorg":
        m = re.search(r"\.([a-z]{2})(?:@|$)", ch["tvg_id"]); return m.group(1) if m else ""
    if src == "streamline": return (ch.get("tvg_country") or "").lower()
    if src == "xumo": return "us"
    if src in ("samsung","plutotv"): return GROUP2CC.get(ch["group"], "")
    return ""
def build_hosts(parsed):
    hosts = defaultdict(lambda: defaultdict(list))
    for src, channels in parsed.items():
        for ch in channels:
            cc = cc_of(ch, src)
            for u in ch["urls"]:
                if u["host"] and cc:
                    hosts[u["host"]][cc].append((ch["name"], ch["tvg_id"]))
    return hosts

def stats(parsed, hosts, decisions):
    ch_count = {k:len(v) for k,v in parsed.items()}
    url_count = {k:sum(len(c["urls"]) for c in v) for k,v in parsed.items()}
    return {"channels":ch_count,"urls":url_count,"unique_hosts":len(hosts),
            "decisions":sum(len(v) for v in decisions.values())}

def main():
    force = "--force" in sys.argv
    offline = "--offline" in sys.argv
    log("开始 IPTV 规则库更新")
    if offline:
        hashes = {}
        for key in SOURCES:
            hashes[key] = hashlib.sha256((CACHE/f"{key}.m3u").read_bytes()).hexdigest()
        log("离线模式：使用本地缓存")
    else:
        hashes = download_all()
    prev_path = STATE / "hashes.json"
    prev = json.loads(prev_path.read_text(encoding="utf-8")) if prev_path.exists() else {}
    changed = force or not prev or any(prev.get(k,{}).get("sha256") != v for k,v in hashes.items())
    if not changed:
        log("五个源文件哈希均未变化，任务结束")
        return 0
    log("检测到源文件变化(或强制模式)，开始重新生成")
    parsed = parse_m3u()
    hosts = build_hosts(parsed)
    (BASE / "parsed.json").write_text(
        json.dumps({k:{"channels":v} for k,v in parsed.items()}, ensure_ascii=False), encoding="utf-8")
    log(f"解析: {stats(parsed,hosts,{})}")
    import subprocess
    for script in ("decide.py","gen_yaml.py","validate.py"):
        log(f"运行 {script}")
        r = subprocess.run([sys.executable, str(BASE/script)], capture_output=True, text=True)
        print(r.stdout, flush=True)
        if r.returncode != 0:
            log(f"[中止] {script} 失败: {r.stderr[:500]}")
            return 1
    decisions = json.loads((BASE/"decisions.json").read_text(encoding="utf-8"))
    manifest = json.loads((REPORTS/"manifest.json").read_text(encoding="utf-8"))
    st = stats(parsed, hosts, decisions)
    st["manifest"] = manifest
    st["hashes"] = {k:v[:16] for k,v in hashes.items()}
    (REPORTS/"report.json").write_text(json.dumps(st,ensure_ascii=False,indent=1),encoding="utf-8")
    out = {k:{"url":url,"sha256":hashes[k]} for k,url in SOURCES.items()}
    prev_path.write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
    log("完成并已更新哈希记录")
    return 0

if __name__ == "__main__":
    sys.exit(main())
