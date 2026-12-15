---
title: "SQL 小抄表（带中文说明 + 示例）"
date: "2025-08-29 16:25:52"
published_at: "2025-08-29T08:25:52.199393371Z"
slug: "sql-小抄表（带中文说明-+-示例）"
permalink: "/archives/sql-%E5%B0%8F%E6%8A%84%E8%A1%A8%EF%BC%88%E5%B8%A6%E4%B8%AD%E6%96%87%E8%AF%B4%E6%98%8E-%2B-%E7%A4%BA%E4%BE%8B%EF%BC%89"
author: "Ethan Wilkins"
categories: ["编程基础"]
tags: ["数据分析", "进阶", "MYSQL", "SQL"]
excerpt: "SQL 小抄表（带中文说明 + 示例） 1. 基础命令 SELECT：选择要查询的列 SELECT name, salary FROM employees;\n WHERE：筛选符合条件的记录 SELECT * FROM employees WHERE age > 30;\n<"
cover: "https://image.baidu.com/search/down?url=https://tvax3.sinaimg.cn//large/a15b4afegy1fmvk7tr7moj21hc0u04qp.jpg"
cover_file: null
halo_post: "23d7612e-77d2-474e-a267-6fe885c98eac"
halo_head_snapshot: "42cf19d4-2985-47da-add5-0b850fe2529a"
halo_base_snapshot: "42cf19d4-2985-47da-add5-0b850fe2529a"
halo_raw_type: "markdown"
restored_by: "base"
in_current_site: false
---

# SQL 小抄表（带中文说明 + 示例）

## 1. 基础命令

- **SELECT**：选择要查询的列

  ```sql
  SELECT name, salary FROM employees;
  ```

- **WHERE**：筛选符合条件的记录

  ```sql
  SELECT * FROM employees WHERE age > 30;
  ```

- **FROM**：指定数据表

  ```sql
  SELECT * FROM employees FROM employees;
  ```

- **AS (别名)**：给列或表取临时名字

  ```sql
  SELECT name AS employee_name FROM employees;
  ```

- **DISTINCT**：去除重复值

  ```sql
  SELECT DISTINCT age FROM employees;
  ```

------

## 2. 数据聚合

- **COUNT**：统计行数

  ```sql
  SELECT COUNT(*) FROM employees;
  ```

- **SUM**：求和

  ```sql
  SELECT SUM(salary) FROM employees;
  ```

- **AVG**：平均值

  ```sql
  SELECT AVG(salary) FROM employees;
  ```

- **MIN / MAX**：最小值、最大值

  ```sql
  SELECT MIN(age), MAX(age) FROM employees;
  ```

- **GROUP BY**：分组聚合

  ```sql
  SELECT age, COUNT(*) FROM employees GROUP BY age;
  ```

- **HAVING**：对分组结果进行过滤

  ```sql
  SELECT age, COUNT(*) FROM employees GROUP BY age HAVING COUNT(*) > 2;
  ```

------

## 3. 数据修改

- **INSERT**：插入数据

  ```sql
  INSERT INTO employees (name, age, salary) VALUES ('Tom', 28, 5000);
  ```

- **UPDATE**：更新数据

  ```sql
  UPDATE employees SET salary = 6000 WHERE name = 'Tom';
  ```

- **DELETE**：删除数据

  ```sql
  DELETE FROM employees WHERE age < 25;
  ```

- **TRUNCATE**：清空表数据（不可回滚）

  ```sql
  TRUNCATE TABLE employees;
  ```

------

## 4. 数据过滤

- **BETWEEN**：范围筛选

  ```sql
  SELECT * FROM employees WHERE age BETWEEN 25 AND 35;
  ```

- **LIKE**：模糊匹配

  ```sql
  SELECT * FROM employees WHERE name LIKE 'A%';
  ```

- **IN**：多值匹配

  ```sql
  SELECT * FROM employees WHERE age IN (25, 30, 35);
  ```

- **AND / OR / NOT**：逻辑条件

  ```sql
  SELECT * FROM employees WHERE age > 30 AND salary > 5000;
  ```

------

## 5. 排序与限制

- **ORDER BY**：排序

  ```sql
  SELECT * FROM employees ORDER BY salary DESC;
  ```

- **LIMIT**：限制返回行数

  ```sql
  SELECT * FROM employees LIMIT 5;
  ```

- **OFFSET**：跳过前几行

  ```sql
  SELECT * FROM employees LIMIT 5 OFFSET 10;
  ```

------

## 6. 集合操作

- **UNION**：合并去重

  ```sql
  SELECT name FROM employees WHERE age < 30
  UNION
  SELECT name FROM employees WHERE salary > 7000;
  ```

- **UNION ALL**：合并不去重

  ```sql
  SELECT name FROM employees WHERE age < 30
  UNION ALL
  SELECT name FROM employees WHERE salary > 7000;
  ```

- **INTERSECT**：取交集

  ```sql
  SELECT name FROM employees WHERE age < 30
  INTERSECT
  SELECT name FROM employees WHERE salary > 7000;
  ```

- **EXCEPT / MINUS**：取差集

  ```sql
  SELECT name FROM employees WHERE age < 30
  EXCEPT
  SELECT name FROM employees WHERE salary > 7000;
  ```

------

## 7. 表连接

- **INNER JOIN**：取两表交集部分

  ```sql
  SELECT e.name, d.department_name
  FROM employees e
  INNER JOIN departments d ON e.dept_id = d.id;
  ```

- **LEFT JOIN**：保留左表所有数据

  ```sql
  SELECT e.name, d.department_name
  FROM employees e
  LEFT JOIN departments d ON e.dept_id = d.id;
  ```

- **RIGHT JOIN**：保留右表所有数据

  ```sql
  SELECT e.name, d.department_name
  FROM employees e
  RIGHT JOIN departments d ON e.dept_id = d.id;
  ```

- **FULL JOIN**：并集，左右表都保留

  ```sql
  SELECT e.name, d.department_name
  FROM employees e
  FULL JOIN departments d ON e.dept_id = d.id;
  ```

------

## 8. 索引

- **CREATE INDEX**：创建索引，加快查询

  ```sql
  CREATE INDEX idx_age ON employees(age);
  ```

- **DROP INDEX**：删除索引

  ```sql
  DROP INDEX idx_age;
  ```

- **Unique Index**：唯一索引（不允许重复值）

  ```sql
  CREATE UNIQUE INDEX idx_name ON employees(name);
  ```

------

## 9. 转换函数

- **CAST**：类型转换

  ```sql
  SELECT CAST(salary AS CHAR) FROM employees;
  ```

- **COALESCE**：返回第一个非空值

  ```sql
  SELECT COALESCE(middle_name, 'N/A') FROM employees;
  ```

------

## 10. 字符串函数

- **CONCAT**：拼接字符串

  ```sql
  SELECT CONCAT(name, ' - ', age) FROM employees;
  ```

- **SUBSTRING**：截取子串

  ```sql
  SELECT SUBSTRING(name, 1, 3) FROM employees;
  ```

- **UPPER / LOWER**：大小写转换

  ```sql
  SELECT UPPER(name) FROM employees;
  ```

- **TRIM**：去除空格

  ```sql
  SELECT TRIM('   Tom   ');
  ```

- **REPLACE**：替换字符

  ```sql
  SELECT REPLACE(name, 'a', 'A') FROM employees;
  ```

------

## 11. 空值处理

- **ISNULL / IFNULL / NVL**：替换空值

  ```sql
  SELECT ISNULL(middle_name, 'None') FROM employees;
  ```

------

## 12. 条件函数

- **CASE**：条件判断

  ```sql
  SELECT name,
         CASE WHEN salary > 7000 THEN 'High'
              ELSE 'Normal'
         END AS salary_level
  FROM employees;
  ```

- **IIF**：简写条件

  ```sql
  SELECT IIF(salary > 7000, 'High', 'Normal') FROM employees;
  ```

------

## 13. 日期与时间函数

- **CURRENT_DATE**：当前日期

  ```sql
  SELECT CURRENT_DATE;
  ```

- **NOW / SYSDATE**：当前时间戳

  ```sql
  SELECT NOW();
  ```

- **DATEADD / ADD_MONTHS**：增加时间

  ```sql
  SELECT DATEADD(MONTH, 3, hire_date) FROM employees;
  ```

- **DATEDIFF**：计算日期差

  ```sql
  SELECT DATEDIFF(CURRENT_DATE, hire_date) FROM employees;
  ```

- **EXTRACT**：提取年/月/日

  ```sql
  SELECT EXTRACT(YEAR FROM hire_date) FROM employees;
  ```

------

## 14. 子查询

- **EXISTS**：判断子查询结果是否存在

  ```sql
  SELECT * FROM employees e
  WHERE EXISTS (SELECT 1 FROM departments d WHERE e.dept_id = d.id);
  ```

- **标量子查询**：返回单个值

  ```sql
  SELECT name, (SELECT AVG(salary) FROM employees) AS avg_salary FROM employees;
  ```

------

## 15. 窗口函数

- **ROW_NUMBER**：行号（连续编号）

  ```sql
  SELECT name, ROW_NUMBER() OVER (ORDER BY salary DESC) AS row_num
  FROM employees;
  ```

- **RANK**：排名（跳号）

  ```sql
  SELECT name, RANK() OVER (ORDER BY salary DESC) AS rank_num
  FROM employees;
  ```

- **DENSE_RANK**：排名（不跳号）

  ```sql
  SELECT name, DENSE_RANK() OVER (ORDER BY salary DESC) AS rank_num
  FROM employees;
  ```

- **NTILE**：分桶

  ```sql
  SELECT name, NTILE(4) OVER (ORDER BY salary DESC) AS quartile
  FROM employees;
  ```

------

✅ **总结**：
 这份小抄表涵盖了 **SQL 查询、过滤、聚合、修改、索引、函数、子查询、窗口函数** 等常用操作，每个功能都带有一句中文说明 + 一个最小示例，拿来就能用。
