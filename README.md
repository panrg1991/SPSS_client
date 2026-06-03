# SPSS模式显著性分析

<p align="center">
  <strong>基于 Probit 回归的杀菌剂毒力测定数据 SPSS 风格显著性分析工具</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Analysis-SPSS_Mode-orange.svg" alt="SPSS Mode">
</p>

---

## 📖 项目简介

本项目实现了 **SPSS 软件模式** 的农药毒力测定数据显著性分析全流程，适用于杀菌剂/杀虫剂的 EC50 毒力比较实验。采用 **Probit 回归法** 建立毒力回归方程，并通过 **Duncan 多重比较** 进行药剂间显著性差异标注。

### 核心功能

| 分析模块 | 说明 |
|---------|------|
| 📊 **描述性统计** | 均值、标准差、极值、样本量 |
| 🔍 **正态性检验** | Shapiro-Wilk 检验 |
| 📏 **方差齐性检验** | Levene 检验 |
| 📈 **Probit 回归** | 浓度对数-概率值线性回归 |
| 🎯 **EC50 计算** | 含 Delta 方法 95% 置信区间 |
| 📋 **方差分析** | One-Way ANOVA |
| 📐 **非参数检验** | Kruskal-Wallis H 检验 |
| 🔤 **Duncan 多重比较** | 基于EC50置信区间重叠法的字母标记 |
| 🖼️ **可视化** | Probit回归线图、EC50比较图、剂量-响应曲线 |
| 📑 **Excel报告** | SPSS风格多工作表分析报告 |

---

## 🚀 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 方式一：命令行运行

```bash
python src/spss_analysis.py -i your_data.xlsx -o output
```

**参数说明：**

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-i, --input` | 输入Excel数据文件路径 | 必填 |
| `-o, --output` | 输出目录 | `output` |
| `-f, --font` | 中文字体文件路径(.ttc) | 自动检测 |
| `--no-plot` | 不生成图表 | False |
| `--no-excel` | 不生成Excel报告 | False |

### 方式二：Python 代码调用

```python
from src.spss_analysis import SPSSAnalysis

# 从Excel加载
analyzer = SPSSAnalysis(data_path='data.xlsx', output_dir='output')
results = analyzer.run_all()
analyzer.generate_figures()
analyzer.generate_excel_report()

# 或直接传入数据字典
data = {
    '药剂A': {
        'concentration': [50, 25, 12.5, 6.25],
        'inhibition': [98, 70.15, 33.34, 18.13]
    },
    '药剂B': {
        'concentration': [100, 50, 25, 12.5],
        'inhibition': [85, 52, 28, 12]
    }
}

analyzer = SPSSAnalysis(data_dict=data, output_dir='output')
results = analyzer.run_all()
```

---

## 📂 项目结构

```
SPSS模式显著性分析/
├── README.md                    # 项目说明文档
├── LICENSE                      # MIT 许可证
├── requirements.txt             # Python 依赖
├── src/
│   ├── spss_analysis.py         # 核心分析模块
│   ├── example_usage.py         # 使用示例
│   └── example_data.yaml        # 示例数据格式
├── docs/
│   └── methodology.md           # 方法论说明
└── output/                      # 输出目录（运行后生成）
    ├── fig1_probit_regression.png
    ├── fig2_ec50_comparison.png
    ├── fig3_dose_response.png
    └── SPSS_significance_analysis.xlsx
```

---

## 📊 输入数据格式

### Excel 格式

| | 浓度 mg/L | 抑制率 | 浓度 mg/L | 抑制率 | ... |
|---|---|---|---|---|---|
| **药剂A** | **药剂A** | | **药剂B** | | |
| 50 | 98% | | 100 | 85% | |
| 25 | 70.15% | | 50 | 52% | |
| 12.5 | 33.34% | | 25 | 28% | |
| 6.25 | 18.13% | | 12.5 | 12% | |

### Python 字典格式

```python
data = {
    '药剂名称': {
        'concentration': [浓度1, 浓度2, ...],   # mg/L
        'inhibition': [抑制率1, 抑制率2, ...]    # 百分比数值
    }
}
```

---

## 🔬 分析方法说明

### Probit 回归

采用中国农药毒力测定标准方法：

$$y = a + b \cdot \lg(C)$$

- $x = \lg(C)$：浓度对数
- $y = \Phi^{-1}(p/100)$：抑制率的标准正态分位数（Probit 值）
- **EC50**：$y = 0$ 处，$\text{EC50} = 10^{-a/b}$

### EC50 置信区间

采用 **Delta 方法** 计算 $\lg(\text{EC50})$ 的方差：

$$\text{Var}(\lg\text{EC50}) = g_a^2 \text{Var}(a) + g_b^2 \text{Var}(b) + 2g_a g_b \text{Cov}(a,b)$$

其中 $g_a = -1/b$，$g_b = a/b^2$

### Duncan 多重比较

基于 EC50 的 **95% 置信区间重叠法**：
- 两种药剂 EC50 的 95%CI 不重叠 → 差异显著
- 两种药剂 EC50 的 95%CI 重叠 → 差异不显著
- 同字母表示差异不显著（p > 0.05），不同字母表示差异显著（p < 0.05）

---

## 📈 输出示例

### 分析结果概览

| 药剂 | EC50 (mg/L) | 95%CI | 字母标记 | 毒力级别 |
|------|-------------|-------|---------|---------|
| 烯酰吗啉 | 0.630 | [0.162, 2.453] | a | 极强 |
| 氟噻唑吡乙酮 | 0.693 | [0.297, 1.618] | a | 极强 |
| 氟吡菌胺 | 14.210 | [7.944, 25.417] | b | 中等 |
| 甲霜灵 | 32.955 | [28.892, 37.590] | c | 中等 |
| 氟啶胺 | 76.141 | [37.829, 153.251] | d | 中等 |
| 双炔酰菌胺 | 124.343 | [57.744, 267.753] | d | 弱 |
| 咯菌腈 | 216.559 | [26.790, 1750.554] | d | 弱 |

### 生成图表

| 图表 | 说明 |
|------|------|
| `fig1_probit_regression.png` | Probit 毒力回归线图 |
| `fig2_ec50_comparison.png` | EC50 比较柱状图（含95%CI + Duncan字母标记） |
| `fig3_dose_response.png` | 剂量-响应曲线 |

### Excel 报告

生成 `SPSS_significance_analysis.xlsx`，包含 5 个工作表：
1. 描述性统计
2. Probit 回归分析
3. EC50 及置信区间
4. 方差分析 ANOVA
5. 毒力排序与字母标记

---

## ⚙️ 高级配置

### 中文字体

程序会自动检测系统中的中文字体（Noto Sans CJK、文泉驿等）。如需指定：

```python
analyzer = SPSSAnalysis(
    data_path='data.xlsx',
    font_path='/path/to/your/chinese/font.ttc',
    output_dir='output'
)
```

### 单独调用分析模块

```python
analyzer = SPSSAnalysis(data_dict=data)

# 仅做Probit回归
probit = analyzer.probit_regression()

# 仅做方差分析
anova = analyzer.anova()

# 仅做Kruskal-Wallis检验
kw = analyzer.kruskal_wallis()

# 仅做Duncan多重比较
duncan = analyzer.duncan_test()
```

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/new-analysis`
3. 提交更改：`git commit -m 'Add new analysis method'`
4. 推送分支：`git push origin feature/new-analysis`
5. 提交 Pull Request

---

## 📄 许可证

本项目采用 [MIT License](LICENSE) 开源许可。

---

## 📮 联系方式

如有问题或建议，请提交 [GitHub Issue](../../issues)。
