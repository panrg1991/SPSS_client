# 方法论说明

## 1. Probit 回归分析

### 1.1 原理

Probit 回归是农药毒力测定的标准分析方法，其核心思想是将抑制率转换为标准正态分布的概率值（Probit值），然后与浓度对数进行线性回归。

**转换公式：**

$$y = \Phi^{-1}\left(\frac{p}{100}\right)$$

其中：
- $p$ 为菌丝生长抑制率（%）
- $\Phi^{-1}$ 为标准正态分布的逆累积分布函数
- $y$ 为 Probit 值

**回归方程：**

$$y = a + b \cdot x$$

其中：
- $x = \lg(C)$，即浓度的常用对数
- $a$ 为截距，$b$ 为斜率

### 1.2 EC50 计算

EC50（半数有效浓度）为抑制率等于 50% 时对应的浓度：

$$\text{EC50} = 10^{-a/b}$$

### 1.3 EC50 的 95% 置信区间

采用 **Delta 方法** 计算 $\lg(\text{EC50})$ 的方差：

$$\text{Var}(\lg\text{EC50}) = g_a^2 \cdot \text{Var}(a) + g_b^2 \cdot \text{Var}(b) + 2 \cdot g_a \cdot g_b \cdot \text{Cov}(a, b)$$

其中偏导数为：
- $g_a = \frac{\partial \lg\text{EC50}}{\partial a} = -\frac{1}{b}$
- $g_b = \frac{\partial \lg\text{EC50}}{\partial b} = \frac{a}{b^2}$

95% 置信区间：

$$\lg\text{EC50} \pm t_{0.025, n-2} \cdot \text{SE}(\lg\text{EC50})$$

$$\text{CI} = \left[10^{\lg\text{EC50} - t \cdot \text{SE}}, \quad 10^{\lg\text{EC50} + t \cdot \text{SE}}\right]$$

---

## 2. 正态性检验

### Shapiro-Wilk 检验

$$H_0: \text{数据来自正态分布}$$
$$H_1: \text{数据不来自正态分布}$$

当 $p > 0.05$ 时，不拒绝 $H_0$，认为数据服从正态分布。

---

## 3. 方差齐性检验

### Levene 检验

$$H_0: \text{各组方差相等}$$
$$H_1: \text{至少有两组方差不等}$$

当 $p > 0.05$ 时，方差齐性假设成立，可使用常规 ANOVA；否则建议使用 Welch ANOVA 或非参数检验。

---

## 4. 单因素方差分析 (One-Way ANOVA)

$$F = \frac{\text{MS}_{\text{Between}}}{\text{MS}_{\text{Within}}}$$

- $\text{MS}_{\text{Between}} = \frac{\text{SS}_{\text{Between}}}{\text{df}_{\text{Between}}}$
- $\text{MS}_{\text{Within}} = \frac{\text{SS}_{\text{Within}}}{\text{df}_{\text{Within}}}$

当 $p < 0.05$ 时，各组间差异显著。

---

## 5. Kruskal-Wallis 非参数检验

当数据不满足正态性或方差齐性时，使用 Kruskal-Wallis 检验替代 ANOVA：

$$H = \frac{12}{N(N+1)} \sum_{i=1}^{k} \frac{R_i^2}{n_i} - 3(N+1)$$

---

## 6. Duncan 多重比较

### 95% 置信区间重叠法

比较两种药剂 EC50 的 95% 置信区间：
- 若 **不重叠** → 差异显著（$p < 0.05$）
- 若 **重叠** → 差异不显著（$p > 0.05$）

### 字母标记规则

- 毒力排序后，从 EC50 最小（毒力最强）开始
- 相邻药剂的 95%CI 重叠 → 分配相同字母
- 相邻药剂的 95%CI 不重叠 → 分配不同字母
- 同字母表示差异不显著，不同字母表示差异显著

---

## 7. 毒力级别划分

| EC50 范围 (mg/L) | 毒力级别 |
|------------------|---------|
| < 1 | 极强 |
| 1 - 10 | 强 |
| 10 - 100 | 中等 |
| > 100 | 弱 |

---

## 参考文献

1. 慕立义. 植物化学保护研究方法[M]. 中国农业出版社, 1994.
2. FAO. Guidelines for Efficacy Evaluation of Plant Protection Products[R]. 2006.
3. Finney D J. Probit Analysis (3rd ed.)[M]. Cambridge University Press, 1971.
4. Robertson J L, Savin N E, Russell R M. Bioassays with Arthropods (2nd ed.)[M]. CRC Press, 2007.
