# GLOBAL_NEWS.m3u 执行报告

- 生成时间：2026-12-07 05:45 UTC
- 频道总数：**158**　播放线路：**481**　覆盖国家/地区：**57**
- 多语言合并频道：9 个（同一品牌各语种线路并入英语频道，线路按语言命名，英语排最前）
- 品牌合并组：10 个（France 24 / DW / Euronews / CGTN / Al Jazeera / i24NEWS / NHK World / Africanews / TRT World / CCTV-4）
- 已探测可访问线路：302（63%），未确认：179（文件中标记 `x-status="unverified"`）

## 一、分类统计

| 分组 | 频道数 |
| --- | --- |
| 国际新闻 | 22 |
| 国家/地区新闻 | 121 |
| 财经新闻 | 9 |
| 其他权威新闻 | 6 |

## 二、区域分布

| 区域 | 频道数 | 代表频道 |
| --- | --- | --- |
| 亚洲 | 45 | CGTN、NHK World-Japan、Arirang TV、WION、CCTV-1 综合、CCTV-13 新闻… |
| 欧洲 | 44 | BBC News、France 24、DW、Euronews、Sky News、Africanews… |
| 中东 | 15 | Al Jazeera、TRT World、i24NEWS、Al Arabiya、Sky News Arabia、Al Hadath… |
| 北美洲 | 21 | Reuters、CNN International、ABC News Live、CBS News 24/7、NBC News NOW、CBC News… |
| 南美洲 | 15 | NTN24、GloboNews、CNN Brasil、TN (Todo Noticias)、BandNews、Record News… |
| 非洲 | 14 | Channels TV、SABC News、eNCA、LN24SA、News Central、SABC Lehae… |
| 大洋洲 | 4 | ABC News (Australia)、Sky News Australia、TVNZ 1、News24 (Australia) |

## 三、数据源处理结果

| 数据源 | 扫描条目 | 命中线路 | 状态 |
| --- | --- | --- | --- |
| IPTV-org | 32036 | 778 | 正常 |
| Pluto TV | 3119 | 58 | 正常 |
| Samsung TV Plus | 2690 | 104 | 正常 |
| Xumo Play | 438 | 11 | 正常 |
| Streamline (DOUBO) News | 692 | 221 | 正常 |
| Streamline (DOUBO) Business | 66 | 22 | 正常 |
| TG Bot 订阅 | - | - | **不可访问** |
| Streamline IPTV (Sports) | 286 | 0 | 正常 |
| IPTV-org (Sports) | 529 | 0 | 正常 |
| 人工补充(官方端点) | - | 14 | 正常 |

## 三·补充、新数据源状态

- **TG Bot 订阅源（tgbot-sub.sharewithyou.dpdns.org）本轮不可用**：不可访问(URLError: <urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1032)>)
- 该订阅按 token 绑定网络设备，服务端返回 403「已绑定的设备／网络名额已满（4/4）」，本机出口不在白名单内，无法取得内容；本轮其他来源正常处理。
- 代码已内置该源：`build/fetch_custom_sub()`，一旦可访问或 `src/custom_sub.m3u` 存在，会自动解析并入列表，无需改代码。

## 四、与上一版差异

- 新增频道：8（Al Jazeera、France 24、DW、Euronews、Africanews、i24NEWS、CCTV-1 综合、CCTV-4）
- 移除频道：31（CGTN Arabic、CGTN French、CGTN Russian、CGTN Spanish、DW Arabia、DW Deutsch、DW English、DW Español、Euronews Deutsch、Euronews Español、Africanews English、Africanews Français、Euronews English、Euronews Français、Euronews Русский）
- 注：本轮引入品牌多语言合并与“中国频道收敛为 4 个”，上述“移除”多数是被并入英语主频道或按规则收敛，并非频道下架；结构变化以文件内 `tvg-id` 为准。
- 新增播放线路的频道：3（CNN International+1、CGTN+8、TRT World+1）

## 五、多线路频道（前 20）

| 频道 | 国家/地区 | 线路数 |
| --- | --- | --- |
| Euronews | FR | 12 |
| CGTN | CN | 10 |
| Reuters | US | 6 |
| BBC News | GB | 6 |
| CNN International | US | 6 |
| ABC News Live | US | 6 |
| CBS News 24/7 | US | 6 |
| NBC News NOW | US | 6 |
| Arirang TV | KR | 6 |
| WION | IN | 6 |
| CBC News | CA | 6 |
| n-tv | DE | 6 |
| Russia-24 | RU | 6 |
| CNA | SG | 6 |
| NDTV 24x7 | IN | 6 |
| India Today | IN | 6 |
| Metro TV | ID | 6 |
| Record News | BR | 6 |
| GB News | GB | 6 |
| ABP News | IN | 6 |

## 六、说明与限制

- 共 179 条线路标记为未确认：探测失败可能源于地区限制、临时故障或需特定 Referer/UA，不代表永久失效；文件中已用 `x-status` 标注，未宣称其可用。
- 已确认 HTTP 404/410 的失效线路已从列表中剔除；全部线路失效的频道整条移除。
- 排序规则：分组内按**权威性**降序（通讯社/全球广播旗舰 → 主要国家公共广播与旗舰新闻台 → 其他国家级主流 → 商业/区域/财经附属 → 其他），同档按国家/地区权重，**不再按名称排序**。
- 多语言合并：同一品牌的非英语（或不同地区）版本并入其英语主频道，线路以语言命名（如 `CGTN · Français`、`CCTV-4 · 欧洲版`），英语线路排在最前；同一品牌下每种语言最多保留 2 条线路，避免单一语种挤占全部名额。
- 中国频道按需求收敛为 4 个：CCTV-1、CCTV-4（亚/欧/美洲版合并）、CCTV-13、CGTN（含各语种线路）；香港、台湾地区频道作为独立地区条目保留。
- 名称规范化按“别名 + 国家/地区”双重约束匹配；同一 URL 全局只归属一个频道。
- 同一频道多线路按“英语优先 > 探测可用 > 官方直连 > 持牌 FAST 平台 > 聚合源 > 清晰度”排序，并限制单 CDN 主机线路数以保证容灾性。
