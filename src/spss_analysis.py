#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SPSS模式显著性分析 — 杀菌剂毒力测定数据Probit回归分析
========================================================

本模块实现了完整的SPSS风格统计分析流程，包括：
1. 描述性统计
2. Shapiro-Wilk正态性检验
3. Levene方差齐性检验
4. Probit毒力回归分析
5. EC50及95%置信区间计算
6. 单因素方差分析(ANOVA)
7. Kruskal-Wallis非参数检验
8. Duncan多重比较字母标记
9. 可视化图表生成

作者: SPSS Significance Analysis Project
许可证: MIT License
"""

import json
import numpy as np
from scipy import stats
from scipy.optimize import curve_fit
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.font_manager import FontProperties
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
import warnings
import os

warnings.filterwarnings('ignore')


class SPSSAnalysis:
    """SPSS模式显著性分析类"""

    def __init__(self, data_path=None, data_dict=None, font_path=None, output_dir='output'):
        """
        初始化分析器

        Parameters
        ----------
        data_path : str, optional
            Excel数据文件路径
        data_dict : dict, optional
            直接传入数据字典，格式: {药剂名: {'concentration': [...], 'inhibition': [...]}}
        font_path : str, optional
            中文字体文件路径(.ttc/.ttf)
        output_dir : str
            输出目录
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

        # 加载数据
        if data_dict:
            self.data = data_dict
        elif data_path:
            self.data = self._load_data(data_path)
        else:
            raise ValueError("请提供 data_path 或 data_dict")

        # 设置字体
        self.font_path = font_path or self._find_chinese_font()
        self.fp = FontProperties(fname=self.font_path) if self.font_path else None
        self.fp_bold = self._get_bold_font()

        # 分析结果存储
        self.probit_results = {}
        self.sorted_ec50 = []
        self.letter_map = {}

    def _find_chinese_font(self):
        """自动查找系统中可用的中文字体"""
        search_paths = [
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
            '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
        ]
        for path in search_paths:
            if os.path.exists(path):
                return path
        return None

    def _get_bold_font(self):
        """获取粗体字体"""
        bold_paths = [
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
        ]
        if self.font_path:
            base_dir = os.path.dirname(self.font_path)
            base_name = os.path.basename(self.font_path).replace('Regular', 'Bold')
            bold_path = os.path.join(base_dir, base_name)
            if os.path.exists(bold_path):
                return FontProperties(fname=bold_path)
        for path in bold_paths:
            if os.path.exists(path):
                return FontProperties(fname=path)
        return self.fp

    def _load_data(self, data_path):
        """
        从Excel文件加载数据

        Parameters
        ----------
        data_path : str
            Excel文件路径

        Returns
        -------
        dict : {药剂名: {'concentration': [...], 'inhibition': [...]}}
        """
        import pandas as pd
        df = pd.read_excel(data_path, header=None)

        # 解析表头获取药剂名称
        fungicides = []
        for col in range(1, df.shape[1], 2):
            name = df.iloc[0, col]
            if pd.notna(name):
                fungicides.append(str(name))

        data = {}
        for i, name in enumerate(fungicides):
            col_conc = 1 + i * 2
            col_inhib = 2 + i * 2

            concentrations = []
            inhibitions = []
            for row in range(2, df.shape[0]):
                conc = df.iloc[row, col_conc]
                inhib = df.iloc[row, col_inhib]
                if pd.notna(conc) and pd.notna(inhib):
                    # 处理抑制率格式
                    if isinstance(inhib, str):
                        inhib = float(inhib.replace('%', ''))
                    elif isinstance(inhib, (int, float)):
                        inhib = float(inhib) if inhib > 1 else float(inhib) * 100
                    concentrations.append(float(conc))
                    inhibitions.append(float(inhib))

            if concentrations:
                data[name] = {'concentration': concentrations, 'inhibition': inhibitions}

        return data

    def descriptive_statistics(self):
        """计算描述性统计"""
        results = {}
        for name, d in self.data.items():
            inhib = d['inhibition']
            conc = d['concentration']
            results[name] = {
                'n': len(inhib),
                'mean': round(np.mean(inhib), 2),
                'std': round(np.std(inhib, ddof=1), 2) if len(inhib) > 1 else 0,
                'min': round(min(inhib), 2),
                'max': round(max(inhib), 2),
                'conc_range': f"{min(conc)}-{max(conc)}"
            }
        return results

    def normality_test(self):
        """Shapiro-Wilk正态性检验"""
        results = {}
        for name, d in self.data.items():
            inhib = np.array(d['inhibition'])
            if len(inhib) >= 3:
                stat, p = stats.shapiro(inhib)
                results[name] = {
                    'W': round(stat, 4),
                    'df': len(inhib),
                    'p': round(p, 4),
                    'normal': p > 0.05
                }
            else:
                results[name] = {'W': None, 'df': len(inhib), 'p': None, 'normal': None}
        return results

    def levene_test(self):
        """Levene方差齐性检验"""
        groups = [d['inhibition'] for d in self.data.values()]
        stat, p = stats.levene(*groups)
        return {
            'statistic': round(stat, 4),
            'df1': len(groups) - 1,
            'df2': sum(len(g) for g in groups) - len(groups),
            'p': round(p, 4),
            'equal_var': p > 0.05
        }

    def probit_regression(self):
        """Probit毒力回归分析"""
        for name, d in self.data.items():
            conc = np.array(d['concentration'])
            inhib = np.array(d['inhibition'])
            inhib_clipped = np.clip(inhib, 0.1, 99.9)

            log_conc = np.log10(conc)
            probit_inhib = stats.norm.ppf(inhib_clipped / 100.0)

            n = len(log_conc)
            slope, intercept, r_value, p_value, std_err = stats.linregress(log_conc, probit_inhib)
            r_squared = r_value ** 2

            # EC50计算: y=0处, EC50 = 10^(-a/b)
            log_ec50 = -intercept / slope if slope != 0 else np.inf
            ec50 = 10 ** log_ec50

            # Delta方法计算EC50置信区间
            residuals = probit_inhib - (intercept + slope * log_conc)
            mse = np.sum(residuals**2) / (n - 2) if n > 2 else np.sum(residuals**2)
            x_mean = np.mean(log_conc)
            ss_x = np.sum((log_conc - x_mean) ** 2)

            var_a = mse * (1/n + x_mean**2 / ss_x) if ss_x > 0 else 0
            var_b = mse / ss_x if ss_x > 0 else 0
            cov_ab = -mse * x_mean / ss_x if ss_x > 0 else 0

            g_a = -1.0 / slope
            g_b = intercept / slope**2
            var_log_ec50 = g_a**2 * var_a + g_b**2 * var_b + 2 * g_a * g_b * cov_ab
            se_log_ec50 = np.sqrt(max(0, var_log_ec50))

            t_crit = stats.t.ppf(0.975, max(n - 2, 1))
            ec50_lower = 10 ** (log_ec50 - t_crit * se_log_ec50)
            ec50_upper = 10 ** (log_ec50 + t_crit * se_log_ec50)

            # F检验
            f_stat = (r_squared / (1 - r_squared)) * (n - 2) if n > 2 and r_squared < 1 else 0

            self.probit_results[name] = {
                'equation': f'y={intercept:.2f}+{slope:.2f}x',
                'a': round(intercept, 2),
                'b': round(slope, 2),
                'r': round(r_value, 4),
                'r_squared': round(r_squared, 4),
                'f_stat': round(f_stat, 2),
                'p_value': round(p_value, 4),
                'ec50': round(ec50, 3),
                'log_ec50': round(log_ec50, 4),
                'ec50_lower': round(ec50_lower, 3),
                'ec50_upper': round(ec50_upper, 3),
                'se_log_ec50': round(se_log_ec50, 4),
                'n': n,
                'significant': '***' if p_value < 0.001 else ('**' if p_value < 0.01 else ('*' if p_value < 0.05 else 'ns'))
            }

        self.sorted_ec50 = sorted(self.probit_results.items(), key=lambda x: x[1]['ec50'])
        return self.probit_results

    def anova(self):
        """单因素方差分析"""
        groups = [d['inhibition'] for d in self.data.values()]
        all_data = [val for g in groups for val in g]

        f_stat, p_anova = stats.f_oneway(*groups)
        grand_mean = np.mean(all_data)

        ss_between = sum(len(g) * (np.mean(g) - grand_mean)**2 for g in groups)
        ss_within = sum(sum((x - np.mean(g))**2 for x in g) for g in groups)
        ss_total = ss_between + ss_within
        df_between = len(groups) - 1
        df_within = sum(len(g) for g in groups) - len(groups)
        ms_between = ss_between / df_between
        ms_within = ss_within / df_within

        return {
            'f': round(f_stat, 4),
            'p': round(p_anova, 6),
            'ss_between': round(ss_between, 4),
            'ss_within': round(ss_within, 4),
            'ss_total': round(ss_total, 4),
            'df_between': df_between,
            'df_within': df_within,
            'ms_between': round(ms_between, 4),
            'ms_within': round(ms_within, 4),
            'significant': p_anova < 0.05
        }

    def kruskal_wallis(self):
        """Kruskal-Wallis非参数检验"""
        groups = [d['inhibition'] for d in self.data.values()]
        h_stat, p = stats.kruskal(*groups)
        return {
            'H': round(h_stat, 4),
            'df': len(groups) - 1,
            'p': round(p, 6),
            'significant': p < 0.05
        }

    def duncan_test(self):
        """Duncan多重比较字母标记（基于EC50的95%CI重叠法）"""
        if not self.sorted_ec50:
            self.probit_regression()

        duncan_groups = []
        current_group = [0]

        for i in range(1, len(self.sorted_ec50)):
            r_i = self.sorted_ec50[i][1]
            all_overlap = True
            for j in current_group:
                r_j = self.sorted_ec50[j][1]
                overlap = not (np.log10(r_i['ec50_lower']) > np.log10(r_j['ec50_upper']) or
                               np.log10(r_j['ec50_lower']) > np.log10(r_i['ec50_upper']))
                if not overlap:
                    all_overlap = False
                    break
            if all_overlap:
                current_group.append(i)
            else:
                duncan_groups.append(current_group)
                current_group = [i]
        duncan_groups.append(current_group)

        self.letter_map = {}
        for gid, group in enumerate(duncan_groups):
            letter = chr(97 + gid)
            for idx in group:
                self.letter_map[idx] = letter

        return self.letter_map

    def ec50_pairwise_comparison(self):
        """EC50两两显著性比较（95%CI不重叠法）"""
        if not self.probit_results:
            self.probit_regression()

        fung_names = list(self.data.keys())
        n = len(fung_names)
        results = []

        for i in range(n):
            for j in range(i + 1, n):
                r_a = self.probit_results[fung_names[i]]
                r_b = self.probit_results[fung_names[j]]
                overlap = not (np.log10(r_a['ec50_upper']) < np.log10(r_b['ec50_lower']) or
                               np.log10(r_b['ec50_upper']) < np.log10(r_a['ec50_lower']))
                results.append({
                    'agent_a': fung_names[i],
                    'agent_b': fung_names[j],
                    'ec50_a': r_a['ec50'],
                    'ec50_b': r_b['ec50'],
                    'significant': not overlap
                })
        return results

    def run_all(self):
        """运行全部分析"""
        print("=" * 80)
        print("  SPSS模式 — 显著性分析")
        print("=" * 80)

        desc = self.descriptive_statistics()
        norm = self.normality_test()
        levene = self.levene_test()
        probit = self.probit_regression()
        anova_result = self.anova()
        kw_result = self.kruskal_wallis()
        duncan = self.duncan_test()

        results = {
            'descriptive': desc,
            'normality': norm,
            'levene': levene,
            'probit': probit,
            'anova': anova_result,
            'kruskal_wallis': kw_result,
            'sorted_ec50': [(name, r['ec50'], r['ec50_lower'], r['ec50_upper'])
                           for name, r in self.sorted_ec50],
            'duncan_letters': {self.sorted_ec50[idx][0]: letter
                              for idx, letter in self.letter_map.items()}
        }

        return results

    def generate_figures(self):
        """生成可视化图表"""
        if not self.probit_results:
            self.probit_regression()
        if not self.letter_map:
            self.duncan_test()

        fp = self.fp
        fp_bold = self.fp_bold

        colors = ['#e74c3c', '#3498db', '#2ecc71', '#f39c12', '#9b59b6', '#1abc9c', '#e67e22']

        # ===== 图1: Probit回归线 =====
        fig1, ax1 = plt.subplots(figsize=(12, 8))
        for i, (name, r) in enumerate(self.sorted_ec50):
            d = self.data[name]
            conc = np.array(d['concentration'])
            inhib = np.array(d['inhibition'])
            inhib_clipped = np.clip(inhib, 0.1, 99.9)
            log_conc = np.log10(conc)
            probit_inhib = stats.norm.ppf(inhib_clipped / 100.0)

            ax1.scatter(log_conc, probit_inhib, color=colors[i % len(colors)], s=100, zorder=5,
                        edgecolors='white', linewidths=1.5, marker='o')
            x_range = np.linspace(log_conc.min() - 0.3, log_conc.max() + 0.3, 100)
            y_pred = r['a'] + r['b'] * x_range
            label = f'{name} (EC50={r["ec50"]:.2f} mg/L)'
            ax1.plot(x_range, y_pred, color=colors[i % len(colors)], linewidth=2.5, alpha=0.85,
                     label=label)

        ax1.axhline(y=0, color='gray', linestyle='--', alpha=0.5, linewidth=1)
        ax1.set_xlabel('lg(Concentration / mg/L)', fontproperties=fp, fontsize=14)
        ax1.set_ylabel('Probit Value', fontproperties=fp, fontsize=14)
        ax1.set_title('Probit Regression Lines - Toxicity Analysis', fontproperties=fp_bold, fontsize=17, pad=15)
        ax1.legend(prop=fp, fontsize=11, loc='upper left', framealpha=0.92)
        ax1.grid(True, alpha=0.3)
        plt.tight_layout()
        fig1.savefig(os.path.join(self.output_dir, 'fig1_probit_regression.png'), dpi=200, bbox_inches='tight')
        plt.close()

        # ===== 图2: EC50比较柱状图 =====
        fig2, ax2 = plt.subplots(figsize=(12, 7))
        names_sorted = [name for name, r in self.sorted_ec50]
        ec50_vals = [r['ec50'] for name, r in self.sorted_ec50]
        ec50_lowers = [r['ec50_lower'] for name, r in self.sorted_ec50]
        ec50_uppers = [r['ec50_upper'] for name, r in self.sorted_ec50]
        errors_low = [e - l for e, l in zip(ec50_vals, ec50_lowers)]
        errors_high = [u - e for e, u in zip(ec50_vals, ec50_uppers)]

        x_pos = np.arange(len(names_sorted))
        bars = ax2.bar(x_pos, ec50_vals, color=colors[:len(names_sorted)], width=0.6, edgecolor='white', linewidth=1.5)
        ax2.errorbar(x_pos, ec50_vals, yerr=[errors_low, errors_high], fmt='none',
                     ecolor='black', capsize=6, capthick=2, linewidth=2)

        for i, (bar, val) in enumerate(zip(bars, ec50_vals)):
            fmt = f'{val:.3f}' if val < 1 else f'{val:.1f}'
            ax2.text(bar.get_x() + bar.get_width()/2, val + errors_high[i] + 5,
                     fmt, ha='center', va='bottom', fontsize=10, fontweight='bold', fontproperties=fp)

        ax2.set_xticks(x_pos)
        ax2.set_xticklabels(names_sorted, fontproperties=fp, fontsize=12, rotation=15, ha='right')
        ax2.set_ylabel('EC50 (mg/L)', fontproperties=fp, fontsize=14)
        ax2.set_title('EC50 Comparison with 95% CI', fontproperties=fp_bold, fontsize=17, pad=15)
        ax2.set_yscale('log')
        ax2.grid(True, alpha=0.3, axis='y')

        # Duncan字母标记
        for i, val in enumerate(ec50_vals):
            letter = self.letter_map.get(i, '?')
            y_pos = val + errors_high[i] + 30
            ax2.text(x_pos[i], y_pos, letter, ha='center', va='bottom', fontsize=13,
                     fontweight='bold', color=colors[i % len(colors)], fontproperties=fp,
                     bbox=dict(boxstyle='round,pad=0.2', facecolor='white', edgecolor=colors[i % len(colors)], alpha=0.8))

        plt.tight_layout()
        fig2.savefig(os.path.join(self.output_dir, 'fig2_ec50_comparison.png'), dpi=200, bbox_inches='tight')
        plt.close()

        # ===== 图3: 剂量-响应曲线 =====
        fig3, ax3 = plt.subplots(figsize=(12, 8))
        for i, (name, r) in enumerate(self.sorted_ec50):
            d = self.data[name]
            conc = np.array(d['concentration'])
            inhib = np.array(d['inhibition'])

            ax3.scatter(conc, inhib, color=colors[i % len(colors)], s=100, zorder=5,
                        edgecolors='white', linewidths=1.5, marker='o')

            x_range = np.logspace(np.log10(conc.min()) - 0.5, np.log10(conc.max()) + 0.5, 200)
            log_x = np.log10(x_range)
            probit_pred = r['a'] + r['b'] * log_x
            inhib_pred = stats.norm.cdf(probit_pred) * 100
            inhib_pred = np.clip(inhib_pred, 0, 100)

            ax3.plot(x_range, inhib_pred, color=colors[i % len(colors)], linewidth=2.5, alpha=0.85, label=name)

        ax3.set_xscale('log')
        ax3.set_xlabel('Concentration (mg/L)', fontproperties=fp, fontsize=14)
        ax3.set_ylabel('Mycelial Growth Inhibition Rate (%)', fontproperties=fp, fontsize=14)
        ax3.set_title('Dose-Response Curves', fontproperties=fp_bold, fontsize=17, pad=15)
        ax3.legend(prop=fp, fontsize=11, loc='lower right', framealpha=0.92)
        ax3.grid(True, alpha=0.3)
        ax3.set_ylim(-5, 105)
        ax3.axhline(y=50, color='gray', linestyle='--', alpha=0.5)
        plt.tight_layout()
        fig3.savefig(os.path.join(self.output_dir, 'fig3_dose_response.png'), dpi=200, bbox_inches='tight')
        plt.close()

        print(f"图表已保存到 {self.output_dir}/")

    def generate_excel_report(self, filename='SPSS_significance_analysis.xlsx'):
        """生成SPSS风格的Excel分析报告"""
        if not self.probit_results:
            self.probit_regression()
        if not self.letter_map:
            self.duncan_test()

        wb = openpyxl.Workbook()

        # 样式
        header_font = Font(name='微软雅黑', bold=True, size=11, color='FFFFFF')
        header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        title_font = Font(name='微软雅黑', bold=True, size=14, color='1F4E79')
        data_font = Font(name='微软雅黑', size=10)
        center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'),
                             top=Side(style='thin'), bottom=Side(style='thin'))

        def style_header(ws, row, max_col):
            for col in range(1, max_col + 1):
                cell = ws.cell(row=row, column=col)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = center_align
                cell.border = thin_border

        def style_data(ws, row, col, value):
            cell = ws.cell(row=row, column=col, value=value)
            cell.font = data_font
            cell.alignment = center_align
            cell.border = thin_border

        # Sheet 1: 描述性统计
        ws1 = wb.active
        ws1.title = '描述性统计'
        ws1.merge_cells('A1:G1')
        ws1.cell(row=1, column=1, value='描述性统计 (Descriptive Statistics)').font = title_font

        desc = self.descriptive_statistics()
        headers = ['药剂名称', 'N', '抑制率均值(%)', '标准差(%)', '最小值(%)', '最大值(%)', '浓度范围(mg/L)']
        for col, h in enumerate(headers, 1):
            ws1.cell(row=3, column=col, value=h)
        style_header(ws1, 3, len(headers))

        row = 4
        for name, d in desc.items():
            vals = [name, d['n'], d['mean'], d['std'], d['min'], d['max'], d['conc_range']]
            for col, v in enumerate(vals, 1):
                style_data(ws1, row, col, v)
            row += 1

        # Sheet 2: Probit回归
        ws2 = wb.create_sheet('Probit回归分析')
        ws2.merge_cells('A1:I1')
        ws2.cell(row=1, column=1, value='Probit 回归分析 — 毒力回归方程').font = title_font

        headers2 = ['药剂名称', '毒力回归方程', '截距a', '斜率b', 'R', 'R2', 'F值', 'p值', '显著性']
        for col, h in enumerate(headers2, 1):
            ws2.cell(row=3, column=col, value=h)
        style_header(ws2, 3, len(headers2))

        row = 4
        for name, r in self.probit_results.items():
            vals = [name, r['equation'], r['a'], r['b'], r['r'], r['r_squared'],
                    r['f_stat'], r['p_value'], r['significant']]
            for col, v in enumerate(vals, 1):
                style_data(ws2, row, col, v)
            row += 1

        # Sheet 3: EC50及置信区间
        ws3 = wb.create_sheet('EC50及置信区间')
        ws3.merge_cells('A1:F1')
        ws3.cell(row=1, column=1, value='EC50 及 95% 置信区间').font = title_font

        headers3 = ['药剂名称', 'EC50(mg/L)', 'lgEC50', 'SE(lgEC50)', '95%CI下限', '95%CI上限']
        for col, h in enumerate(headers3, 1):
            ws3.cell(row=3, column=col, value=h)
        style_header(ws3, 3, len(headers3))

        row = 4
        for name, r in self.probit_results.items():
            vals = [name, r['ec50'], r['log_ec50'], r['se_log_ec50'],
                    r['ec50_lower'], r['ec50_upper']]
            for col, v in enumerate(vals, 1):
                style_data(ws3, row, col, v)
            row += 1

        # Sheet 4: ANOVA
        ws4 = wb.create_sheet('方差分析ANOVA')
        ws4.merge_cells('A1:F1')
        ws4.cell(row=1, column=1, value='单因素方差分析 (One-Way ANOVA)').font = title_font

        anova_result = self.anova()
        headers4 = ['变异来源', 'SS', 'df', 'MS', 'F', 'Sig.']
        for col, h in enumerate(headers4, 1):
            ws4.cell(row=3, column=col, value=h)
        style_header(ws4, 3, len(headers4))

        anova_data = [
            ['组间(Between)', anova_result['ss_between'], anova_result['df_between'],
             anova_result['ms_between'], anova_result['f'], anova_result['p']],
            ['组内(Within)', anova_result['ss_within'], anova_result['df_within'],
             anova_result['ms_within'], '', ''],
            ['总计(Total)', anova_result['ss_total'],
             anova_result['df_between'] + anova_result['df_within'], '', '', '']
        ]
        for r_idx, vals in enumerate(anova_data):
            for col, v in enumerate(vals, 1):
                style_data(ws4, 4 + r_idx, col, v)

        # Sheet 5: 毒力排序与字母标记
        ws5 = wb.create_sheet('毒力排序与字母标记')
        ws5.merge_cells('A1:F1')
        ws5.cell(row=1, column=1, value='毒力排序与 Duncan 多重比较字母标记').font = title_font

        headers5 = ['排序', '药剂名称', 'EC50(mg/L)', '95%CI下限', '95%CI上限', '字母标记']
        for col, h in enumerate(headers5, 1):
            ws5.cell(row=3, column=col, value=h)
        style_header(ws5, 3, len(headers5))

        row = 4
        for idx, (name, r) in enumerate(self.sorted_ec50):
            letter = self.letter_map.get(idx, '?')
            vals = [idx + 1, name, r['ec50'], r['ec50_lower'], r['ec50_upper'], letter]
            for col, v in enumerate(vals, 1):
                style_data(ws5, row, col, v)
            row += 1

        filepath = os.path.join(self.output_dir, filename)
        wb.save(filepath)
        print(f"Excel报告已保存: {filepath}")
        return filepath


def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description='SPSS模式显著性分析')
    parser.add_argument('-i', '--input', help='输入Excel数据文件路径', required=True)
    parser.add_argument('-o', '--output', default='output', help='输出目录 (默认: output)')
    parser.add_argument('-f', '--font', default=None, help='中文字体文件路径')
    parser.add_argument('--no-plot', action='store_true', help='不生成图表')
    parser.add_argument('--no-excel', action='store_true', help='不生成Excel报告')

    args = parser.parse_args()

    analyzer = SPSSAnalysis(data_path=args.input, font_path=args.font, output_dir=args.output)
    results = analyzer.run_all()

    # 打印结果摘要
    print("\n--- EC50排序 ---")
    for idx, (name, r) in enumerate(analyzer.sorted_ec50):
        letter = analyzer.letter_map.get(idx, '?')
        print(f"  {idx+1}. {name}: EC50 = {r['ec50']:.3f} mg/L ({letter})")

    if not args.no_plot:
        analyzer.generate_figures()

    if not args.no_excel:
        analyzer.generate_excel_report()


if __name__ == '__main__':
    main()
