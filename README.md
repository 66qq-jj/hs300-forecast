# 沪深300 五日收益预测（Top5 组合）

## 一、项目简介

本项目为 GDUF AI Studio 2026 招新考核方向二的参赛作品。

赛题要求：在 T 日收盘后，从沪深300成分股（300 只）中最多选出 5 只，分配合计 100% 的权重，持有至 T+5，按组合收益评分。

**技术栈**：Python 3.12 + LightGBM（回归）+ pandas / numpy / akshare；容器化使用 Docker（linux/amd64）。

**方案简述**：构建 35 维技术特征，训练 LightGBM 回归模型预测个股未来 5 日收益，取预测分数最高的 5 只等权持有，并以 5 日反转、随机选股两组作为对照，通过年度滚动回测验证有效性。

## 二、团队信息

| 成员 | 分工 |
| --- | --- |
| 刘嘉琪 | 数据获取与清洗、特征工程、模型训练与预测、组合构建、容器化封装、回测验证、文档撰写 |

> 本项目由上述成员独立完成。
## 三、目录结构
baseline/
├── src/
│ ├── features.py 数据加载、特征工程、标签与数据集构建
│ ├── train.py LightGBM 训练
│ ├── predict.py 指定交易日选 Top5，输出 result.csv
│ ├── naive.py 5 日反转对照
│   ├── backtest.py     年度滚动回测（LightGBM / 反转 / 随机）
│ └── score.py 组合收益评分与提交格式校验
├── scripts/
│ ├── get_data.py 数据获取脚本（akshare 爬取 300 只后复权日线）
│ └── fix_calendar.py 交易日历生成脚本
├── tools/
│ └── run_container.py 容器批量运行与评分
├── data/ 行情快照与特征缓存（不入库）
├── models/ 模型文件（不入库）
├── output/ 预测结果（不入库）
├── reports/ 回测指标（汇总入库，明细不入库）
├── Dockerfile 提交镜像定义
├── run.sh 容器入口：训练 + 预测
├── train.sh 单独训练
├── test.sh 单独预测（需已有模型）
└── requirements.txt 依赖清单


## 四、环境搭建

**Python 3.12**（本地与镜像一致）：

```bash
pip install -r requirements.txt
主要依赖：lightgbm、pandas、numpy、scikit-learn（版本见 requirements.txt）。

五、数据说明
5.1 数据来源
因未获取到主办方提供的冻结快照，本项目自行从公开行情源爬取：

来源：akshare（东方财富公开行情接口）
抓取脚本：scripts/get_data.py
抓取日期：2026-11-29
范围：universe.csv 全部 300 只成分股，2018-01-02 至 2026-10-30，日线，后复权
未引入付费数据、券商数据及任何测试窗口信息
生成文件（data/ 目录）：
文件	         内容
train.csv.gz	300 只成分股日线，后复权
universe.csv	股票池，300 只
index.csv	沪深300指数日线，截至 2026-10-30
calendar.csv	交易日列表
meta.json	来源、复权方式、截止日
5.2 数据一致性说明
自行爬取的数据与官方快照存在微小偏差（主要来自复权因子算法差异），但字段结构、股票池、时间区间已严格对齐。

## 六、运行命令

以下命令均在本目录（`baseline/`）执行。

```bash
# 1. 训练
python src/train.py --data data --models models

# 2. 预测：输出恰好 5 行、权重合计为 1
python src/predict.py --data data --models models --date 2026-10-30 --out output/result.csv

# 3. 对照基准：过去 5 日跌幅最大的 5 只，等权
python src/naive.py --data data --date 2026-10-30 --out output/naive_result.csv

# 4. 年度滚动回测
python src/backtest.py --data data --out reports
run.sh 会先训练再预测，适合按容器入口一键跑完。

Docker
# 构建（评测环境为 linux/amd64）
docker build -t team01 .

# 本地验证：数据只读挂载、无网络、输出写到 /app/output
docker run --rm --network none \
  -v "$PWD/data:/app/data:ro" \
  -v "$PWD/output:/app/output" \
  team01

# 导出提交文件
docker save -o team01.tar team01

容器约定：

数据挂载在 /app/data（只读），结果写到 /app/output/result.csv
预测日由挂载数据自动确定，未写死日期
评测时无网络，全部计算在容器内完成，不依赖外部服务
镜像支持 linux/amd64
## 七、方法与结果

### 7.1 方法

- **标签**：`open(T+5) / open(T+1) - 1`，与评分口径一致；训练时缩尾至 ±30%。
- **样本**：每个自然周最后一个交易日取一个横截面；只保留上市满 120 个交易日、标签可得的样本。本轮训练样本 117,556 行。
- **特征（35 维）**：动量（1/5/10/20/60/120 日）、波动率、均线偏离、区间位置、回撤、52 周高低点距离、量比、成交额比、换手率、60 日 Beta 与相关性、偏度峰度，以及当日横截面百分位排名（`cs_*`）等。
- **模型**：LightGBM 回归，500 棵树、学习率 0.03、31 叶、`min_child_samples=50`，固定随机种子 42 并开启确定性训练。
- **组合**：预测分数最高的 5 只等权，权重各 0.2。

### 7.2 回测结果

年度扩展窗口：每年只用此前数据训练，预测当年每个周末横截面，样本外滚动前进。2019–2026 共 **400 个横截面**，组合收益按 T+1 开盘到 T+5 开盘计算。

| 策略 | 平均组合收益 | 全池平均 | 平均超额 | 正收益周占比 | 跑赢全池占比 |
| --- | --- | --- | --- | --- | --- |
| **LightGBM Top5（本方案）** | **0.8086%** | 0.1867% | **0.6220%** | 56.50% | 54.25% |
| 5 日反转 Top5 | 0.4822% | 0.1867% | 0.2956% | 53.75% | 49.25% |
| 随机 Top5 | 0.3377% | 0.1867% | 0.1510% | 52.25% | 49.75% |

本方案平均超额收益为随机选股的 **4.1 倍**、5 日反转的 **2.1 倍**；跑赢全池占比同为三组中最高。

完整指标见 `reports/backtest_metrics.json`。

## 十、复现性

固定数据快照与依赖版本后，训练与预测结果可复现。随机种子为 42，LightGBM 开启 `deterministic`。
