---
title: "SQL 教学文档：正常写法 vs 变量写法 "
date: "2025-09-05 16:11:54"
published_at: "2025-09-05T08:11:54.795380497Z"
slug: "sql-教学文档：正常写法-vs-变量写法 "
permalink: "/archives/sql-%E6%95%99%E5%AD%A6%E6%96%87%E6%A1%A3%EF%BC%9A%E6%AD%A3%E5%B8%B8%E5%86%99%E6%B3%95-vs-%E5%8F%98%E9%87%8F%E5%86%99%E6%B3%95%20"
author: "Ethan Wilkins"
categories: ["编程基础"]
tags: ["SQL", "MYSQL", "数学", "金融"]
excerpt: "SQL 教学文档：正常写法 vs 变量写法 一、背景介绍 MACD 指标常用于金融量化分析，核心计算公式： EMA12 = 12 日指数移动平均 EMA26 = 26 日指数移动平均 DIF = EMA12 - EMA26 DEA = DIF 的 9 日 EMA MACD = 2 × (DIF -"
cover: "https://image.baidu.com/search/down?url=https://tvax3.sinaimg.cn//large/0072Vf1pgy1foxli1p0fxj31hc0u0nmj.jpg"
cover_file: null
halo_post: "c47f6438-9d93-4c76-8297-a959294aebde"
halo_head_snapshot: "ef593b51-570b-4193-ac14-974aa2b585ee"
halo_base_snapshot: "28b63d35-bcc2-4955-885e-7092e0443a3b"
halo_raw_type: "markdown"
restored_by: "base+patch"
in_current_site: false
---

# SQL 教学文档：正常写法 vs 变量写法

## 一、背景介绍

MACD 指标常用于金融量化分析，核心计算公式：

1. EMA12 = 12 日指数移动平均
2. EMA26 = 26 日指数移动平均
3. DIF = EMA12 - EMA26
4. DEA = DIF 的 9 日 EMA
5. MACD = 2 × (DIF - DEA)

难点：EMA 是递推公式，不能直接用 `AVG()` 这种窗口函数来算。

---

## 二、正常写法（递归 CTE）

### 原理

- MySQL 8.0 支持 **递归 CTE**，可以一行行地递推计算。
- 第一天初始化 EMA = 当日收盘价，DEA = DIF。
- 后续每天按公式迭代。

### 示例 SQL

```sql
WITH RECURSIVE ema_calc AS (
    -- 初始化：取最早一天
    SELECT
        date,
        normalization_net_asset_value AS price,
        normalization_net_asset_value AS ema12,
        normalization_net_asset_value AS ema26,
        0.0 AS dea
    FROM funds_normalization
    WHERE date = (SELECT MIN(date) FROM funds_normalization)

    UNION ALL

    -- 递推计算
    SELECT
        f.date,
        f.normalization_net_asset_value AS price,
        e.ema12 + (2.0/13) * (f.normalization_net_asset_value - e.ema12) AS ema12,
        e.ema26 + (2.0/27) * (f.normalization_net_asset_value - e.ema26) AS ema26,
        e.dea + (2.0/10) * (( (e.ema12 + (2.0/13) * (f.normalization_net_asset_value - e.ema12))
                            - (e.ema26 + (2.0/27) * (f.normalization_net_asset_value - e.ema26))) - e.dea) AS dea
    FROM ema_calc e
    JOIN funds_normalization f
      ON f.date = (SELECT MIN(date) FROM funds_normalization WHERE date > e.date)
)
SELECT
    date,
    price,
    ema12,
    ema26,
    (ema12 - ema26) AS dif,
    dea,
    2 * ((ema12 - ema26) - dea) AS macd
FROM ema_calc;
```

### 特点

✅ 可读性强，逻辑清晰
❌ 每次递归要扫表，性能差，数据量大时速度慢

---

## 三、变量写法（性能优化）

### 原理

- MySQL 用户变量可以在 `SELECT` 中保存中间结果。
- 按 `ORDER BY date` 顺序遍历数据，逐行迭代计算 EMA、DEA。
- 只需一次扫描，性能 O(n)。

### 示例 SQL

```sql
-- 初始化变量
SET @ema12 := NULL;
SET @ema26 := NULL;
SET @dea   := 0.0;

SELECT
    date,
    price,
    @ema12 := IF(@ema12 IS NULL, price, @ema12 + (2.0/13) * (price - @ema12)) AS ema12,
    @ema26 := IF(@ema26 IS NULL, price, @ema26 + (2.0/27) * (price - @ema26)) AS ema26,
    (@ema12 - @ema26) AS dif,
    @dea   := IF(@ema12 IS NULL, 0.0, @dea + (2.0/10) * ((@ema12 - @ema26) - @dea)) AS dea,
    2 * ((@ema12 - @ema26) - @dea) AS macd
FROM (
    SELECT date, normalization_net_asset_value AS price
    FROM funds_normalization
    ORDER BY date
) t;
```

### 特点

✅ 高性能（一次扫描即可）
✅ 代码简洁
❌ 可移植性差（依赖 MySQL 用户变量，Oracle/SQL Server 不一定支持）
❌ 逻辑不如 CTE 直观

---

## 四、两种方法对比

| 对比项   | 正常写法（递归 CTE）   | 变量写法（用户变量）  |
| -------- | ---------------------- | --------------------- |
| 可读性   | 清晰，接近数学公式     | 偏技巧，初学者难懂    |
| 性能     | 慢，O(n²)             | 快，O(n)              |
| 可移植性 | 高（标准 SQL）         | 低（依赖 MySQL 特性） |
| 适合场景 | 教学、逻辑验证、小数据 | 实际生产、大数据量    |

---

## 五、总结

- **递归 CTE**：适合教学和原理展示，逻辑直观但慢。
- **用户变量**：适合实战和大数据分析，性能好但写法技巧性强。

👉 在实际项目里，**推荐先用变量写法算 EMA/MACD**，如果要跨平台或写报告，可以用递归 CTE 展示公式逻辑。
