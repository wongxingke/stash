# IPTV 规则库更新报告

- 生成时间：2026-12-06 22:25:36 +0800
- 来源一：https://raw.githubusercontent.com/marcuccilli/gary/refs/heads/main/iptv_clash.yaml
- 来源一 SHA-256：`cf6f341f674a7b4dbc60343c19889cac360f56622ec6f4a8298691cd48e1422f`
- 来源二：https://raw.githubusercontent.com/marcuccilli/Cathy/refs/heads/main/cathy_clash.yaml
- 来源二 SHA-256：`83ebb163066edb8922d21f50b3f26fc82ebf41850a28bd3953b4dd0528cedfb9`

## 规则数量统计

| 项目 | 数量 |
| --- | --- |
| 来源一规则数 | 352 |
| 来源二规则数 | 208 |
| 原始合计 | 560 |
| 精确重复去除 | 27 |
| 域名包含关系去重 | 3 |
| Gary_ALL.yaml 总库 | 530 |
| Gary_US.yaml | 371 |
| Gary_DE.yaml | 154 |
| Gary_ES.yaml | 5 |
| 其中标注"待验证"的规则 | 196 |
| US / DE / ES 两两重复规则 | 0 |

包含关系去重明细：`10.fast.hidns.vip` → `fast.hidns.vip`, `2.fast.hidns.vip` → `fast.hidns.vip`, `8.fast.hidns.vip` → `fast.hidns.vip`。

## 识别出的媒体及地区（前 30 类）

| 国家/地区 | 媒体/平台 | 规则数 |
| --- | --- | --- |
| 德国 | IP 直连（欧洲节点） | 101 |
| 美国 | FAST 全系列频道（订阅实测落地域名） | 85 |
| 未知 | 待验证（待验证，保守分配美国线路） | 49 |
| 全球 | AWS CloudFront（共享 CDN）（待验证，保守分配美国线路） | 46 |
| 美国 | IP 直连（北美节点） | 39 |
| 荷兰 | IP 直连（欧洲节点） | 35 |
| 美国 | Xumo（NBCU FAST） | 21 |
| 中国 | 华语 IPTV 聚合（待验证，保守分配美国线路） | 13 |
| 未知 | 非 IPTV 通用域名（待验证，保守分配美国线路） | 10 |
| 全球 | Akamai（共享 CDN）（待验证，保守分配美国线路） | 10 |
| 全球 | Wurl FAST（待验证，保守分配美国线路） | 6 |
| 英国 | Amagi / Samsung TV Plus UK | 5 |
| 美国 | Amagi / Xumo 美国 FAST | 5 |
| 未知 | Amagi 云端播控（待验证，保守分配美国线路） | 5 |
| 印度 | Amagi / Samsung TV Plus IN（待验证，保守分配美国线路） | 4 |
| 西班牙 | IP 直连（西班牙节点） | 4 |
| 印度 | 印度 IPTV（待验证，保守分配美国线路） | 4 |
| 全球 | Frequency 流媒体（待验证，保守分配美国线路） | 3 |
| 美国 | Local Now | 3 |
| 全球 | Warner / Turner（待验证，保守分配美国线路） | 3 |
| 新加坡 | IP 直连（非美欧节点）（待验证，保守分配美国线路） | 3 |
| 中国香港 | IP 直连（非美欧节点）（待验证，保守分配美国线路） | 3 |
| 中国 | 百视通（待验证，保守分配美国线路） | 3 |
| 中国台湾 | Ofiii / HiNet（待验证，保守分配美国线路） | 3 |
| 中国 | 华语 IPTV / EPG 聚合（待验证，保守分配美国线路） | 3 |
| 全球 | TikTok（待验证，保守分配美国线路） | 3 |
| 中国香港 | 香港电台 RTHK（待验证，保守分配美国线路） | 3 |
| 德国 | AWS MediaTailor（法兰克福区） | 2 |
| 英国 | Amagi / 英国 FAST 频道 | 2 |
| 新西兰 | mjh.nz IPTV 列表（待验证，保守分配美国线路） | 2 |

## 受限频道专项检查（优先级 1）

检查依据：对 G佬源订阅逐个频道执行 HTTP 302 追踪，记录最终播放主机；不做推测。

| 受限频道 | 订阅实测落地域名 | 最终线路 | 结果 |
| --- | --- | --- | --- |
| Clarity 4K | `pb-qyrvophnifz47.akamaized.net` | US | 通过 |
| Bloomberg TV 4K | `d2d98ykcmmhgd4.cloudfront.net` | US | 通过 |
| ABC News Live | `pb-0n3n2ej0w8pl9.akamaized.net` | US | 通过 |
| ABC News AU | `abc-iview-mediapackagestreams-2.akamaized.net` | US | 通过 |
| USA TODAY | `usatodaynews-samsungus-tsv2-ghkcu.amagi.tv` | US | 通过 |
| Yahoo Finance | `pb-mjr9205rtv7fy.akamaized.net` | US | 通过 |
| RT RU | `rt-glb.rttv.com` | US | 通过 |

FAST 全系列：对订阅中 `Shows - FAST` / `Documentaries - FAST` / `Lifestyles - FAST` 共 114 个频道全量追踪，得到 86 个落地域名，全部锁定 US；落入 DE 的数量 0，落入 ES 的数量 0，均应为 0。
说明：该订阅中不存在名为 `Sports - FAST` 的分组，体育频道位于 `Sports - NA/EU/OC` 分组；未按"含 Sports 字样"扩大强制 US 范围，避免把非 FAST 频道错误迁移。如需要可另行提供 Sports FAST 频道清单。

## 西班牙域名/IP 专项检查（优先级 2）

判定标准已按最新要求调整：**只看域名/IP 是否属于西班牙**，白名单身份既不是充分条件也不是必要条件。

- 西班牙域名：`.es` / `*.es` ccTLD，或含 `samsungspain` / `tracelatinaes` / `-es-` 播控标记。
- 西班牙 IP：公开 GeoIP `country_code = ES` 的直连 IP（本地 `data/ip_geo.json` 固化实测结果）。

### 进入 Gary_ES.yaml 的规则（共 5 条）

| 域名/IP | 判定依据 | 线路 |
| --- | --- | --- |
| `amg01131-tracetv-tracelatinaes-samsungspain-d7byg.amagi.tv` | 西班牙域名（.es 或西班牙播控标记） | ES |
| `45.155.226.24/32` | IP 直连（西班牙节点） | ES |
| `172.110.219.253/32` | IP 直连（西班牙节点） | ES |
| `172.110.219.254/32` | IP 直连（西班牙节点） | ES |
| `194.76.0.50/32` | IP 直连（西班牙节点） | ES |

### 已移出 ES 的订阅域名（非西班牙域名/IP，仅作说明）

| 域名 | 当前线路 | 移出原因 |
| --- | --- | --- |
| `tgbot-sub.sharewithyou.dpdns.org` | US | 非西班牙域名/IP |
| `events.waastudios.dpdns.org` | US | 非西班牙域名/IP |
| `ppv.1688848.xyz` | US | 非西班牙域名/IP |
| `epg.yang-1989.xyz` | US | 非西班牙域名/IP |
| `iptv.yang-1989.xyz` | US | 非西班牙域名/IP |
| `migu.yang-1989.xyz` | US | 非西班牙域名/IP |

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
- 本次四个规则文件是否发生内容变化：是；仅在全部校验通过且内容变化时提交。
