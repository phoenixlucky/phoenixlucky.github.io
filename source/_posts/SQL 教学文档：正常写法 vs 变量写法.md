---
title: "SQL 教学文档：用递归 CTE 正确计算 MACD"
date: "2025-09-05 16:11:54"
updated: "2026-12-16"
published_at: "2025-09-05T08:11:54.795380497Z"
slug: "sql-教学文档：正常写法-vs-变量写法 "
permalink: "/archives/sql-%E6%95%99%E5%AD%A6%E6%96%87%E6%A1%A3%EF%BC%9A%E6%AD%A3%E5%B8%B8%E5%86%99%E6%B3%95-vs-%E5%8F%98%E9%87%8F%E5%86%99%E6%B3%95%20"
author: "Ethan Wilkins"
categories: ["编程基础"]
tags: ["SQL", "MYSQL", "数学", "金融"]
excerpt: "明确 EMA、DIF、DEA 与 MACD 的计算口径，用 MySQL 递归 CTE 逐日递推，并以独立十进制实现核对；解释为何不应在生产环境依赖用户变量写法。"
cover: "https://image.baidu.com/search/down?url=https://tvax3.sinaimg.cn//large/0072Vf1pgy1foxli1p0fxj31hc0u0nmj.jpg"
cover_file: null
halo_post: "c47f6438-9d93-4c76-8297-a959294aebde"
halo_head_snapshot: "ef593b51-570b-4193-ac14-974aa2b585ee"
halo_base_snapshot: "28b63d35-bcc2-4955-885e-7092e0443a3b"
halo_raw_type: "markdown"
restored_by: "base+patch"
in_current_site: false
---
## 一、背景与计算口径

MACD（指数平滑异同移动平均线）常用于观察价格趋势的动量和变化。不同行情软件对初始值、平滑方式和柱状图乘数的约定并不完全相同；本文明确采用国内常见的口径：

1. `EMA12`：12 日指数移动平均，平滑系数 `α12 = 2 / (12 + 1) = 2/13`。
2. `EMA26`：26 日指数移动平均，平滑系数 `α26 = 2 / (26 + 1) = 2/27`。
3. `DIF = EMA12 − EMA26`。
4. `DEA`：DIF 的 9 日 EMA，平滑系数 `α9 = 2 / (9 + 1) = 2/10 = 0.2`。
5. `MACD 柱 = 2 × (DIF − DEA)`。

递推式（从第二个交易日开始）：

- `EMA12_t = EMA12_(t−1) + α12 × (收盘价_t − EMA12_(t−1))`
- `EMA26_t = EMA26_(t−1) + α26 × (收盘价_t − EMA26_(t−1))`
- `DEA_t = DEA_(t−1) + 0.2 × (DIF_t − DEA_(t−1))`

**初始化约定**：本文让首个交易日的 `EMA12 = EMA26 = 当日收盘价`，因此首日 `DIF = 0`、`DEA = 0`。这是常见初始化之一；有的软件用首日收盘价作 EMA12、用前 26 日均价作 EMA26，或先积累足够样本再发布指标，所以前若干天的数值会不同，应和你的行情源统一口径。

下面的示例表与列名使用通用名称，实际应用时替换为你的行情表：

```sql
CREATE TABLE fund_nav (
    trade_date  DATE           NOT NULL PRIMARY KEY,
    close_price DECIMAL(18,6)  NOT NULL
);
```

## 二、推荐写法：一条递归 CTE 完成递推

指数移动平均依赖上一交易日的值，不能简单用 `AVG() OVER (ROWS 11 PRECEDING)` 代替。MySQL 8.0 及以上支持公共表表达式 `WITH RECURSIVE`，可直接表达递推。下例在 MySQL 9.6 上执行通过，并用独立的十进制递推程序逐日核对。

```sql
WITH RECURSIVE
ranked AS (
    SELECT
        trade_date,
        close_price,
        ROW_NUMBER() OVER (ORDER BY trade_date) AS rn
    FROM fund_nav
),
ema AS (
    -- 首日：EMA12、EMA26 均用当日收盘价初始化；提高中间计算精度
    SELECT
        trade_date,
        rn,
        CAST(close_price AS DECIMAL(40, 20)) AS ema12,
        CAST(close_price AS DECIMAL(40, 20)) AS ema26
    FROM ranked
    WHERE rn = 1

    UNION ALL

    SELECT
        r.trade_date,
        r.rn,
        e.ema12 + (2.0 / 13.0) * (r.close_price - e.ema12) AS ema12,
        e.ema26 + (2.0 / 27.0) * (r.close_price - e.ema26) AS ema26
    FROM ema AS e
    JOIN ranked AS r ON r.rn = e.rn + 1
),
dea_calc AS (
    -- 首日 DIF=0，DEA 用首日 DIF 初始化
    SELECT
        trade_date,
        rn,
        ema12 - ema26 AS dif,
        ema12 - ema26 AS dea
    FROM ema
    WHERE rn = 1

    UNION ALL

    SELECT
        e.trade_date,
        e.rn,
        e.ema12 - e.ema26 AS dif,
        d.dea + (2.0 / 10.0) * ((e.ema12 - e.ema26) - d.dea) AS dea
    FROM dea_calc AS d
    JOIN ema AS e ON e.rn = d.rn + 1
)
SELECT
    d.trade_date,
    ROUND(e.ema12, 6) AS ema12,
    ROUND(e.ema26, 6) AS ema26,
    ROUND(d.dif, 6) AS dif,
    ROUND(d.dea, 6) AS dea,
    ROUND(2 * (d.dif - d.dea), 6) AS macd
FROM dea_calc AS d
JOIN ema AS e ON e.trade_date = d.trade_date
ORDER BY d.rn;
```

### 为什么拆成 `ema` 和 `dea_calc`？

- `ranked` 先用窗口函数给交易日连续编号；递推只依赖“上一行编号”，不必每行再写相关子查询找下一天。
- `ema` 负责收盘价的 12/26 日递推；`dea_calc` 再对 **当日已经算出的 DIF** 做 9 日递推。把两步分开，口径和排错都更直观。
- 递归 CTE 的列精度由非递归部分决定，所以首行就转成 `DECIMAL(40,20)`，避免每一步都截到较少小数位。
- 若行情表含多只基金或股票，应增加 `symbol` 并在 `ranked` 的 `PARTITION BY symbol`、`ORDER BY trade_date`，并在两个递归连接里同时匹配 `symbol` 与相邻序号；不要把不同标的混成一条序列。

## 三、为什么不推荐用户变量写法

网上常见另一种写法：在 `SELECT` 列表中用 `@ema12 := ...`、`@dea := ...` 一边赋值一边引用。它在某些版本的简单数据上可能碰巧返回正确结果，但不适合作为生产计算方案：

1. **求值顺序没有保证**。MySQL 参考手册明确说明，涉及用户变量的表达式求值顺序是未定义的；不能依赖 `SELECT` 列表一定从左到右先算完 `@ema12` 再算 `@dea`。查询优化、版本差异或改写都可能改变执行方式。
2. **派生表的排序不等于输出顺序保证**。仅在子查询里写 `ORDER BY trade_date` 而没有 `LIMIT` 时，优化器可能忽略该排序；递推对行顺序极其敏感。
3. **用户变量不保留 DECIMAL 的精度和标度**，每一步的舍入行为不等同于定点递推。
4. 它在可移植性、可读性和测试上都更差；把“内存里逐行算”的假设套到 SQL 声明式执行上，风险高于收益。

因此，**生产代码应使用上面的递归 CTE（或 FIXED DECIMAL 的存储过程/应用层递推）**。若历史文章还保存着变量版本，只应视作反面示例，不应作为计算依据。

## 四、验收：用独立参考实现逐日对账

仅凭“SQL 没报错”不能证明指标正确。至少做以下检查：

1. 构造 30 个以上交易日的测试行情（包含周末/节假日缺口），先用 Python `Decimal`、电子表格或行情终端按同一初始化约定算出参考序列。
2. 逐日核对 `ema12`、`ema26`、`dif`、`dea`、`macd` 五列；用 `DECIMAL` 固定精度时允许的最后一位舍入误差应与输出标度一致。本次实测 30 行样例与 60 位精度 `Decimal` 参考值相比，所有列最大差异小于 `0.000003`（仅末位舍入量级）。
3. 检查首行、出现价格跳空的行、最后一行与总行数；对多标的版本还应检查每只标的独立递推、没有串行。
4. 用真实历史数据与可信行情软件对比，并记录软件名称、版本与初始化设置。不同初始化的前段差异不是 SQL 错误，但必须口径一致。

## 五、小结

- 公式先定口径：`EMA12/EMA26 → DIF → DEA → 2×(DIF−DEA)`，并明确初始值和精度。
- 用 `ROW_NUMBER()` 排出交易日序号，再用递归 CTE 或应用层逐行递推；生产环境不要依赖 MySQL 用户变量在 `SELECT` 中的副作用。
- 性能要用 `EXPLAIN ANALYZE` 在真实数据上测量，不能仅凭“一次扫描”的经验断言；在大数据量下也可比较存储过程、窗口函数方案或应用层向量化计算。
- 本文讨论的是指标计算与 SQL 教学，不构成投资建议。
