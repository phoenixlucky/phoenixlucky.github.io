---
title: "归一化（Normalization） 数据标准化缩放常见方法"
date: "2025-09-04 15:55:21"
published_at: "2025-09-04T07:55:21.417249541Z"
slug: "归一化（normalization）-数据标准化缩放常见方法"
permalink: "/archives/%E5%BD%92%E4%B8%80%E5%8C%96%EF%BC%88normalization%EF%BC%89-%E6%95%B0%E6%8D%AE%E6%A0%87%E5%87%86%E5%8C%96%E7%BC%A9%E6%94%BE%E5%B8%B8%E8%A7%81%E6%96%B9%E6%B3%95"
author: "Ethan Wilkins"
categories: ["编程基础"]
tags: ["数学", "SQL", "数据分析", "进阶"]
excerpt: "梳理 Min-Max、Z-Score、小数定标、Log、分位数、Max-Abs、Robust 与 L2 归一化的公式和适用场景。"
cover: "https://image.baidu.com/search/down?url=https://tvax3.sinaimg.cn//large/0072Vf1pgy1foxkd05wctj31hc0u0nff.jpg"
cover_file: null
halo_post: "ff12c0fe-0bea-4b2e-814e-2f457dc6947d"
halo_head_snapshot: "38aeedb2-406d-4bc7-a473-bf1275802b0a"
halo_base_snapshot: "a13689b9-28fb-4a03-a797-dce98df1e918"
halo_raw_type: "markdown"
restored_by: "base+patch"
in_current_site: false
---

## 1. Min-Max 归一化（常见）

公式：

`x′ = (x − min(x)) / (max(x) − min(x))`

- **范围**：把数据映射到 [0,1] 或其他区间。
- **优点**：直观，保留原始分布比例。
- **缺点**：受极端值影响很大。

---

## 2. Z-Score 标准化（零均值单位方差）

公式：

`x′ = (x − μ) / σ`

其中 μ 是均值，σ 是标准差（总体标准差）；样本标准差常用于估计总体标准差。

- **范围**：不固定，但均值 = 0，标准差 = 1。
- **优点**：消除量纲差异，常用于梯度下降等优化。
- **缺点**：均值和标准差都会受极端值影响；标准化不会把数据变成正态分布。

---

## 3. 小数定标归一化（Decimal Scaling）

公式：

`x′ = x / 10^k`

其中 k 取使得 |x′| < 1 的最小整数。

- **例子**：如果数据在 [–985, 962]，则取 k = 3，数据缩放到 [–0.985, 0.962]。
- **优点**：计算快，适合大整数。
- **缺点**：不考虑分布特征。

---

## 4. Log/对数缩放

公式：

`x′ = log(x + 1)`

- **适用**：数据分布极度偏斜（长尾），如收入、点击次数。
- **优点**：压缩大值区间，相对保留小值之间的差异。
- **缺点**：要求数据非负。

---

## 5. 分位数归一化（Quantile Normalization）

- 方法：将多个样本的分布对齐到同一个参考分布，使各样本在同一分位点取相同的值；它不等于把单个观测值换算成百分位排名。
- **适用**：多个样本或批次之间的整体分布差异很大，希望对齐后再比较（常见于基因表达等组学数据）。
- **注意**：单纯的百分位映射通常称为分位数缩放或排名变换，应和多样本的分位数归一化区分。

---

## 6. Max-Abs 缩放

公式：

`x′ = x / max(|x|)`

- **范围**：[-1, 1]。
- **适用**：稀疏矩阵（文本 TF-IDF），不破坏稀疏性。

---

## 7. Robust Scaling（基于中位数和 IQR）

公式：

`x′ = (x − median(x)) / IQR(x)`

其中 IQR = Q3 − Q1。

- **适用**：有极端值时，效果比 Z-Score 更稳健。

---

## 8. 单位向量归一化（L2 Norm）

公式：

`x′ = x / ‖x‖₂`

- **适用**：向量（如文本 embedding），保证长度为 1。
- **范围**：每个样本向量的范数归一化。

---

### SQL 里能直接做的

- **Min-Max** ✅
- **Z-Score** ✅（用 `AVG()` 和 `STDDEV()`）
- **Max-Abs** ✅
- **Decimal Scaling** ✅
- **Log 缩放** ✅

更复杂的（分位数归一化、Robust Scaling、单位向量归一化）通常在 Python/R 里做更方便。

---

✅ **行动建议**

- 如果只是表内数值清洗 → 用 SQL 做 Min-Max 或 Z-Score。
- 如果要喂给对特征尺度敏感的机器学习模型 → 常选 Z-Score 或 Robust；树模型通常不需要缩放。
- 如果数据有极端值/偏斜 → 考虑 Log 或分位数。
- 如果是文本向量 → 单位向量归一化。
