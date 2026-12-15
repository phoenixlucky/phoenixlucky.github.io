---
title: Python矩阵计算常用操作总结
date: 2025-05-12 10:00:00
author: Ethan Wilkins
categories:
  - 数据分析资料
  - Python基础
tags:
  - NumPy
  - 矩阵计算
  - 数据分析
description: "本笔记总结了使用 NumPy 进行矩阵创建、加减、乘法、求逆、特征值等常见操作的代码与简明说明"
toc: true
---

# Python矩阵计算常用操作总结

## 1. 导入 NumPy 库

```python
import numpy as np
````

📌 NumPy 是 Python 中处理矩阵和数值计算的标准库。必须先导入。

---

## 2. 创建矩阵

```python
A = np.array([[1, 2], [3, 4]])
B = np.array([[5, 6], [7, 8]])
```

📌 用 `np.array` 创建二维数组（即矩阵）。

---

## 3. 矩阵加法与减法

```python
C = A + B
D = A - B
```

📌 对应位置元素相加/相减，两个矩阵必须大小一致。

---

## 4. 矩阵乘法

### 4.1 对应元素相乘

```python
E = A * B
```

📌 逐元素相乘（Hadamard 积）。

### 4.2 标准矩阵乘法

```python
F = A @ B
# 或者：
F = np.dot(A, B)
```

📌 线性代数中的矩阵乘法，要求 A 的列数等于 B 的行数。

---

## 5. 矩阵转置

```python
At = A.T
```

📌 将行列位置互换。

---

## 6. 计算逆矩阵

```python
A_inv = np.linalg.inv(A)
```

📌 如果矩阵可逆（即行列式不为 0），可以用 `inv()` 计算其逆。

---

## 7. 求行列式

```python
det = np.linalg.det(A)
```

📌 行列式为一个标量，反映矩阵的可逆性。为 0 则不可逆。

---

## 8. 特征值与特征向量

```python
eigenvalues, eigenvectors = np.linalg.eig(A)
```

📌 特征值表示变换的伸缩比，特征向量表示方向不变的向量。

---

## 9. 解线性方程组 Ax = b

```python
b = np.array([1, 2])
x = np.linalg.solve(A, b)
```

📌 `solve` 用于求解线性方程组，通常比手动求逆更稳定。

---