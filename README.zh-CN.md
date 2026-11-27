# Ghost Readers（幽灵读者）

[English](README.md) | **中文**

维基百科上城市、街区和地标页面的"真人"浏览量里，有多少其实是没被识别出来的机器人？

NYU Big Data 课程项目，2026 年秋季。组员：Kevin Lin、Haozheng Liu、Haoyi Liu。

**进度**（最后更新 2026-11-19）：第一周的数据核查已经完成。Spark 数据管道和机器人检测器还没有放进这个仓库。期末展示在 2026-12-10。按日期记录的工作日志见 [PROGRESS.md](PROGRESS.md)（英文）。

## 背景

研究者常把维基百科城市词条的每日浏览量当作游客兴趣的指标。Alis 等（2015）用它来实时估计英国出境游人数；Khadivi 和 Ramakrishnan（2016）用它预测夏威夷的旅游需求；Donovan 等（2017）发现，城市页面浏览量和后续几期的官方旅游指标相关。Eustache 和 Favier（2026）把雅高（Accor）酒店的入住间夜数和 704 个法国城市 2018–2025 年的维基百科流量做了匹配。这些研究用的都是 Wikimedia 标为 `user`（即真人）的浏览量。

这个标签由 Wikimedia 的机器人过滤器决定，而过滤器会漏掉一部分机器人：

- Wikimedia 工程师在 Phabricator 任务 T238357 里写道：当时测得的机器人流量约占 20%，实际总体可能还要再高 5–8 个百分点。
- 2020-04-29，Wikimedia 在 Pageviews API 里加了第二种机器人标签 `automated`。自报身份的爬虫标为 `spider`。
- 2025 年 5 月前后，Wikimedia 发现"真人"流量异常偏高，主要来自巴西。它更新了机器人检测规则，重新分类了 2025 年 3–8 月的流量，并报告修正后真人浏览量比 2024 年同期低约 8%（Diff 博客，2025-10-17）。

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

## 接下来的方案

旧标签已经没有了，所以 11-19 定的方案是：

1. 用被重写的几个月（新标签）训练一个机器人检测器。
2. 把它用到 2025-01-01 至 03-20（仍是旧标签）的数据上，估计旧过滤器漏掉了多少"真人"浏览。
3. 把 2025-03-20 和 03-21 当作自然实验：相邻两天、同一季节，但用的是新旧两套检测规则。
4. 往数据里注入合成的机器人流量，检验检测器能不能抓出来。

## 仓库结构

```
.
├── README.md              英文说明
├── README.zh-CN.md        本文件
├── PROGRESS.md            按日期的工作日志（11-17、11-19），英文
├── check_relabel.py       某一天 10 个城市页面的数据文件 vs. API 核对
├── fetch_week1.py         重新下载 results/ 背后的原始数据
├── raw/                   大的数据文件，不进 git（见 raw/README.md）
└── results/               第一周的结果表和图
```

## 怎么运行脚本

需要 Python 3.8 或更新版本（只用标准库），并且能直接访问 `dumps.wikimedia.org` 和 `wikimedia.org`。

1. 克隆仓库：

   ```
   git clone https://github.com/k4ju1/ghost-readers.git
   cd ghost-readers
   ```

2. Wikimedia 要求每个请求的 User-Agent 里带联系方式。打开 `check_relabel.py` 和 `fetch_week1.py`，把 `USER_AGENT` 里的邮箱换成你自己的。

3. 按需运行：

   | 命令 | 做什么 | 耗时和大小 | 输出 |
   |---|---|---|---|
   | `python check_relabel.py --headers-only` | 读取 6 个日期的 user 和 automated 数据文件的大小与 `Last-Modified` | 几秒 | `results/dump_last_modified.csv` |
   | `python check_relabel.py` | 先做上一步，再下载 2025-05-25 的 user 文件，逐行找出 10 个城市页面，和 API 对比 | 下载 617 MB，约 5–15 分钟 | `raw/pageviews-20250525-user.bz2`、`results/dump_vs_api_2025-05-25.csv` |
   | `python check_relabel.py --date YYYY-MM-DD` | 对另一天做同样的核对 | 一个 user 数据文件 | `results/dump_vs_api_YYYY-MM-DD.csv` |
   | `python fetch_week1.py` | 2024 年 1 月至 2026 年 10 月的数据文件生成时间；全部项目、英文、葡文和 10 个城市页面的每日 user、automated、spider 浏览量 | 73 个小请求，不下载大文件 | `results/raw_week1/*.csv` |

`fetch_week1.py` 会在 `results/raw_week1/` 下生成三个文件：`dump_file_dates.csv`、`api_aggregate_daily.csv`、`api_city_pages_daily.csv`。这几个文件很小，请提交到仓库，并在提交信息里写上运行日期，因为 Wikimedia 以后可能还会改这些数字。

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

11-17 的这几张表，用的是和 `fetch_week1.py` 相同的 API 接口和目录列表，但当时做聚合的代码没有保存下来。能从文件本身确认的：

- automated 占比 = automated / (user + automated)，不含 spider。这和 `api_city_pages_2025-05-25.csv` 的每一行完全一致，和 `monthly_agent_share.csv` 的每一行在四舍五入误差内一致。葡文的几行最多差 0.6 个百分点，因为浏览量那两列只保留到 0.1 百万。
- 还不确定的：`city_pages_by_period.csv` 里时段占比是"浏览量加总后相除"还是"每日占比取平均"；`dump_regeneration_windows.csv` 里，数据日期和 `Last-Modified` 相隔多少天才算"被重写"。

待办清单的第一项，就是写脚本把这些表重新算出来。

## 数据说明

- **数据文件格式**：每个日文件（`pageviews-YYYYMMDD-user.bz2`、`...-automated.bz2`）是 bzip2 压缩的文本，每行对应一个维基、一个页面、一种访问方式，字段用空格分隔：`wiki title page_id access daily_total hourly_counts`。有些行没有 `page_id`，只有 5 个字段，所以 `check_relabel.py` 从右往左按位置读数字字段。`hourly_counts` 里小时用字母表示（A = 0 点，X = 23 点）。
- **命名**：数据文件和 API 里的维基代码都写成 `pt.wikipedia` 这样。页面标题用下划线（`São_Paulo`），传给 API 时要做 URL 编码。
- **重写**：见发现 2。一个数字只有和对应文件的 `Last-Modified` 一起记下来才能复现。
- **小页面**：每天浏览量低于约 100 的页面（比如葡文 Salvador），占比波动很大。
- **一处没对上的地方**：`dump_regeneration_windows.csv` 把 2025 年第一段的重写时间写成 9 月 27–30 日，而 PROGRESS.md 11-19 的记录说 03-21 的文件生成于 9 月 26 日。运行 `fetch_week1.py` 之后，用 `results/raw_week1/dump_file_dates.csv` 核对一下。

## 待办

仓库里没有 2026-11-19 之后的内容。下面的目标日期来自 11-19 的计划。如果你在仓库外已经做了其中某项，请把代码放进来，并在 PROGRESS.md 里加一条带日期的记录。

- [ ] 写 `analyze_week1.py`：从 `results/raw_week1/` 重新算出 `results/` 里 11-17 的每张表和那张图，和现有文件核对数字，并确定上面列出的几个定义。
- [ ] 从 Wikidata 整理城市、街区和地标页面清单（目标 11-18 至 11-23）。
- [ ] 把 2025-03-14 至 03-27 的 user 和 automated 数据文件下载到 `raw/`（目标 11-18 至 11-23）。user 文件每天约 0.5–0.6 GB；我们查过的 automated 文件在 0.2–0.9 GB 之间。
- [ ] Spark 管道：解析数据文件，写成 Parquet，按 `page_id` 关联，构建逐小时特征（目标 11-24 至 11-30）。
- [ ] 检测器；用注入的合成机器人流量做验证；比较修正前后的城市排名（目标 12-01 至 12-06）。
- [ ] 图表、slides、期末展示（12-07 至 12-10）。
- [ ] 查一下 Internet Archive 有没有保存 2025 年 3–8 月的原始数据文件。如果有，新旧标签对比就能做了。
- [ ] 可能的第二个案例：Phabricator 任务 T413027 报告，2025 年 11 月起"user"流量虚高，其中很多来自越南，经过一家被爬虫使用的住宅代理服务商。它的时间和发现 2 里两批重写的数据日期重叠（2025 年 12 月，以及 2026-01-01 至 04-06）。

## 参考来源

访问日期：2026-11-27。完整引用格式见 [英文 README](README.md#sources)。

- Wikimedia Foundation，"New user trends on Wikipedia"，*Diff*，2025-10-17：<https://diff.wikimedia.org/2025/10/17/new-user-trends-on-wikipedia/>
- Phabricator T238357（大流量机器人尖峰检测）：<https://phabricator.wikimedia.org/T238357>
- Phabricator T413027（2025 年 11 月起 user 流量虚高）：<https://phabricator.wikimedia.org/T413027>
- Analytics API 更新日志（2020-04-29 加入 automated 类型）：<https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/changelog.html>
- Analytics API 浏览量与 agent 类型说明：<https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/concepts/page-views.html>
- 浏览量数据文件（`pageview_complete`）说明：<https://dumps.wikimedia.org/other/pageview_complete/readme.html>
- Alis 等（2015），WebSci '15：<https://doi.org/10.1145/2786451.2786925>
- Khadivi 和 Ramakrishnan（2016），AAAI 30(2)：<https://doi.org/10.1609/aaai.v30i2.19078>
- Donovan 等（2017），*Statistical Journal of the IAOS* 33(4)：<https://content.iospress.com/articles/statistical-journal-of-the-iaos/sji160320>
- Eustache 和 Favier（2026-07-20），ACSS-DIG 博客：<https://acss-dig.psl.eu/blog/behind-the-content-wikipedia-mobile-views-and-tourism-activity>
