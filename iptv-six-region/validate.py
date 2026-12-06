#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""规则库验证：YAML 语法、规则类型、IP 格式、跨文件重复、注释完整。"""
import json, sys, ipaddress
from pathlib import Path
import yaml

BASE = Path(__file__).resolve().parent
FILES = ["IPTV_US.yaml","IPTV_DE.yaml","IPTV_ES.yaml","IPTV_HK.yaml","IPTV_TW.yaml","IPTV_JP.yaml"]
VALID_TYPES = {"DOMAIN","DOMAIN-SUFFIX","DOMAIN-KEYWORD","IP-CIDR","IP-CIDR6","IP-ASN"}
errors = []
seen = {}
counts = {}

for fn in FILES:
    txt = (BASE / fn).read_text(encoding="utf-8")
    try:
        data = yaml.safe_load(txt)
    except Exception as e:
        errors.append(f"{fn}: YAML解析失败 {e}"); continue
    if not isinstance(data, dict) or "payload" not in data:
        errors.append(f"{fn}: 缺少 payload"); continue
    payload = data["payload"] or []
    counts[fn] = len(payload)
    lines = txt.splitlines()
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("- ") and "," in s:
            prev = lines[i-1].strip() if i > 0 else ""
            if not prev.startswith("# "):
                errors.append(f"{fn}:L{i+1} 规则缺少注释: {s}")
    for rule in payload:
        if not isinstance(rule, str) or "," not in rule:
            errors.append(f"{fn}: 无效规则 {rule}"); continue
        rtype, val = rule.split(",", 1)
        if rtype not in VALID_TYPES:
            errors.append(f"{fn}: 无效类型 {rtype}")
        if rtype in ("IP-CIDR","IP-CIDR6"):
            ip = val.split("/")[0]
            try: ipaddress.ip_address(ip)
            except ValueError: errors.append(f"{fn}: 非法IP {val}")
        if "/" in val and rtype.startswith("DOMAIN"):
            errors.append(f"{fn}: DOMAIN规则含斜杠 {rule}")
        key = rule
        if key in seen:
            errors.append(f"{fn}: 跨文件重复 {rule} (已在 {seen[key]})")
        else:
            seen[key] = fn

print("=== 验证结果 ===")
for fn, n in counts.items():
    print(f"  {fn:16s} {n:4d} 条")
print(f"  唯一规则总数: {len(seen)}")
if errors:
    print(f"\n[FAIL] 发现 {len(errors)} 个问题:")
    for e in errors[:50]: print("  -", e)
    sys.exit(1)
else:
    print("\n[PASS] YAML语法 / 规则类型 / IP格式 / 跨文件互斥 / 注释完整性 全部通过")
