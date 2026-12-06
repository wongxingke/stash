#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 decisions.json 生成六个 Stash 规则库 YAML。"""
import json
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
CC_NAME = {"us":"美国","de":"德国","es":"西班牙","hk":"香港","tw":"台湾","jp":"日本"}
FILES = {"us":"IPTV_US.yaml","de":"IPTV_DE.yaml","es":"IPTV_ES.yaml",
         "hk":"IPTV_HK.yaml","tw":"IPTV_TW.yaml","jp":"IPTV_JP.yaml"}

HEADER = """# -*- coding: utf-8 -*-
# IPTV {cn} 播放域名规则库 (Stash / Clash Rule Provider)
# 地区: {cc} | 生成时间: {ts} (UTC)
# 数据来源: Pluto TV / Streamline Sports / IPTV-org Sports / Samsung TV Plus / Xumo Play
# 归属依据: 频道所属国家(媒体品牌/频道ID/运营商) + 域名投票纯度 + 共享基础设施排除
# 规则数: {n}
# 说明: 仅收录可可靠归属本地区的域名/IP；共享CDN父域与跨国共用域名不归属任何地区。
#       香港/台湾/日本在五个源中无对应频道，文件为空属正常。
payload:
"""

def main():
    decisions = json.loads((BASE / "decisions.json").read_text(encoding="utf-8"))
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    manifest = {}
    (BASE / "reports").mkdir(parents=True, exist_ok=True)
    for cc, fn in FILES.items():
        items = decisions.get(cc, {})
        lines = [HEADER.format(cn=CC_NAME[cc], cc=cc.upper(), ts=ts, n=len(items))]
        if not items:
            lines.append("  # 当前五个订阅源中无本地区频道，规则库为空。\n")
        for host, v in sorted(items.items()):
            note = f"{CC_NAME[cc]} | {v['media']} | {v['channels']}"
            rule = f"{v['type']},{host}"
            note = note.replace("\n", " ")
            lines.append(f"  # {note}\n  - {rule}\n")
        (BASE / fn).write_text("".join(lines), encoding="utf-8")
        manifest[cc] = {"file": fn, "count": len(items)}
    (BASE / "reports" / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    for cc, m in manifest.items():
        print(f"{m['file']:16s} {m['count']:4d} 条")

if __name__ == "__main__":
    main()
