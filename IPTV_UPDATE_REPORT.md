# IPTV 规则库更新报告

- 生成时间：2026-12-06 21:25:51 +0800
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
| Gary_US.yaml | 365 |
| Gary_DE.yaml | 159 |
| Gary_ES.yaml | 6 |
| 其中标注"待验证"的规则 | 190 |
| US / DE / ES 两两重复规则 | 0 |

包含关系去重明细：`10.fast.hidns.vip` → `fast.hidns.vip`, `2.fast.hidns.vip` → `fast.hidns.vip`, `8.fast.hidns.vip` → `fast.hidns.vip`。

## 识别出的媒体及地区（前 30 类）

| 国家/地区 | 媒体/平台 | 规则数 |
| --- | --- | --- |
| 德国 | IP 直连（欧洲节点·非白名单确认） | 101 |
| 美国 | FAST 全系列频道（订阅实测落地域名） | 85 |
| 未知 | 待验证（待验证，保守分配美国线路） | 46 |
| 全球 | AWS CloudFront（共享 CDN）（待验证，保守分配美国线路） | 46 |
| 美国 | IP 直连（北美节点） | 39 |
| 荷兰 | IP 直连（欧洲节点·非白名单确认） | 35 |
| 美国 | Xumo（NBCU FAST） | 21 |
| 中国 | 华语 IPTV 聚合（待验证，保守分配美国线路） | 13 |
| 未知 | 非 IPTV 通用域名（待验证，保守分配美国线路） | 10 |
| 全球 | Akamai（共享 CDN）（待验证，保守分配美国线路） | 10 |
| 全球 | Wurl FAST（待验证，保守分配美国线路） | 6 |
| 英国 | Amagi / Samsung TV Plus UK | 5 |
| 美国 | Amagi / Xumo 美国 FAST | 5 |
| 未知 | Amagi 云端播控（待验证，保守分配美国线路） | 5 |
| 印度 | Amagi / Samsung TV Plus IN（待验证，保守分配美国线路） | 4 |
| 西班牙 | IP 直连（欧洲节点·非白名单确认） | 4 |
| 印度 | 印度 IPTV（待验证，保守分配美国线路） | 4 |
| 全球 | Frequency 流媒体（待验证，保守分配美国线路） | 3 |
| 美国 | Local Now | 3 |
| 全球 | Warner / Turner（待验证，保守分配美国线路） | 3 |
| 新加坡 | IP 直连（非美欧节点）（待验证，保守分配美国线路） | 3 |
| 中国香港 | IP 直连（非美欧节点）（待验证，保守分配美国线路） | 3 |
| 中国 | 百视通（待验证，保守分配美国线路） | 3 |
| 中国台湾 | Ofiii / HiNet（待验证，保守分配美国线路） | 3 |
| 全球 | TikTok（待验证，保守分配美国线路） | 3 |
| 中国香港 | 香港电台 RTHK（待验证，保守分配美国线路） | 3 |
| 德国 | AWS MediaTailor（法兰克福区） | 2 |
| 英国 | Amagi / 英国 FAST 频道 | 2 |
| 新西兰 | mjh.nz IPTV 列表（待验证，保守分配美国线路） | 2 |
| 德国 | Funke（德国电视平台） | 2 |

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

## 西班牙白名单专项检查（优先级 2）

| 白名单来源 | 确认域名 | 最终线路 |
| --- | --- | --- |
| G佬源订阅入口（白名单确认） | `tgbot-sub.sharewithyou.dpdns.org` | ES |
| C佬推流（白名单确认） | `events.waastudios.dpdns.org` | ES |
| PPV 推流（白名单确认） | `ppv.1688848.xyz` | ES |
| YANG1989 EPG（白名单确认） | `epg.yang-1989.xyz` | ES |
| YANG1989 IPTV（白名单确认） | `iptv.yang-1989.xyz` | ES |
| YANG1989 咪咕（白名单确认） | `migu.yang-1989.xyz` | ES |

拒绝进入 ES 的候选（保守策略）：

| 候选 | 拒绝原因 |
| --- | --- |
| `amg01131-tracetv-tracelatinaes-samsungspain-d7byg.amagi.tv` | Amagi 西班牙播控，不属于任何白名单推流来源 |
| `45.155.226.24/32` | GeoIP 西班牙，但无法确认属于白名单来源 |
| `172.110.219.253/32` | GeoIP 西班牙，但无法确认属于白名单来源 |
| `172.110.219.254/32` | GeoIP 西班牙，但无法确认属于白名单来源 |
| `194.76.0.50/32` | GeoIP 西班牙，但无法确认属于白名单来源 |
| `nba.3691065.site` | 来源规则中存在，但实测根路径 404，无法确认属于 Q佬推流 |

关键判定：G佬源订阅入口 `tgbot-sub.sharewithyou.dpdns.org` 实测 302 跳转到 `pb-*.akamaized.net`、`*.cloudfront.net`、直连 IP 等共享 CDN/源站。这些落地域名同时承载非白名单频道，且部分承载受限频道（如 Clarity 4K → `pb-qyrvophnifz47.akamaized.net`），因此**不把共享 CDN 重定向目标列入 ES**，只把订阅自有域名列入。C佬推流与 PPV 的入口本身即最终推流主机，故列入 ES。

## 线路划分依据与真实性声明

本次**没有实际线路测速条件**。除上表列明的订阅 HTTP 302 实测外，其余分配均为基于域名语义、区域化源站标记、公开 GeoIP 归属和网络架构的推断，已在对应规则备注中标注"待验证"，不包含任何虚构的延迟、带宽或丢包数据。

- **US**：受限频道、FAST 实测域名、美国区源站、北美 IP、美国平台自有域名；以及所有缺乏可靠依据、按保守策略处理的规则。
- **DE**：欧洲区源站（`eu-central-1`）、欧洲 IP（含西班牙 IP，但 GeoIP 不能证明白名单身份）、欧洲媒体自有域名；受限频道与 FAST 域名已排除。
- **ES**：仅上述 6 个白名单确认域名；不因"欧洲媒体"或"GeoIP 西班牙"分配，不把共享 CDN 当作白名单。
- 三库域名层面互斥，父子域名不得跨线路分裂。

## 校验结果

- YAML 语法与 Stash rule-provider 结构：通过（`yaml.safe_load`，payload 为规则字符串列表，行内备注被 YAML 正确忽略）。
- 规则语法、IP 网段合法性：通过。
- 每条规则行内中文备注 `地区｜媒体｜线路码`：通过。
- Gary_ALL.yaml 无重复规则；US / DE / ES 两两重复规则：0 条。
- 三个子库均为总库子集；父子域名跨线路冲突：0。
- 受限频道全部进入 US、FAST 域名未进入 DE/ES：通过。
- ES 库严格白名单：通过。
- 本次四个规则文件是否发生内容变化：是；仅在全部校验通过且内容变化时提交。
