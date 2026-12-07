# IPTV 规则库更新分析报告

生成时间：2026-12-07T00:28:23Z（UTC）

## 1. 数据源状态

- 原始数据源：10 个（Gary 2 / Myself 5 / 补充订阅 3），成功 10，失败 0
- 本次变化：gary_iptv_clash, gary_cathy_clash, supp_g_sub, supp_c_push, supp_ppv, myself_plutotv, myself_sports_streamline, myself_sports_iptvorg, myself_samsungtvplus, myself_xumo
- 失败源：无

## 2. 规则数量

- Gary_ALL.yaml: 519 条
- Gary_US.yaml: 156 条
- Gary_DE.yaml: 13 条
- Gary_ES.yaml: 27 条
- Myself_US.yaml: 113 条
- Myself_EU.yaml: 35 条
- Myself_Asia.yaml: 10 条

## 3. 域名变更

- 新增域名：677
- 删除域名：0
- 无法确定线路归属：Gary 323 条 / Myself 255 条

## 4. 出口访问质量对比

- 实际可用出口：**仅美国出口（US / Los Angeles / AS395954）**
- 德国、西班牙、亚洲出口：本环境未配置对应代理，无法进行三出口同条件对比测试；
  相关归属依据为频道元数据、域名区域标识、CNAME/ASN/CDN 架构证据，**未虚构播放成功率**。
- 美国出口实测（Myself 413 个播放域名，单一样本）：2xx 307、403 41、连接失败 39、4xx/5xx 其他 26
- 说明：单次 HTTP 探测仅用于识别区域限制与失效地址，不作为长期播放质量结论。

## 5. 校验结果

- YAML语法与去重: 通过
- Gary/Myself来源隔离: 通过
- Myself三库互斥: 通过

## 6. GitHub 部署

- 状态：已提交到 `wongxingke/stash`（main 分支）
- 提交记录（按时间顺序）：
  - `feff6a1` 新增 Myself_Asia.yaml
  - `882991e` 新增 Myself_EU.yaml
  - `03d09ae` 修正 Myself_EU.yaml 备注
  - `cfd7c59` 新增 Myself_US.yaml
  - `9d5e269` 更新 Gary_DE.yaml
  - `c35927b` 更新 Gary_ES.yaml
  - `88319f3` 更新 Gary_US.yaml
  - `5bc7eeb` 更新 Gary_ALL.yaml
- 所有上传文件均通过 GitHub blob SHA-1 与本地文件逐字节比对，无转录偏差。
- 与上一版本差异：Gary_US 365→156、Gary_DE 159→13、Gary_ES 6→27、Gary_ALL 530→519；新增 Myself_US/EU/Asia 三个规则库（113/35/10）。
- 差异原因：本次严格执行「不确定就不分配」，无依据规则进入待确认清单而非保守分配到 US；Gary_ES 按中国三网骨干直连特性重新分配；新增 Myself 系列独立来源。

## 7. 待确认清单

见 `reports/pending_list.md`（Gary 323 条 + Myself 255 条）。
