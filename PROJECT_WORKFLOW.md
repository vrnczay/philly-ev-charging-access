# Project Workflow: Public EV Charging Access in Philadelphia

CPLN 6720 / MUSA 5500 期末项目：费城公共电动车充电可达性
成员：Zhuosi Yang, Veronica Zheng

- 网站：https://vrnczay.github.io/philly-ev-charging-access/
- 仓库：https://github.com/vrnczay/philly-ev-charging-access

---

## 1. 研究问题

费城 56% 的住房是单户联排（ACS 2023），很多住户没有车库，不能在家充电，只能依赖公共充电桩。

**核心问题：** 车库少的低收入社区，步行到最近公共 Level 2 充电桩是否更远？

**附带问题：**
- 到 DC 快充站的驾车距离和时间
- 现有站点中，高收入 tract 的站点是否开得更早

正式 proposal 见 `proposal/Philadelphia EV Charging Research Proposal.docx`。`proposal/proposal_draft.md` 是更早的草稿（含随机森林和扩张时间线），**最终没有采用**，分析全部按 docx 版本执行。

---

## 2. 课程要求对照

| 要求 | 状态 |
|---|---|
| 两人组至少满足 3 项技术要求 | 满足 5 项：API 采集、3 个以上数据源、空间连接和网络运算、OSMnx、scikit-learn 聚类 |
| GitHub Pages 多页 Quarto 网站 | 已上线 |
| GitHub repo + README（含网站链接），提交到 Canvas | repo 已完成；Canvas 上要填 repo 和网站链接 |
| 10 分钟展示 + 1 到 2 分钟问答 | 12/4 |
| 报告约 3 页（引言、方法、结果、结论） | 12/8 23:59 |

评分四项：Concept、Technical implementation、Visualization、Write-up（网站要清楚记录采集、分析、可视化步骤和结果）。

---

## 3. 数据来源

| 来源 | 获取方式 | 用途 |
|---|---|---|
| Alternative Fuel Stations API (NLR, 原 NREL) | REST API | 公共、运营中的充电站：位置、网络、L2 和 DCFC 端口数、开站日期 |
| ACS 2023 五年估计 | Census API | tract 收入中位数 (B19013)；街区组住房类型 (B25024)、无车家庭 (B25044) |
| OPA 房产评估数据 | 费城 Carto SQL API | 每个住宅地块的车库数，汇总成街区组车库占比 |
| TIGER/Line 街区组边界 | pygris | 1,338 个街区组 |
| OpenStreetMap | OSMnx | 步行和驾车路网（市界外扩 3.5 km） |

---

## 4. 工作流程（按时间顺序）

### 4.1 数据可行性验证（11/17，proposal 提交前）
- 写了 `verify_data.py`，逐个测试 5 个数据源都能下载。
- 结果：费城 183 个站点，408 个 tract（27 个缺收入），1,338 个街区组，步行路网约 14.9 万节点。
- 这些脚本和旧数据现在放在本地 `archive/`，**不在仓库里**，只作记录。

### 4.2 搭建分析框架
按 proposal 建立三步 pipeline 和 5 个分析 notebook，结构见第 5 节。

### 4.3 关键设定和理由

| 设定 | 选择 | 理由 |
|---|---|---|
| 站点范围 | 主分析用市界外 1 英里，敏感性检验用 2 英里 | proposal 要求；靠近市界的居民可能用到城外的桩。站点查询同时包含 PA 和 NJ，因为 2 英里会越过河到 Camden |
| 路网范围 | 市界外扩 3.5 km | 保证 2 英里内的站点都在路网上，不会被吸附到市界边缘 |
| 住宅地块 | OPA category code 1 (Single Family) 和 2 (Multi Family) | 由运行时打印的 code 对照表确认 |
| 分析范围 | 有住房且住宅地块 ≥10 的街区组，共 1,246 个 | 排除公园、机场、工业区等无人居住的街区组 |
| 距离起点 | 街区组质心 | proposal 规定的方法。费城街区组很小（面积中位数 0.13 km²，相当于半径约 200 m），误差远小于组间差距 |
| 驾车距离 | 在反向有向图上算 | 尊重单行道方向，得到的是"从街区组开到充电站"的距离 |
| 站点吸附 | 离路网超过 300 m 的站点丢弃 | 防止异常坐标；实际运行没有站点被丢弃 |
| 分组 | 按全市中位数分：收入 $57,571、车库占比 17%、attached 占比 66% | proposal 规定 |
| 端口指标 | 分组比较用"800 m 内有 L2 端口的街区组比例" | 800 m 内端口数在所有组的中位数都是 0，中位数看不出差异 |
| K-means 的 k | k = 5 | k=2 的 silhouette 最高 (0.39) 但太粗；k≥3 里 k=5 最高 (0.27)，并能单独分出"远、无车库、低收入"一类 |
| 聚类命名 | 按规则自动命名 | 换电脑运行时 K-means 编号可能变化，规则命名保证名字不错位 |

### 4.4 运行 pipeline（11/21）
- 在 Windows 的 `geospatial` conda 环境运行 `run_pipeline.bat`。
- 首次下载路网：步行约 9 分钟，驾车约 4 分钟。
- 日志：`outputs/logs/pipeline_log.txt`。

### 4.5 结果检查和修正
- 确认 OPA code，全市住宅地块中有车库的占 34.4%。
- 主分析使用 195 个 L2 站、28 个 DCFC 站。
- proposal 初稿里写的中位距离 1.6 km 来自可行性测试（含纯 DCFC 站、未限定住宅街区组）。正式结果是 1.97 km，**以正式结果为准**。
- 修正：端口地图改为固定分级；交互地图底图改为 OpenStreetMap（CartoDB 现在需要 API key）；表格显示两位小数。

### 4.6 网站和仓库
- 仓库建在 vrnczay 账号下，Public；GitHub Pages 从 `main` 分支的 `/docs` 发布。
- 网站左侧是目录式侧边栏：点大标题展开该页的小标题，点击直接跳到对应段落。
- 每页补充了方法说明和结果解读文字。

### 4.7 关于质心方法的讨论
曾考虑改用住宅地块加权或人口加权的距离。结论是**不改**：
- 质心是 proposal 规定的方法，误差在一两百米，远小于高低收入组约 770 m 的差距。
- 地块加权有系统偏差：一栋公寓楼只算 1 个地块，联排区域权重偏高，而住房类型本身就是分组变量，可能放大组间差距。
- 质心的误差和收入、住房类型无关，更中性。
- 如果问答被问到，可以回答上面几点；如有时间，可以把地块加权作为稳健性检验。

---

## 5. 仓库结构

```
proposal/                 proposal docx 和早期草稿
run_pipeline.bat          一键运行 scripts 01 到 03（Windows, geospatial 环境）
scripts/
  01_collect_data.py      调用 API，生成 data/processed/{stations, blockgroups}.geojson
  02_build_networks.py    OSMnx 下载步行、驾车路网，存到 data/raw/*.graphml
  03_access_metrics.py    网络距离、400/800/1200 m 端口数，生成 bg_access.geojson
src/
  config.py               路径和参数（缓冲区、步行阈值、住宅 code 等）
  utils.py                notebook 共用函数（读取数据、中位数分组、分组汇总）
analysis/                 5 个 notebook，即网站的 5 个分析页
_quarto.yml, index.qmd    网站配置（含侧边栏目录）和首页
docs/                     渲染好的网站，GitHub Pages 从这里发布
data/processed/           pipeline 输出，notebook 从这里读（在仓库里）
data/raw/, data/cache/    原始数据、路网、OSM 缓存（体积大，不在仓库里）
outputs/logs/             运行日志
outputs/figures/          报告和 PPT 用的图
```

---

## 6. 如何复现和更新

**只看或修改 notebook：** clone 仓库后直接运行 `analysis/` 里的 notebook，`data/processed` 已在仓库中，不需要重跑 pipeline。

**重跑整个 pipeline：**
1. 在根目录放 `census_key.txt`（自己的 Census API key，不上传）。
2. 激活课程 `geospatial` 环境，运行 `run_pipeline.bat`，或依次运行三个脚本。
3. 重新执行 5 个 notebook。

**更新网站：**
1. 修改 notebook 或 `index.qmd`，执行 notebook 保存输出。
2. 在根目录运行 `quarto render`，更新 `docs/`。
3. 提交并推送，GitHub Pages 约 1 分钟后更新。

---

## 7. 主要结果

**整体可达性（1,246 个街区组）**
- 步行到最近公共 L2 的中位距离 **1.97 km**；61% 的街区组超过 1 英里。
- 只有 18.5% 的街区组在 800 m 步行范围内有 L2 端口。
- 驾车到最近 DCFC 的中位时间 3.5 分钟。
- 站点范围从 1 英里放宽到 2 英里，只有 3 个街区组距离变短。

**车库少的街区组里，按收入比较**

| | 步行到 L2 中位数 | 800 m 内有端口的比例 | 驾车到 DCFC 中位数 |
|---|---|---|---|
| 高收入 | 1,083 m | 38% | 2.3 min |
| 低收入 | 1,853 m | 17% | 4.1 min |

三项差异 Mann-Whitney 检验 p < 0.001。

**住房类型：** attached 住房为主的低收入街区组，只有 3% 在 800 m 内有端口，步行中位数 2,320 m。

**开站时间：** 市内 182 个站点中，高收入 tract 有 114 个，低收入 tract 有 41 个，另有 27 个所在 tract 缺收入。开站日期中位数：高收入 2023 年 7 月，低收入 2023 年 11 月 (p = 0.009)。所有站点都有开站日期。

**K-means 五类**

| 类别 | 街区组 | 步行到 L2 | 800 m 内有端口 | 车库占比 | 收入中位数 |
|---|---|---|---|---|---|
| Far, rowhouses with garages | 307 | 3.08 km | 0% | 78% | $60,333 |
| Mixed housing, long drive to DC fast | 217 | 2.09 km | 17% | 41% | $61,621 |
| **Far, few garages, lower income** | 434 | 2.01 km | 8% | 3% | $40,602 |
| Near charging, higher income | 209 | 0.87 km | 47% | 11% | $101,488 |
| Charger-dense core | 62 | 0.26 km | 100% | 7% | $90,542 |

**结论：** 距离最远的一类大多有车库，可以在家充电，不是真正的缺口。"Far, few garages, lower income" 一类（约 22.4 万套住房，35% 家庭无车）同时具备步行远、几乎无车库、收入最低三个特征，是新增公共 L2 充电桩的优先区域。

---

## 8. 局限性

- 站点数据只包含现在运营的站点，开站日期反映现有网络的开站顺序，不是完整历史。
- 车库数据不包含没有车库的车道，路外停车被低估。
- 收入是 tract 级别，分配给其下所有街区组；17 个街区组缺收入数据。
- 距离从街区组质心测量，不是从每户住宅测量。

---

## 9. 展示建议（12/4，约 10 分钟）

| 部分 | 时长 | 内容 |
|---|---|---|
| 问题 | 1 min | 联排住房多、车库少，依赖公共充电；研究问题 |
| 数据 | 1.5 min | 5 个数据源，4 个用 API |
| 方法 | 2 min | 步行路网到 L2、驾车路网到 DCFC；端口计数；中位数分组；K-means |
| 结果 | 4 min | 整体缺口；车库少街区组的收入差距；开站时间；聚类优先区域 |
| 结论和局限 | 1 min | 优先区域；4 条局限 |
| 网站演示 | 0.5 min | 展示一张交互地图 |

**问答准备**
- 为什么用质心？街区组小，误差约一两百米，远小于组间差距约 770 m；见 4.7。
- 车库数据是否低估路外停车？是，报告中已列为局限；会让"车库少"的组包含一部分有车道的住户。
- 为什么收入用 tract？ACS 收入在街区组级别误差很大，tract 更稳定。
- 为什么 k=5？见 4.3 表格。

---

## 10. 后续待办

- [ ] 报告约 3 页，12/8 23:59 截止
- [ ] Canvas 提交 repo 链接和网站链接（确认每组交一份还是每人都交）
- [ ] 展示 PPT 和分工
- [ ] 可选：住宅地块加权距离作为稳健性检验
