"""
快速使用示例
============
演示如何使用 spss_analysis 模块进行显著性分析
"""

from spss_analysis import SPSSAnalysis

# ============================================================
# 方式1: 从Excel文件加载数据
# ============================================================
# analyzer = SPSSAnalysis(data_path='data.xlsx', output_dir='output')
# results = analyzer.run_all()
# analyzer.generate_figures()
# analyzer.generate_excel_report()

# ============================================================
# 方式2: 直接传入数据字典
# ============================================================
data = {
    '氟吡菌胺': {
        'concentration': [50, 25, 12.5, 6.25],
        'inhibition': [98, 70.15, 33.34, 18.13]
    },
    '氟啶胺': {
        'concentration': [50, 25, 12.5, 6.25],
        'inhibition': [40.99, 17.08, 9.44, 3.53]
    },
    '烯酰吗啉': {
        'concentration': [1, 0.5, 0.25, 0.125],
        'inhibition': [82.95, 21.41, 10.11, 7.0]
    },
    '甲霜灵': {
        'concentration': [20, 30, 40, 50],
        'inhibition': [20.33, 39.49, 61.56, 79.77]
    },
    '咯菌腈': {
        'concentration': [10, 20, 40, 60],
        'inhibition': [6.49, 7.66, 17.73, 27.83]
    },
    '双炔酰菌胺': {
        'concentration': [800, 400, 200, 100, 50],
        'inhibition': [96.11, 69.7, 52.4, 48.73, 29.45]
    },
    '氟噻唑吡乙酮': {
        'concentration': [4.8, 2.4, 1.2, 0.6, 0.3],
        'inhibition': [96.77, 72.17, 54.55, 43.33, 36.44]
    }
}

# 创建分析器并运行
analyzer = SPSSAnalysis(data_dict=data, output_dir='output')
results = analyzer.run_all()

# 生成图表
analyzer.generate_figures()

# 生成Excel报告
analyzer.generate_excel_report()

# 打印EC50排序
print("\n=== EC50 毒力排序 ===")
for idx, (name, r) in enumerate(analyzer.sorted_ec50):
    letter = analyzer.letter_map.get(idx, '?')
    print(f"  {idx+1}. {name}: EC50 = {r['ec50']:.3f} mg/L (Duncan: {letter})")

# 单独调用各分析模块
print("\n=== 正态性检验 ===")
norm = analyzer.normality_test()
for name, r in norm.items():
    print(f"  {name}: W={r['W']}, p={r['p']}, 正态={'是' if r['normal'] else '否'}")

print("\n=== 方差齐性检验 ===")
levene = analyzer.levene_test()
print(f"  Levene Statistic = {levene['statistic']}, p = {levene['p']}, 方差齐 = {'是' if levene['equal_var'] else '否'}")

print("\n=== ANOVA ===")
anova = analyzer.anova()
print(f"  F = {anova['f']}, p = {anova['p']}, 显著 = {'是' if anova['significant'] else '否'}")

print("\n=== Kruskal-Wallis ===")
kw = analyzer.kruskal_wallis()
print(f"  H = {kw['H']}, p = {kw['p']}, 显著 = {'是' if kw['significant'] else '否'}")
