"""对基线旧稿的定点内容修订。

生成器仍从基线提交读取旧 12 篇；这些修订在渲染前应用，避免下次重建时丢失。
恢复的 53 篇直接修订 ``recovered_articles.json``，不在此处重复。
"""

from __future__ import annotations

# 2026-12-16：旧稿把首个代码围栏的结束符写成了四个反引号，旧主题因此把后续
# 全文都当成一个 Python 代码块。这里按原稿结构恢复正文，未补写原稿之外的内容。
MATRIX_ARTICLE = "Python矩阵计算常用操作总结"
MATRIX_CLEAN_HTML = r"""
<h2>1. 导入 NumPy 库</h2>
<pre><code class="language-python">import numpy as np</code></pre>
<p>📌 NumPy 是 Python 中处理矩阵和数值计算的标准库。必须先导入。</p>
<hr>
<h2>2. 创建矩阵</h2>
<pre><code class="language-python">A = np.array([[1, 2], [3, 4]])
B = np.array([[5, 6], [7, 8]])</code></pre>
<p>📌 用 <code>np.array</code> 创建二维数组（即矩阵）。</p>
<hr>
<h2>3. 矩阵加法与减法</h2>
<pre><code class="language-python">C = A + B
D = A - B</code></pre>
<p>📌 对应位置元素相加/相减，两个矩阵必须大小一致。</p>
<hr>
<h2>4. 矩阵乘法</h2>
<h3>4.1 对应元素相乘</h3>
<pre><code class="language-python">E = A * B</code></pre>
<p>📌 逐元素相乘（Hadamard 积）。</p>
<h3>4.2 标准矩阵乘法</h3>
<pre><code class="language-python">F = A @ B
# 或者：
F = np.dot(A, B)</code></pre>
<p>📌 线性代数中的矩阵乘法，要求 A 的列数等于 B 的行数。</p>
<hr>
<h2>5. 矩阵转置</h2>
<pre><code class="language-python">At = A.T</code></pre>
<p>📌 将行列位置互换。</p>
<hr>
<h2>6. 计算逆矩阵</h2>
<pre><code class="language-python">A_inv = np.linalg.inv(A)</code></pre>
<p>📌 如果矩阵可逆（即行列式不为 0），可以用 <code>inv()</code> 计算其逆。</p>
<hr>
<h2>7. 求行列式</h2>
<pre><code class="language-python">det = np.linalg.det(A)</code></pre>
<p>📌 行列式为一个标量，反映矩阵的可逆性。为 0 则不可逆。</p>
<hr>
<h2>8. 特征值与特征向量</h2>
<pre><code class="language-python">eigenvalues, eigenvectors = np.linalg.eig(A)</code></pre>
<p>📌 特征值表示变换的伸缩比，特征向量表示方向不变的向量。</p>
<hr>
<h2>9. 解线性方程组 Ax = b</h2>
<pre><code class="language-python">b = np.array([1, 2])
x = np.linalg.solve(A, b)</code></pre>
<p>📌 <code>solve</code> 用于求解线性方程组，通常比手动求逆更稳定。</p>
"""

# 其余只修订可由渲染结果或接口事实直接确认的局部错误，不改写作者观点。
LEGACY_HTML_REPLACEMENTS: dict[str, list[tuple[str, str]]] = {
    "Plotly 和 Dash 函数总结": [
        ("<td><code>bubble</code></td>", "<td><code>scatter</code>（气泡图）</td>"),
    ],
    "入门RAG（检索增强生成）": [
        ("你对哪个部分更感兴趣？", ""),
    ],
}
