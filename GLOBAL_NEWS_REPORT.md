# GLOBAL_NEWS — 全球权威新闻 IPTV 播放列表

> 自动生成，请勿手改。生成器：`scripts/global_news/build.py`；工作流：`.github/workflows/global-news.yml`（每日 03:20 UTC 重建，源变更时自动提交）。

## 订阅地址

```
https://raw.githubusercontent.com/wongxingke/stash/main/GLOBAL_NEWS.m3u
```

兼容 Stash / VLC / TiviMate / IPTV Smarters。

## 当前版本

| 指标 | 数值 |
|---|---|
| 媒体频道 | 147 |
| 播放线路 | 315 |
| 多语言频道 | 11 |
| 覆盖国家/地区 | 47（+3 个跨国机构：欧盟、非洲区域、独联体） |
| GDP 前 30 经济体覆盖 | 26 / 30 |

分类收录（按媒体权威性排序，非字母/国家）：

- **全球影响力** 19 个频道 / 113 条线路
- **地区影响力** 111 个频道 / 169 条线路
- **财经影响力** 17 个频道 / 33 条线路

## 核心规则

1. **同一媒体多语言归一**：同一品牌不同语言频道共用一个 `tvg-id`，仅用线路名区分，例如 `BBC News (English)` / `BBC News (Arabic)` / `BBC News (Persian)`。
2. **英语永远置顶**：语言顺序 English → German → French → Spanish → Arabic → 其他（字母序）。
3. **同语言多线路保留**：每语言最多 4 条，每频道最多 18 条；全局 URL 不重复。
4. **仅保留 HLS**：DASH（`.mpd`）无法在 VLC/TiviMate 播放，已剔除；Pluto 的 IP 绑定会话令牌地址（`ipv4.pluto.tv` / `jwt=`）也已剔除。

多语言品牌：BBC News、CNN、Al Jazeera、DW、France 24、CGTN、Euronews、RT、i24NEWS、Newsmax、Africanews。

## 线路标记

| 标记 | 含义 | 数量 |
|---|---|---|
| `[Geo-blocked]` | 来源声明或探测返回 403，需对应地区网络 | 51 |
| `[Not 24/7]` | 来源标注为限时/非全天候播出 | 12 |
| `[Unverified]` | 探测返回 404/410 等确定失效状态 | 1 |
| 无标记 | 探测连通 | 251 |

## 已知缺口

以下媒体在全部订阅源中无公开可用 HLS 直播流，**未虚构地址**：

荷兰 NOS / RTL Nieuws、比利时 VRT / RTBF、瑞典 SVT、挪威 NRK、MSNBC、Associated Press、ITV News、Sky TG24、RNZ、SBS World News、KBS、MBC（韩国）。

日本 NHK 国内频道、俄罗斯 Russia 24、韩国 KBS 均有地域限制，当前仅收录其国际版（NHK World-Japan / RT / Arirang TV）。

## 机构属性

公共广播机构（BBC、DW、France 24、NHK、RAI、RTVE、CBC、ABC、RTÉ、ERT、ORF、SRG SSR、SABC 等）、国家媒体（CGTN、CCTV-13、TRT、Al Ekhbariya、Russia 24 等）与商业媒体已严格区分，未将商业台标注为官方媒体。

## 本地重建

```bash
cd scripts/global_news
# 先将订阅源下载到 sources/ （见 workflow 的下载步骤）
python build.py && python verify.py && python build.py
```
