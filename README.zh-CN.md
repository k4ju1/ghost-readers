# Ghost Readers（幽灵读者）

[English](README.md) | **中文**

维基百科上城市、街区和地标页面的"真人"浏览量里，有多少其实是没被识别出来的机器人？

NYU Big Data 课程项目，2026 年秋季。组员：Kevin Lin、Haozheng Liu、Haoyi Liu。

**进度**（最后更新 2026-11-28）：完整管道已经在两周的真实数据上跑完（2025-03-14 至 27：28 个数据文件、17.25 GB、15.1 亿行），覆盖 5 种语言维基的 18,880 个城市和地标页面。第一批结果见下面的发现 5–7。下一步：加入更多新标签日做训练（包括巴西机器人潮达到高峰的 2025 年 4–5 月），给更多旧标签日打分（2025-01-01 至 03-13），并人工核对被标出的页面。期末展示在 2026-12-10。按日期记录的工作日志见 [PROGRESS.md](PROGRESS.md)（英文）。

## 背景

研究者常把维基百科城市词条的每日浏览量当作游客兴趣的指标。Alis 等（2015）用它来实时估计英国出境游人数；Khadivi 和 Ramakrishnan（2016）用它预测夏威夷的旅游需求；Donovan 等（2017）发现，城市页面浏览量和后续几期的官方旅游指标相关。Eustache 和 Favier（2026）把雅高（Accor）酒店的入住间夜数和 704 个法国城市 2018–2025 年的维基百科流量做了匹配。这些研究用的都是 Wikimedia 标为 `user`（即真人）的浏览量。

这个标签由 Wikimedia 的机器人过滤器决定，而过滤器会漏掉一部分机器人：

- Wikimedia 工程师在 Phabricator 任务 T238357 里写道：当时测得的机器人流量约占 20%，实际总体可能还要再高 5–8 个百分点。
- 2020-04-29，Wikimedia 在 Pageviews API 里加了第二种机器人标签 `automated`。自报身份的爬虫标为 `spider`。
- 2025 年 5 月前后，Wikimedia 发现"真人"流量异常偏高，主要来自巴西。它更新了机器人检测规则，重新分类了 2025 年 3–8 月的流量，并报告修正后真人浏览量比 2024 年同期低约 8%（Diff 博客，2025-10-17）。
- 2026 年 6 月下旬，它再次改进机器人检测，引入新系统 KAPOW，并表示这些改进降低了报告的真人浏览量（Diff 博客，2026-11-19）。

我们没有找到专门测量城市页面受机器人污染程度的已有研究。

## 目前的发现

### 1. 公开数据里已经没有 2025 年 3–8 月的旧标签

`check_relabel.py` 下载了 2025-05-25 的完整公开数据文件（`pageviews-20250525-user.bz2`，617 MB），这天是巴西机器人流量的高峰。脚本逐行扫描，汇总了 10 个城市页面的 `user` 浏览量，再和 Pageviews API 同一天的数字对比。10 个页面完全一致（[`results/dump_vs_api_2025-05-25.csv`](results/dump_vs_api_2025-05-25.csv)）。

文件的生成时间说明了原因：2025-03-21 到 2025-08-28 的每个日文件都在 2025-09-26 到 10-07 之间被重新生成过。2025-03-20 的文件生成于 2025-03-21，而 2025-03-21 的文件生成于 2025-09-26。

原计划是在同一批流量上对比新旧两套标签，用公开数据做不到。

### 2. Wikimedia 会批量重写公开文件

除了下表这些批次，日文件一般在数据日期后 1–2 天生成。2024 年以来我们找到 5 批重写（[`results/dump_regeneration_windows.csv`](results/dump_regeneration_windows.csv)）：

| 数据日期 | 文件重写时间 |
|---|---|
| 2024-07-05 至 2024-12-04 | 2025 年 1 月 |
| 2025-03-21 至 2025-08-28 | 2025-09-26 至 10-07 |
| 2025-12-01 至 2025-12-31 | 2026 年 4 月 |
| 2026-01-01 至 2026-04-06 | 2026 年 5 月 |
| 2026-06-20 至 2026-09-07 | 2026 年 11 月 |

所以同一天的 `user` 浏览量，下载时间不同，数字就可能不同。用到的每个文件都要记下它的 `Last-Modified` 时间。

### 3. 被重写的这段时间里，automated 占比翻了一倍多

![按月统计的 automated 浏览量占比，2024 年 1 月至 2026 年 10 月](results/fig_automated_share_monthly.png)

- 全部维基项目：2025 年 3 月 13.5%，5 月 28.9%。2025 年 9 月以来一直在 18.5% 到 43.0% 之间，2026 年 10 月是整个序列的最高点。
- 葡文维基：2025 年 3 月 8.6%，8 月 43.8%。
- 在重写开始的边界（2025-03-21），全部项目的占比从前 14 天的 11.8% 升到后 14 天的 17.0%（[`results/rewrite_boundary_test.csv`](results/rewrite_boundary_test.csv)）。目前还分不清这里面有多少是新检测规则造成的，有多少是机器人流量真的增长了。

本文所说的 automated 占比都是 automated / (user + automated)，不含 spider。

### 4. 高峰日的城市页面

2025-05-25，新标签（[`results/api_city_pages_2025-05-25.csv`](results/api_city_pages_2025-05-25.csv)）：

| 页面 | 真人 | 机器人（automated） | 机器人占比 |
|---|---:|---:|---:|
| 英文：New York City | 13,038 | 3,610 | 21.7% |
| 葡文：Brasília | 452 | 109 | 19.4% |
| 葡文：Rio de Janeiro | 957 | 229 | 19.3% |
| 葡文：São Paulo | 1,251 | 276 | 18.1% |
| 英文：São Paulo | 2,354 | 468 | 16.6% |
| 英文：Paris | 5,237 | 775 | 12.9% |
| 葡文：Lisboa | 461 | 65 | 12.4% |
| 英文：London | 8,116 | 1,119 | 12.1% |
| 英文：Tokyo | 5,415 | 632 | 10.5% |
| 葡文：Salvador | 49 | 5 | 9.3% |

2025-01-01 到 03-20（旧标签）期间，5 个葡文页面里有 4 个的机器人占比在 3.4%–4.1%。把这段和 2025-03-21 到 08-28 对比（[`results/city_pages_by_period.csv`](results/city_pages_by_period.csv)）：

- 葡文 São Paulo：3.6% → 10.8%
- 葡文 Rio de Janeiro：3.4% → 12.8%
- 葡文 Brasília：3.4% → 14.3%
- 英文 London：5.0% → 11.1%
- 英文 Tokyo 反而下降：15.6% → 9.8%

这 10 个页面是手挑的，只能看出方向。Salvador 每天不到 100 次浏览，占比波动很大。

### 5. 2025 年的新过滤器在城市页面上多抓出约 1.6% 的"真人"浏览

检测器用 2025-03-21 至 27（新标签）训练，再用到 03-14 至 20（旧标签）上，覆盖清单中有浏览量的 15,926 个页面（[`results/detector_metrics.json`](results/detector_metrics.json)、[`results/ghost_by_wiki.csv`](results/ghost_by_wiki.csv)）：

| 维基 | 03-14 至 20 报告的真人浏览量 | 幽灵浏览量（净值） | 占报告真人浏览量的比例 |
|---|---:|---:|---:|
| 葡文 | 740,657 | 17,096 | 2.3% |
| 英文 | 10,823,298 | 200,149 | 1.8% |
| 西文 | 1,415,943 | 12,597 | 0.9% |
| 法文 | 1,056,504 | 7,145 | 0.7% |
| 德文 | 1,666,147 | 10,009 | 0.6% |
| 五种合计 | 15,702,549 | 246,997 | 1.6% |

这组数字取代了第一版（合计 1.8%）。第一版混进了 36 篇无关文章的浏览量，见"数据说明"里的"有些标题带着别的页面的 ID"。

- 留出日（03-26 至 27）：预测占比的加权误差 0.028，按语言取平均的基线是 0.034。
- 自然实验：在 8,891 个页面上，模型对旧标签那周预测的占比，和第一周新标签实际占比的相关系数是 0.70；原始旧标签占比是 0.65。
- 在每种语言内部，城市排名几乎不变（Spearman 系数 0.9995 以上），但个别页面会移动：英文维基里移动最大的一个页面挪了 341 位。
- 葡文页面最高，和巴西机器人潮一致；但 2025 年 3 月中旬还在这波的早期，automated 占比到 5 月才达到高峰。把 4–5 月也加进训练，检测器就能学到高峰期的机器人；能打分的只有 2025-03-20 及以前的日子，因为之后的日子已经是新标签。
- 在真实页面上的注入测试：爆发型假流量能认出 35–65%，平铺型 12–33%，模仿真人作息的一点也认不出（[`results/injection_test.csv`](results/injection_test.csv)）。
- 最重要的特征是桌面端占比、页面体量、和当天维基作息曲线的相关性，以及维基语言（[`results/feature_importance.csv`](results/feature_importance.csv)）。

**按城市大小、页面类型和国家分**（[`results/ghost_by_size.csv`](results/ghost_by_size.csv)、[`results/ghost_by_type.csv`](results/ghost_by_type.csv)、[`results/ghost_by_country.csv`](results/ghost_by_country.csv)；`pipeline/breakdown.py`）。比例是幽灵浏览量（净值）除以报告的真人浏览量；95% 区间来自按页面重抽样。

| 城市人口 | 页面条目 | 幽灵比例 | 95% 区间 |
|---|---:|---:|---|
| 10 万–25 万 | 7,669 | 2.0% | 1.8–2.2% |
| 25 万–50 万 | 3,402 | 1.6% | 1.3–2.0% |
| 50 万–100 万 | 1,969 | 1.4% | 0.9–1.8% |
| 100 万–500 万 | 2,157 | 1.1% | 0.6–1.5% |
| 500 万以上 | 691 | 1.7% | 1.4–2.0% |

- 一个页面条目是一个城市在一种语言里的页面。小城市的比例最高；最小一档和 100 万–500 万这档的区间不重叠。
- 页面类型：城市 1.6%（15,888 个条目）；地标 4.3%（区间 3.0–5.5%），但只有 34 个页面。街区和交通站正在补充（见"下一步"）。
- 至少有 20 个页面条目的国家（98 个）：比例最高的是朝鲜 5.1%（87 个条目）、中国 3.7%（1,235 个）、安哥拉 3.3%、菲律宾 3.2%、日本 3.0%。巴西 2.0%，印度 1.8%，美国 0.6%（区间 −0.1–1.2%），德国 0.6%。

这些都是下限：只统计 2025 年新过滤器能抓到的部分。

### 6. 有些机器人两个过滤器都没抓到

检测器从新过滤器的标签里学习，所以找不到新过滤器同样漏掉的机器人。为此 `pipeline/flag_anomalies.py` 用一条不依赖 Wikimedia 标签的规则列出候选：user 浏览量至少 1,000；至少是该页面平时总量的 5 倍；至少是同一地点其他语言版本暴涨倍数的 5 倍；并且满足以下两条之一：逐小时曲线和该维基的作息相反，或者桌面端占比不到该页面平时的一半、或超过平时的两倍。

11-28 我们人工核对了第一版规则（只有逐小时这一条信号）标出的 15 个页面（[`results/manual_check.csv`](results/manual_check.csv)）。每个页面都查了 API 里 2024-01 至 2026-10 的每日 user 和 automated 浏览量、暴涨当天的编辑次数、桌面端占比，以及浏览量落在哪个标题上。

- **有一个是我们自己的错误。** 英文维基的 Ahuachapán 是本 README 第一版里最明显的例子，实际上它带着 Mukbang 这篇文章的浏览量：我们查 page ID 时，从带着这个小城标题的行里取到了 Mukbang 的 ID。已经修好（见"数据说明"），这个小城不再被标出。
- **5 个页面：被算成真人的自动流量，把握大。** 其中 3 个的暴涨落在冷门的重定向标题上，而不是文章本身。"Education in Dublin"（重定向到 Dublin）、"Cali, Diocese of"（到 Cali）和"Waterford Parks"（到 Allen, Texas）在 2025 年 3 月分别有 51,046、35,029 和 19,957 次 user 浏览，而 2024-01 至 2026-10 的其他任何一个月都不超过 300 次。另外 2 个是英文维基的 Preston 和 Chandler, Arizona：整个 2025 年 3 月每 5 天出现一次连续两天的暴涨，4 月就停了。
- **8 个页面：很可能是自动流量。** 英文维基的 Townsville、Lagos、Cartagena、Matsuyama、Naypyidaw、Odesa、Matamoros，暴涨时桌面端占比只有 1–10%，当天编辑 0 或 1 次。德文维基的 Dohuk 在 2025-03-18 有 1,065 次浏览，99% 来自桌面端，而它平时每天的中位数是 28 次。
- **1 个页面说不清**（英文维基 Hassan）：2024 年 4–5 月也有过类似暴涨，而且它的桌面端占比一直很低。
- **真实事件看起来不一样。** 这两个页面平时约 45% 的浏览来自桌面端。2025-02-02 北昆士兰洪水期间 Townsville 下令疏散的那天，英文维基 Townsville 的桌面端占比是 34%；2025-03-28 缅甸地震当天，英文维基 Naypyidaw 是 40%。而它们的可疑暴涨只有 1% 和 10%。我们没有逐一搜索每次可疑暴涨的新闻；上面这些模式不像新闻带来的流量，但对 8 个"很可能"的页面，还不能排除某个只在手机上的引流来源。

14 个页面里有 9 个，这些异常流量在 API 的 34 个月数据里只出现在 2025 年 3 月。API 至今仍把它算作真人。

核对还发现，逐小时信号漏掉了最大的几次可疑暴涨。英文维基 Lagos 在 2025-03-22 有 111,594 次 user 浏览，桌面端只占 1%，但逐小时曲线跟维基的作息一致。所以我们加了桌面端占比这条信号。两条信号合起来，规则标出 39 个页面上的 57 个页面日，占两周内城市页面全部 user 浏览量的 1.56%：英文维基 42 个，德文 7 个，西文 4 个，法文 2 个，葡文 2 个。桌面端信号是看了核对过的例子之后才选的，所以这 57 个只是候选；目前只核对了上面 15 个页面。

### 7. 我们做项目时，Wikimedia 又重新标注了一次

2026-11-17 到 11-28 之间，API 里 2026 年 7–10 月的数字变了：全部项目 7 月的日均 user 浏览量从 4.236 亿降到 3.950 亿，automated 占比从 33.6% 升到 38.1%。user 与 automated 之和前后一致，差别在每天 0.1 百万以内。其余 90 个月度数字（包括 2024、2025 全年）都没变。两个版本都保留了：[`results/monthly_agent_share.csv`](results/monthly_agent_share.csv)（11-17）和 [`results/monthly_agent_share_2026-11-28.csv`](results/monthly_agent_share_2026-11-28.csv)。

## 模型

### 估计什么

对每个城市页面、每一天仍带旧标签的数据（到 2025-03-20 为止），模型估计有多少浏览量被旧过滤器算成了真人，但 2025 年的新过滤器会判为机器人。我们把这部分叫**幽灵浏览量（ghost views）**。它是机器人数量的下限：模型只能找出新过滤器能找出的那些。

### 核心思路：特征只用新旧两套标签都认可的量

Wikimedia 重新标注时，是把浏览量从 `user` 文件挪到 `automated` 文件。一个页面的总浏览量（`user + automated`）不应该因此改变；下面的检验 2 专门验证这一点。所以：

```
新标签日（2025-03-21 起）：总流量的特征 --GBT--> 新过滤器给出的 automated 占比      （训练）
旧标签日（到 2025-03-20）：总流量的特征 --GBT--> 预测的新过滤器 automated 占比      （应用）
幽灵浏览量 = 预测占比 × 总浏览量 − 旧过滤器下的 automated 浏览量
```

所有特征都从总流量算出，所以在新旧两段时间里含义一样。只有预测目标 `share_auto = automated / total` 取决于是哪个过滤器打的标签。模型学的是新过滤器怎么给流量打标签，再把这套规则用到新过滤器从没处理过的日子上。

### 特征

每个页面每天一行，12 个特征全部来自该页面的逐小时总流量（`pipeline/build_features.py`）：

| 特征 | 衡量什么 | 针对哪种机器人模式 |
|---|---|---|
| `profile_corr` | 页面 24 小时曲线和当天该维基平均曲线的相关系数 | 没有真人的作息节奏 |
| `hour_entropy` | 浏览量在 24 小时里分布得多均匀（1 = 完全均匀） | 平铺式爬虫，或集中在一小时的爆发 |
| `max_hour_share` | 最忙那一小时占当天浏览量的比例 | 单小时爆发 |
| `roughness` | 相邻小时之间的平均跳动，相对于小时均值 | 爆发式流量 |
| `active_hours` | 至少有一次浏览的小时数 | 小页面上的爆发 |
| `spike_ratio` | 当天总量 / 前后各 3 天总量的中位数 | 突然暴涨 |
| `cross_lang_ratio` | `spike_ratio` 除以同一地点其他语言版本的暴涨倍数 | 只有一个语言版本暴涨 |
| `wiki_sync` | 同一维基的城市页面里，最忙小时与本页相同的比例 | 很多不相关页面同时被刷 |
| `desktop_share` | 桌面端浏览量占比 | 爬虫大多是桌面端 |
| `app_share` | 手机 App 浏览量占比 | 机器人很少用 App |
| `log_total` | 页面当天的体量 | 不同大小页面的机器人比例不同 |
| `dow` | 星期几 | 真人的每周节奏 |

这些覆盖了我们提案里列的信号：作息节奏、桌面端与移动端、单小时暴涨、不相关页面同时暴涨、只有一个语言暴涨。

### 模型与训练

- Spark MLlib 梯度提升树（`GBTRegressor`，深度 5，80 棵树），目标是 `share_auto`，维基作为类别变量输入。每行按 √总浏览量 加权，大页面权重更高，但不会把小页面淹没。
- 基线：每个维基在训练日的平均 automated 占比。
- 按时间切分：新标签的最后 2 天留作验证；之后再用全部新标签日重新拟合最终模型。
- 输出（`pipeline/train_detector.py`）：每个页面和每个维基的幽灵浏览量、去掉幽灵浏览量前后的城市排名、特征重要性，所有评分写在 `results/detector_metrics.json`。

### 怎么检验

1. **留出日**。在留出的 2 个新标签日上，预测占比的加权误差，和基线对比。
2. **核心假设**。如果重新标注只是在两个文件之间挪数字，那么在 2025-03-21 和 08-29 这两个边界，`user` 和 `automated` 会跳变，`user + automated` 不会。`pipeline.validate invariance-api` 用每日 API 总量几分钟就能检验；`invariance-pages` 逐个城市页面检验。如果总量也跳了，幽灵浏览量的估计就要按这个跳变修正，并如实报告。
3. **自然实验**。2025-03-20 和 21 是相邻两天，但用的是不同的过滤器。对每个页面，模型在最后一个旧标签周预测的新过滤器占比，应该接近第一个新标签周的实际占比；而旧标签下的原始占比不应该接近。
4. **注入假机器人**。往真实的新标签日里加入已知大小的假机器人流量，分三种形状：24 小时平铺、集中在最安静的一小时、模仿真人作息。然后看检测器认出了多少。
5. **人工核对（11-28 开始）**。人工查看被标出的页面：该页面几年的 API 历史、暴涨当天的编辑、桌面端占比、浏览量落在哪个标题上（发现 6）。目前搜索新闻只覆盖了两个对照事件。前 15 个页面已完成。还要做：桌面端信号新标出的候选，以及随机抽查检测器给出的幽灵浏览量最高的页面，按语言和城市大小分层。

### 在假数据上的结果

`tests/smoke_test.sh` 会按真实格式生成假数据文件，里面埋了只有新过滤器才能抓到的"隐形"机器人，也带上真实文件的各种格式问题，然后把整个管道跑一遍（约 2 分钟）。2026-11-28 的结果：

| 检验 | 结果 |
|---|---|
| 旧标签那一周，幽灵浏览量占报告"真人"浏览量的比例 | 真实 7.02%，估计 6.91%（净值） |
| 逐页面相关系数：估计 vs. 真实幽灵浏览量 | 0.989（129 个页面） |
| 留出日的占比误差（加权 MAE） | 0.018，基线为 0.086 |
| 自然实验：与下一周实际占比的相关系数 | 模型预测 0.88，旧标签原始占比 −0.14 |
| 注入占流量 10% 的假机器人，被认出的比例 | 爆发型 73%，平铺型 39%，模仿真人作息的认不出（−8%） |

这说明在假设成立时，代码算的东西是对的；但不能说明它在真实流量上效果多好。假机器人比真实的简单，真实数据上的数字会不一样。

### 真实数据的第一个结果：核心假设在 2025-03-21 成立

11-28 我们用 Wikimedia 2024 年 1 月至 2026 年 10 月的每日 API 总量跑了检验 2（[`results/invariance_check_api.csv`](results/invariance_check_api.csv)）。下表是 2025-03-20 到 21 的跳变，以及相对前后 60 天内其他日子的稳健 z 值（|z| 超过 3 左右才算异常）：

| 范围 | `user` | `automated` | `user + automated` |
|---|---|---|---|
| 全部维基项目 | −6.6%（z −1.7） | **+48.7%（z 3.4）** | −0.3%（z 0.0） |
| 英文维基 | −4.9%（z −1.1） | **+46.8%（z 4.5）** | +0.1%（z 0.1） |
| 葡文维基 | −6.8%（z −1.0） | +15.6%（z 0.9） | −5.0%（z −0.7） |

- 在模型依赖的这个边界，automated 浏览量跳了将近一半，而 user 与 automated 之和没动。也就是说，重新标注确实只是在两个文件之间挪数字，和模型的假设一致。葡文维基每天的波动更大，那里的跳变和噪声分不开。
- 在 2025 年重写的结束边界（08-29），全部项目的总和下降 6.6%（z −1.8），英文维基下降 7.9%（z −2.6），主要是 automated 变少了。这不是干净的"标签挪动"。模型不用这个边界，但我们如实报告。
- 在 2026-06-20，也就是 2026 年那批重写的起点，全部项目的 `user` 下降 6.7%（z −1.8），`automated` 上升 9.9%（z 1.3）。方向和重新标注一致，但都没有明显超出平时的日常波动。
- 下午 3:30 在浏览器里读到的数字，102 个月度值和 11-17 那次完全一样；一小时后 `fetch_week1.py` 下载的数据显示 2026 年 7–10 月被重新标注了（发现 7）。上面这些边界的结果在两个版本里一样，只有 2026-09-08 那个边界的 user 和 automated 分配变了。

第一次是在浏览器里用 `pipeline.validate invariance-api` 的 JavaScript 版本算的。仓库里提交的是 Python 版本的结果，用的是 `fetch_week1.py` 在 11-28 保存的原始每日数据（[`results/raw_week1/`](results/raw_week1/)）；2025-03-21 这个边界，两个版本的结果只差四舍五入。

### 局限

- **只是下限**。幽灵浏览量只统计 2025 年新过滤器能抓到的机器人。
- **只认识见过的机器人**。检测器从新过滤器的标签里学习。训练日里没出现过的机器人，或者模仿真人作息的机器人，都找不出来（见注入测试）。树模型也不能外推到训练范围之外。
- **依赖核心假设**。估计依赖 `user + automated` 在重新标注前后不变。检验 2 会测这一点，无论结果如何都会报告。
- **流量本身也在变**。2025 年春天机器人流量本身就在增长。用相邻两周训练和应用（03-14 至 20 对 03-21 至 27），可以把这个影响压小。
- **粒度**。数据文件只给每个页面的逐小时计数，看不到单个请求或 IP。

## 标签或格式变了怎么办

Danny 问：如果数据出现新的标签，或者格式变了，导致新数据和过去的不一样，我们怎么办？这一节是我们的回答。时间线由 Haoyi 整理，2026-11-28 对照原始来源核对过。

### 时间线：Wikimedia 的机器人标签变更

| 时间 | 变更 | 公告 | 我们在数据文件里看到的 |
|---|---|---|---|
| 2020-04-29 | Pageviews API 新增 `automated` 标签，用来标记没有自报身份的自动化流量 | Analytics API 更新日志 | 早于我们的研究时段 |
| 2025 年（5 月前后发现"真人"流量异常） | 更新机器人检测，重新分类 2025 年 3–8 月的流量 | Diff 博客，2025-10-17 | 2025-03-21 至 08-28 的文件在 2025-09-26 至 10-07 被重写，**早于**公告 |
| 2026 年 6 月下旬 | 再次改进检测，引入新系统 KAPOW（文章没有明说 KAPOW 是哪一次改进引入的） | Diff 博客，2026-11-19 | 2026-06-20 至 09-07 的文件在 2026 年 11 月被重写。我们 11-17 就看到了，**比公告早两天**。两者是同一次变更，是我们根据时间做的推断；每日总量在 06-20 只显示出从 `user` 到 `automated` 的小幅移动，不算明显。 |

我们找到的另外三批重写（2024-07-05 至 12-04、2025 年 12 月、2026-01-01 至 04-06 的数据；见发现 2）都对不上这几次公告。

Wikimedia 自己的说法：

- 机器人检测在不同时期用不同的规则，所以解读数据时要谨慎（Diff，2025 年 10 月）。
- 详细日志会被定期删除，所以 KAPOW 用不到 90 天以前的数据，更早的时期没法统一重新分类。官方建议不要直接做同比，并且要把"测量方法变了"和"读者行为变了"分开看（Diff，2026 年 11 月）。

### 我们的回答

> Wikipedia 的标签已经在我们的数据上变过了。Wikimedia 在 2020 年 4 月加了 `automated` 标签；2025 年更新了机器人检测，重新分类了 2025 年 3–8 月的流量（2025-10-17 公告）；2026 年 6 月下旬再次改进检测，引入了新系统 KAPOW（2026-11-19 公告）。Wikimedia 自己也说，不同时期的检测规则不同，不建议直接做同比。
>
> 只靠公告不够。我们查文件时间，发现 2024 年以来有 5 批文件被重写，只有 2 批对得上公告。2025 年和 2026 年两次都是文件先变、公告后发：2026-06-20 至 09-07 的数据被重写，我们 11 月 17 日就看到了，比 Wikimedia 的公告早两天。所以我们从数据本身发现变化：
>
> 1. **发现变化**：清单记录每个文件的 Last-Modified、大小和校验和，每次运行前检查服务器上有没有文件变了。每一行都做格式检查，不合格的行单独隔离，并按文件计数，新格式会表现为数字突增。
> 2. **保留每个版本**：文件从不覆盖。每行数据都记录来源文件的快照日期和解析器版本。
> 3. **不混用标签体系**：每一天都标明是哪一套检测规则打的标签。模型只在同一套体系内训练，不同体系之间只通过模型比较。
> 4. **换算，而不是假设不变**：重新标注只是把浏览量在 user 和 automated 之间挪动，两者之和不应改变。模型的特征都建立在这个总和上，所以模型能学会新标签，再用到旧标签的日子上。每个边界我们都检验这个假设，并报告结果。
>
> 发现变化后，我们下载新版本，重跑格式检查和不变性检验，用最新的标签体系重新训练，并按体系分别报告结果。我们的结论不假设数据不变：每个数字都能追溯到它来自哪个文件版本、哪套标签体系。

英文版见 [英文 README](README.md#our-answer)。

**展示时可以这样说（约 30 秒，英文）**："Wikimedia changed its bot labels three times, and in both recent cases the files changed before the announcement. So we don't wait for announcements. Our pipeline checks every file's version and format before each run, keeps old versions, never mixes label regimes, and translates old labels into new ones with a model built on total traffic, which both label versions agree on."

11-28 管道运行期间，API 里 2026 年 7–10 月的数字又变了一次（发现 7）。当天相隔一小时的两次取数结果不一致；每日数据都和下载日期一起保存，而 user 与 automated 之和没变，和模型的假设一致。

### 管道针对每类变化怎么处理

| 变化 | 我们在哪看到的 | 管道怎么处理 |
|---|---|---|
| 标签定义变了 | 2025-03-21 至 08-28 被新过滤器重新标注；2026 年 6 月下旬起又变了一次 | 每个页面日都带 `regime`（old / new / other）。模型只在同一套标签内训练，从不混用。特征建立在新旧标签都认可的总流量上，所以模型能把旧标签"翻译"成新标签。 |
| 文件被悄悄重写 | 2024 年以来 5 批重写（发现 2） | `raw/manifest.csv` 记录每个文件的 `Last-Modified`、大小和 SHA-256。`fetch_dumps --check-only` 发现服务器上有文件变了就返回代码 3。变了的文件重新下载，旧版本保留。每行 Parquet 数据都带着来源文件的快照日期。 |
| 格式异常和新取值 | 在第一个真实文件上，格式报告标出了 560 万行（10.4%）的 `page_id` 是字符串 `null`，旧 readme 里没写过这种情况；大量标题为 `-` 的行；重定向标题；`automated` 这个标签本身也是 2020 年才加的 | 每一行都做检查（字段数、访问方式取值、数字、逐小时编码）。不合格的行进隔离表，绝不悄悄丢掉。`results/format_report.csv` 按文件统计每类行，出现新类型会表现为数字突增；我们就是这样发现 `null` page ID 并修好解析器的（版本 `pvc-v2`）。页面按 `page_id` 关联，不按标题。每行都记录 `parser_version`。人工核对还发现了一种能通过所有格式检查的异常：一行的标题是一篇文章，page ID 却是另一篇。解析器 `pvc-v3` 处理了这种情况，`fix_id_map.py` 修复旧版本的输出。 |

## 运行手册：在真实数据上跑管道

在 Linux、macOS、WSL 或 Google Colab 上运行（[`notebooks/run_on_colab.ipynb`](notebooks/run_on_colab.ipynb) 包含下面每一步）。在普通 Windows 上，Spark 写 Parquet 需要 Hadoop 的 `winutils`，所以请用 WSL 或 Colab。需要 Python 3.9 或更新版本、Java 11 或更新版本，并运行 `pip install -r requirements.txt`。把 `pipeline/common.py` 里 `USER_AGENT` 的邮箱换成你自己的。

| 步骤 | 命令 | 输出 |
|---|---|---|
| 1. 测试环境（约 2 分钟，不用联网） | `bash tests/smoke_test.sh` | 最后输出 `PASS` |
| 2. 第一次在真实数据上检验核心假设（几分钟） | 先 `python fetch_week1.py`，再 `python -m pipeline.validate invariance-api` | `results/invariance_check_api.csv` |
| 3. 城市页面清单 | `python -m pipeline.city_pages`（或 `cp data/city_pages_seed.csv data/city_pages.csv`，用第一周的 10 个页面） | `data/city_pages.csv` |
| 4. 下载 2025-03-14 至 27 | `python -m pipeline.fetch_dumps --dates 2025-03-14:2025-03-27` | `raw/*.bz2`、`raw/manifest.csv` |
| 5. 解析 | `python -m pipeline.parse_dumps --dates 2025-03-14:2025-03-27`；核数少的机器用 `bash pipeline/parse_daywise.sh 2025-03-14:2025-03-27` | `data/parquet/pageviews`、`results/format_report.csv` |
| 6. 特征 | `python -m pipeline.build_features` | `data/parquet/page_day` |
| 7. 检测器 | `python -m pipeline.train_detector` | `results/detector_metrics.json`、`results/ghost_by_*.csv`、`results/ranking_change.csv` |
| 8. 检验 | `python -m pipeline.validate invariance-pages` 和 `python -m pipeline.validate injection` | `results/invariance_check_pages.csv`、`results/injection_test.csv` |
| 8b. 分组和趋势 | `python -m pipeline.breakdown` 和 `python -m pipeline.trends` | `results/ghost_by_*.csv`、`results/trend_*.csv`、`results/fig_trend_boundary.png` |
| 9. 保存 | 提交 `results/`、`data/city_pages.csv`、`raw/manifest.csv`，并在 PROGRESS.md 里加一条带日期的记录 | |

大小和耗时：

- 2025-03-14 至 27 的 28 个文件大约 13 GB。这是根据 `results/dump_last_modified.csv` 里的文件大小估的。
- 核数少的时候，Spark 自带的 bzip2 读取很慢：2 核上把 2025-05-25 那个 617 MB 的文件完整扫一遍要约 5.5 分钟。用 `lbzip2` 解压同一个文件只要 36 秒，之后 Spark 解析 3.5 GB 文本用了 5 分钟，其中包括只需做一次的 page ID 查找。`pipeline/parse_daywise.sh` 就是这样一天一天处理，处理完删掉文本。解析器对每个文件只读一遍。
- 在 Windows 上，双击 `run_downloads_windows.bat` 就能完成第 2–4 步（只用标准库）。Spark 在 Linux、WSL 或 Colab 上更好跑。
- 要扩大规模，可以增加训练用的新标签日（比如 4 到 8 月每隔 7 天取一天），以及要打分的旧标签日（2025-01-01 至 03-13）。在 NYU HPC 上，按节点配置设置 `SPARK_MASTER` 和 `SPARK_DRIVER_MEMORY`。

## 第一周的脚本

第一周的两个脚本只用 Python 标准库。运行前把脚本里 `USER_AGENT` 的邮箱换成你自己的。

| 命令 | 做什么 | 耗时和大小 | 输出 |
|---|---|---|---|
| `python check_relabel.py --headers-only` | 读取 6 个日期的 user 和 automated 数据文件的大小与 `Last-Modified` | 几秒 | `results/dump_last_modified.csv` |
| `python check_relabel.py` | 先做上一步，再下载 2025-05-25 的 user 文件，逐行找出 10 个城市页面，和 API 对比 | 下载 617 MB，约 5–15 分钟 | `raw/pageviews-20250525-user.bz2`、`results/dump_vs_api_2025-05-25.csv` |
| `python check_relabel.py --date YYYY-MM-DD` | 对另一天做同样的核对 | 一个 user 数据文件 | `results/dump_vs_api_YYYY-MM-DD.csv` |
| `python fetch_week1.py` | 2024 年 1 月至 2026 年 10 月的数据文件生成时间；全部项目、英文、葡文和 10 个城市页面的每日 user、automated、spider 浏览量 | 73 个小请求，不下载大文件 | `results/raw_week1/*.csv` |

`fetch_week1.py` 会在 `results/raw_week1/` 下生成三个文件：`dump_file_dates.csv`、`api_aggregate_daily.csv`、`api_city_pages_daily.csv`。这几个文件很小，请提交到仓库，并在提交信息里写上运行日期，因为 Wikimedia 以后可能还会改这些数字。

## 仓库结构

```
.
├── README.md / README.zh-CN.md   说明文件，英文版和中文版
├── PROGRESS.md                   按日期的工作日志（英文）
├── requirements.txt              Spark 管道需要的 Python 包
├── check_relabel.py              第一周：某一天 10 个城市页面的数据文件 vs. API 核对
├── fetch_week1.py                第一周：每日 API 计数和数据文件生成时间
├── pipeline/
│   ├── common.py                 标签体系的日期、User-Agent、文件名
│   ├── fetch_dumps.py            下载数据文件；文件版本清单；变化检查
│   ├── city_pages.py             从 Wikidata 取城市和地标页面
│   ├── parse_dumps.py            Spark：解析、格式检查、隔离、筛出城市页面
│   ├── parse_daywise.sh          lbzip2 + Spark，逐日处理，适合核数少的机器
│   ├── fix_id_map.py             修复解析器 v1/v2 写出的 Parquet（每个标题只取一个 page ID）
│   ├── build_features.py         Spark：每个页面每天一行，12 个特征
│   ├── train_detector.py         Spark MLlib：用新标签训练，给旧标签日打分
│   ├── validate.py               不变性检验和注入测试
│   ├── flag_anomalies.py         两个过滤器都漏掉的机器人：基于规则的候选
│   ├── breakdown.py              按城市大小、页面类型、国家分的幽灵比例
│   ├── trends.py                 校正前后的每日 automated 占比和每周排名
│   └── prefilter_dumps.py        笔记本端：下载、逐行计数、只保留清单里的页面
├── run_downloads_windows.bat     Windows：双击完成第 2–4 步的下载
├── run_city_pages_windows.bat    Windows：双击重新生成 data/city_pages.csv
├── tests/                        埋了已知机器人的假数据；端到端冒烟测试
├── notebooks/run_on_colab.ipynb  运行手册的 Colab 笔记本版
├── data/city_pages.csv           18,880 个城市和地标页面（Wikidata，11-28）
├── data/city_pages_seed.csv      第一周的 10 个页面，用于快速试跑
├── raw/                          数据文件（不进 git）和 manifest.csv（进 git）
└── results/                      结果表和图
```

## `results/` 里每个文件是怎么来的

| 文件 | 内容 | 来源 |
|---|---|---|
| `dump_last_modified.csv` | 6 个日期的 user 和 automated 文件的大小与 `Last-Modified` | `check_relabel.py` 第 1 步（11-19） |
| `dump_vs_api_2025-05-25.csv` | 10 个页面的 user 浏览量：数据文件、API、差值 | `check_relabel.py` 完整运行（11-19） |
| `api_city_pages_2025-05-25.csv` | 2025-05-25 这 10 个页面的 user、automated 浏览量和 automated 占比 | 11-19 手动从 API 取的，仓库里没有对应脚本 |
| `monthly_agent_share.csv` | 2024 年 1 月至 2026 年 10 月每月的日均 user、automated 浏览量（百万）和 automated 占比，分全部项目、英文、葡文 | 11-17 计算，聚合代码不在仓库里 |
| `city_pages_by_period.csv` | 10 个页面在 5 个时段的日均 user 浏览量和 automated 占比 | 11-17 计算，聚合代码不在仓库里 |
| `rewrite_boundary_test.csv` | 2025-03-21 和 08-28 前后各 14 天的 automated 占比 | 11-17 计算，聚合代码不在仓库里 |
| `dump_regeneration_windows.csv` | 哪些连续日期的文件后来被重写过、何时重写 | 11-17 根据数据文件目录列表计算，代码不在仓库里 |
| `fig_automated_share_monthly.png` | `monthly_agent_share.csv` 的折线图，重写时段用色块标出 | 11-17 绘制，代码不在仓库里 |
| `invariance_check_api.csv` | 4 个重写边界上 user、automated、两者之和、全部 agent 的跳变；全部项目、英文、葡文 | `pipeline.validate invariance-api`，基于 `raw_week1/`（11-28） |
| `raw_week1/*.csv` | 2024 年 1 月至 2026 年 10 月按 agent 的每日 API 数据（全部项目、英文、葡文、10 个城市页面）和数据文件生成时间 | `fetch_week1.py`，11-28 在 Kevin 的笔记本上运行 |
| `monthly_agent_share_2026-11-28.csv` | 和 `monthly_agent_share.csv` 相同，基于 11-28 下载的数据 | 由 `raw_week1/` 计算（11-28） |
| `format_report.csv` | 每个数据文件：行数、null page ID、`-` 标题、访问方式、检查不通过的行、总浏览量 | `parse_dumps.py`，2025-03-14 至 27（11-28） |
| `detector_metrics.json`、`feature_importance.csv`、`ghost_by_page.csv`、`ghost_by_wiki.csv`、`ranking_change.csv`、`boundary_consistency.csv` | 检测器评分和幽灵浏览量估计 | `train_detector.py`（11-28，修复 page ID 之后重跑） |
| `invariance_check_pages.csv`、`injection_test.csv` | 逐页面不变性检验；注入测试 | `validate.py`（11-28） |
| `anomaly_flags.csv` | 看起来两个过滤器都漏掉的机器人页面日，以及触发的是哪条信号 | `flag_anomalies.py`（11-28，人工核对之后） |
| `manual_check.csv` | 第一版规则标出的 15 个页面的结论和证据，另加 2 次真实新闻暴涨作对照 | 在 API 和编辑历史里人工核对（11-28） |

11-17 的这几张表，用的是和 `fetch_week1.py` 相同的 API 接口和目录列表，但当时做聚合的代码没有保存下来。能从文件本身确认的：

- automated 占比 = automated / (user + automated)，不含 spider。这和 `api_city_pages_2025-05-25.csv` 的每一行完全一致，和 `monthly_agent_share.csv` 的每一行在四舍五入误差内一致。葡文的几行最多差 0.6 个百分点，因为浏览量那两列只保留到 0.1 百万。
- 11-28 我们从 API 重新算了 `monthly_agent_share.csv` 的全部 102 行：每月日均浏览量，占比 = automated 加总 / (user + automated) 加总。每一行都对得上。
- 还不确定的：`city_pages_by_period.csv` 里时段占比是"浏览量加总后相除"还是"每日占比取平均"；`dump_regeneration_windows.csv` 里，数据日期和 `Last-Modified` 相隔多少天才算"被重写"。

待办清单里有一项就是写脚本把这些表重新算出来。



## 数据说明

- **数据文件格式**：每个日文件（`pageviews-YYYYMMDD-user.bz2`、`...-automated.bz2`）是 bzip2 压缩的文本，每行对应一个维基、一个页面、一种访问方式，字段用空格分隔：`wiki title page_id access daily_total hourly_counts`。`hourly_counts` 里小时用字母表示（A = 0 点，X = 23 点）。
- **真实文件长什么样（2025-05-25 user 文件，11-28 解析）**：共 54,008,184 行，全部是 6 个字段，没有一行没通过格式检查。5,611,822 行（10.4%）的 page ID 是字符串 `null`；在我们的 10 个测试页面里，这些都是手机 App 的浏览。477,025 行的标题是 `-`。解析器 v1 把 `null` 行隔离了，英文页面因此最多少算了 155 次浏览；v2 改为按标题匹配这些行。现在 10 个页面里"标题完全相同的行"的浏览量和 API 全部相等。
- **重定向很重要**：按 page ID 汇总会把经由重定向标题来的浏览算进来，API 按文章给的数字不含这部分。2025-05-25，葡文 Salvador_(Bahia) 按标题是 49 次（和 API 一样），按文章是 348 次，大部分来自重定向 "Salvador"；英文 New York City 是 13,038 对 13,377。直接用 API 按文章数字的研究会漏掉这些浏览。
- **我们处理的两周（2025-03-14 至 27）**：28 个文件，压缩后 17.25 GB，共 1,512,767,756 行；没有一行没通过格式检查；6.9% 的行 page ID 是 `null`。28 个文件里有 26 个，所有行加起来的总浏览量和 API 当天该类别的全站总量完全相等。2025-03-19 的两个文件比 API 高 3.5%（user）和 4.1%（automated），都是 2025-03-21 生成的，原因还没查明。
- **城市清单（11-28）**：从 Wikidata 取了 18,880 个页面：每种语言维基（英、葡、西、法、德）3,368–3,975 个人口至少 10 万的城市，外加 34 个地标。清单中有 15,734 个标题在数据文件里找到了。
- **标题不可靠，page ID 基本可靠**：很多行的标题是 `-`（Phabricator T365321），重定向也以各自的标题出现。在 Wikimedia 的浏览量数据表里，page ID 指向重定向之后的那篇文章（Johnson，"Analysis gotchas"）。所以管道先查出清单里每个标题对应的 page ID，再保留所有带这个 ID 的行。
- **有些标题带着别的页面的 ID**：2025 年 3 月的文件里，有些行的标题是某个城市，page ID 却是一篇无关文章：英文维基 Ahuachapán 的行带着 Mukbang 的 ID（46215453）。解析器 v2 保留了清单标题下出现过的所有 page ID，结果把 36 篇无关文章拉进了城市集合：794,511 次浏览，占我们保留的浏览量的 2.3%。解析器 `pvc-v3` 对每个清单标题只保留该标题下浏览量最多的那个 page ID。`pipeline/fix_id_map.py` 修复 v1 或 v2 写出的 Parquet。本 README 的所有数字都是修复之后的。
- **命名**：数据文件和 API 里的维基代码都写成 `pt.wikipedia` 这样。页面标题用下划线（`São_Paulo`），传给 API 时要做 URL 编码。
- **重写**：见发现 2。一个数字只有和对应文件的 `Last-Modified` 一起记下来才能复现。
- **小页面**：每天浏览量低于约 100 的页面（比如葡文 Salvador），占比波动很大。
- **一处没对上的地方**：`dump_regeneration_windows.csv` 把 2025 年第一段的重写时间写成 9 月 27–30 日，而 PROGRESS.md 11-19 的记录说 03-21 的文件生成于 9 月 26 日。运行 `fetch_week1.py` 之后，用 `results/raw_week1/dump_file_dates.csv` 核对一下。

## 待办

目标日期来自 11-19 的计划，11-28 更新。如果你在仓库外已经做了其中某项，请把代码放进来，并在 PROGRESS.md 里加一条带日期的记录。

- [x] Spark 管道：带版本清单的下载、带格式检查的解析、按 `page_id` 关联、页面日特征（11-28 写完代码；只在假数据上测过）。
- [x] 检测器和检验：用新标签训练 GBT、幽灵浏览量、排名变化、不变性检验、注入测试（11-28 写完代码；只在假数据上测过）。
- [x] 用每日 API 总量做不变性检验（11-28，在浏览器里跑）：核心假设在 2025-03-21 成立。还要做的是：在能访问的机器上运行 `python fetch_week1.py`，把原始每日数据存进 `results/raw_week1/`。
- [ ] 从 Wikidata 生成城市页面清单（`pipeline.city_pages`）。查询还没在真实服务上跑过，第一次运行时检查它打印的数量。
- [x] Spark 解析器在一个真实文件上跑通（2025-05-25，11-28）：修好 `null` page ID 后，10 个测试页面和 API 一致。
- [x] 2025-03-14 至 27 的数据已在 Kevin 的笔记本上下载（17.25 GB，约 35 分钟），并在云端工作区跑完整个管道（2 核约 70 分钟），11-28。
- [ ] 扩大规模，11-28 开始（`run_more_days_windows.bat`，Mac 上用 `run_more_days_mac.sh`）：页面清单加上街区、更多地标和交通站（`city_pages.py`），2025-01-01 至 05-31 的数据在笔记本上下载并过滤（`prefilter_dumps.py`，约 170 GB）。之后：用 03-21 至 05-31（巴西机器人潮高峰）训练，给 01-01 至 03-20 打分，重跑分组统计和 `trends.py`。
- [ ] 查明 2025-03-19 的数据文件为什么比 API 高 3.5–4.1%。
- [x] 人工核对第一版规则标出的 15 个页面（11-28）：1 个管道错误（已修复），5 个自动流量，8 个很可能是自动流量，1 个说不清（`results/manual_check.csv`）。
- [ ] 人工核对第二部分（目标 12-04 至 12-06）：`results/anomaly_flags.csv` 里桌面端信号新标出的候选，再随机抽查检测器给出的幽灵浏览量最高的页面。2025 年 3 月的 clickstream 数据（每篇文章的来源页）也许能查出重定向流量从哪里来。
- [ ] 写 `analyze_week1.py`：从 `results/raw_week1/` 重新算出 `results/` 里 11-17 的每张表和那张图，和现有文件核对数字，并确定上面列出的几个定义。
- [ ] 图表、slides、期末展示（12-07 至 12-10），把"标签或格式变了怎么办"的回答放进去。
- [ ] 查一下 Internet Archive 有没有保存 2025 年 3–8 月的原始数据文件。如果有，就能直接对比新旧标签，这也是对模型最好的检验。
- [ ] 可能的第二个案例：Phabricator 任务 T413027 报告，2025 年 11 月起"user"流量虚高，其中很多来自越南，经过一家被爬虫使用的住宅代理服务商。它的时间和发现 2 里两批重写的数据日期重叠（2025 年 12 月，以及 2026-01-01 至 04-06）。

## 参考来源

访问日期：2026-11-27 至 28。完整引用格式见 [英文 README](README.md#sources)。

- Wikimedia Foundation，"New user trends on Wikipedia"，*Diff*，2025-10-17：<https://diff.wikimedia.org/2025/10/17/new-user-trends-on-wikipedia/>
- Wikimedia Foundation，"The new era of Wikimedia traffic: thinking beyond pageviews"，*Diff*，2026-11-19：<https://diff.wikimedia.org/2026/11/19/the-new-era-of-wikimedia-traffic-thinking-beyond-pageviews/>
- Phabricator T238357（大流量机器人尖峰检测）：<https://phabricator.wikimedia.org/T238357>
- Phabricator T413027（2025 年 11 月起 user 流量虚高）：<https://phabricator.wikimedia.org/T413027>
- Phabricator T365321（数据文件里大量行的标题是 '-'）：<https://phabricator.wikimedia.org/T365321>
- Isaac Johnson（Wikimedia 基金会），"Analysis gotchas"：<https://meta.wikimedia.org/wiki/User:Isaac_(WMF)/Analysis_gotchas>
- Analytics API 更新日志（2020-04-29 加入 automated 类型）：<https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/changelog.html>
- Analytics API 浏览量与 agent 类型说明：<https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/concepts/page-views.html>
- 浏览量数据文件（`pageview_complete`）说明：<https://dumps.wikimedia.org/other/pageview_complete/readme.html>
- Alis 等（2015），WebSci '15：<https://doi.org/10.1145/2786451.2786925>
- Khadivi 和 Ramakrishnan（2016），AAAI 30(2)：<https://doi.org/10.1609/aaai.v30i2.19078>
- Donovan 等（2017），*Statistical Journal of the IAOS* 33(4)：<https://content.iospress.com/articles/statistical-journal-of-the-iaos/sji160320>
- Eustache 和 Favier（2026-07-20），ACSS-DIG 博客：<https://acss-dig.psl.eu/blog/behind-the-content-wikipedia-mobile-views-and-tourism-activity>
