# IPTV 规则库更新报告

- 生成时间：2026-12-06 19:49:05 +0800
- 来源一：https://raw.githubusercontent.com/marcuccilli/gary/refs/heads/main/iptv_clash.yaml
- 来源一 SHA-256：`cf6f341f674a7b4dbc60343c19889cac360f56622ec6f4a8298691cd48e1422f`
- 来源二：https://raw.githubusercontent.com/marcuccilli/Cathy/refs/heads/main/cathy_clash.yaml
- 来源二 SHA-256：`83ebb163066edb8922d21f50b3f26fc82ebf41850a28bd3953b4dd0528cedfb9`

## 规则数量

| 项目 | 数量 |
| --- | --- |
| 来源一规则数 | 352 |
| 来源二规则数 | 208 |
| 原始合计 | 560 |
| 精确重复去除 | 27 |
| 域名包含关系去重 | 3 |
| Gary_ALL.yaml | 530 |
| Gary_US.yaml | 107 |
| Gary_DE.yaml | 162 |
| Gary_ES.yaml | 5 |
| 未分配（仅存于总库） | 256 |

包含关系去重明细：`10.fast.hidns.vip` → `fast.hidns.vip`, `2.fast.hidns.vip` → `fast.hidns.vip`, `8.fast.hidns.vip` → `fast.hidns.vip`。

## 识别出的媒体及地区（前 30 类）

| 国家/地区 | 媒体/平台 | 规则数 |
| --- | --- | --- |
| 德国 | IP 直连（欧洲节点） | 101 |
| 全球 | AWS CloudFront（共享 CDN） | 78 |
| 未知媒体 | 待验证 | 50 |
| 美国 | IP 直连（北美节点） | 39 |
| 荷兰 | IP 直连（欧洲节点） | 35 |
| 全球 | Akamai（共享 CDN） | 31 |
| 美国 | Xumo（NBCU FAST） | 21 |
| 英国 | Amagi / Samsung TV Plus UK | 13 |
| 中国 | 华语 IPTV 聚合 | 13 |
| 美国 | Amagi / Xumo 美国 FAST | 12 |
| 未知媒体 | 非 IPTV 通用域名 | 11 |
| 美国 | AWS MediaTailor（美国区） | 10 |
| 全球 | Wurl FAST | 7 |
| 未知媒体 | Amagi 云端播控 | 6 |
| 美国 | Local Now | 5 |
| 印度 | Amagi / Samsung TV Plus IN | 4 |
| 西班牙 | IP 直连（西班牙节点） | 4 |
| 印度 | 印度 IPTV | 4 |
| 加拿大 | Amagi / 加拿大 FAST | 3 |
| 美国 | Pluto TV | 3 |
| 全球 | Frequency 流媒体 | 3 |
| 全球 | Warner / Turner | 3 |
| 新加坡 | IP 直连（非美欧节点） | 3 |
| 中国香港 | IP 直连（非美欧节点） | 3 |
| 中国 | 百视通 | 3 |
| 中国台湾 | Ofiii / HiNet | 3 |
| 中国 | 华语 IPTV / EPG 聚合 | 3 |
| 全球 | TikTok | 3 |
| 中国香港 | 香港电台 RTHK | 3 |
| 德国 | AWS MediaTailor（法兰克福区） | 2 |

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
- 本次四个规则文件是否发生内容变化：是；仅内容变化时才产生 Git 提交。
