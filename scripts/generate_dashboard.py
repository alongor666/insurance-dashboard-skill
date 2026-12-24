#!/usr/bin/env python3
"""
车险业务分析数据汇总器
读取车险明细 CSV，执行字段与数值校验，输出结构化 JSON 指标与维度分析结果。
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd


CORE_NUMERIC_COLUMNS = [
    'signed_premium_yuan',
    'matured_premium_yuan',
    'reported_claim_payment_yuan',
    'expense_amount_yuan',
    'marginal_contribution_amount_yuan',
    'policy_count',
    'claim_case_count',
]

MODE_REQUIRED_COLUMNS = {
    'comprehensive': [],
    'nev': ['is_new_energy_vehicle'],
    'branch': ['third_level_organization'],
    'risk': ['vehicle_insurance_grade'],
}

VALID_MODES = tuple(MODE_REQUIRED_COLUMNS.keys())


def safe_pct_scalar(numerator, denominator):
    """安全百分比计算（标量），分母为 0 或缺失时返回 0.0。"""
    if pd.isna(denominator) or denominator == 0 or pd.isna(numerator):
        return 0.0
    value = float(numerator) / float(denominator) * 100.0
    if not np.isfinite(value):
        return 0.0
    return round(value, 2)


def safe_pct_series(numerator, denominator):
    """安全百分比计算（Series），避免除零产生 inf / NaN。"""
    num = pd.to_numeric(numerator, errors='coerce')
    den = pd.to_numeric(denominator, errors='coerce')
    result = pd.Series(0.0, index=num.index, dtype=float)
    valid = den.notna() & (den != 0) & num.notna()
    result.loc[valid] = (num.loc[valid] / den.loc[valid]) * 100.0
    result = result.replace([np.inf, -np.inf], 0.0).fillna(0.0).round(2)
    return result


def normalize_bool_series(series):
    """将常见布尔/字符串表达标准化为布尔值，无法识别的值返回 NaN。"""
    if pd.api.types.is_bool_dtype(series):
        return series
    mapping = {
        'true': True,
        '1': True,
        'yes': True,
        'y': True,
        '是': True,
        'false': False,
        '0': False,
        'no': False,
        'n': False,
        '否': False,
    }
    return series.map(
        lambda v: v
        if isinstance(v, (bool, np.bool_))
        else (mapping.get(str(v).strip().lower(), np.nan) if pd.notna(v) else np.nan)
    )


class InsuranceDashboard:
    """车险业务单周指标汇总器"""

    def __init__(self, data_path, mode='comprehensive'):
        """
        初始化分析器

        Args:
            data_path: CSV 数据文件路径
            mode: 分析模式 (comprehensive/nev/branch/risk)
        """
        if mode not in VALID_MODES:
            raise ValueError(f"不支持的模式: {mode}，可选值: {', '.join(VALID_MODES)}")
        self.data_path = data_path
        self.mode = mode
        self.df = None
        self.metrics = {}
        self.validation_errors = []
        self.validation_warnings = []

    def load_data(self):
        """加载 CSV 数据并执行基础校验。"""
        self.validation_errors = []
        self.validation_warnings = []
        try:
            self.df = pd.read_csv(self.data_path, encoding='utf-8-sig')
            print(f"✓ 成功加载 {len(self.df)} 条记录: {self.data_path}", file=sys.stderr)
        except Exception as e:
            self.validation_errors.append(f"数据加载失败: {e}")
            print(f"✗ 数据加载失败: {e}", file=sys.stderr)
            return False

        is_valid, errors, warnings = self.validate_data()
        for w in warnings:
            print(f"! 警告: {w}", file=sys.stderr)
        if not is_valid:
            for err in errors:
                print(f"✗ 数据校验失败: {err}", file=sys.stderr)
            return False
        return True

    def validate_data(self):
        """校验必需字段、数值合法性与周数范围。"""
        errors = []
        warnings = []

        if self.df is None:
            errors.append("尚未加载数据")
            self.validation_errors = errors
            self.validation_warnings = warnings
            return False, errors, warnings

        if len(self.df) == 0:
            errors.append("CSV 数据为空（0 条记录）")

        required_cols = CORE_NUMERIC_COLUMNS + MODE_REQUIRED_COLUMNS[self.mode]
        missing_cols = [c for c in required_cols if c not in self.df.columns]
        if missing_cols:
            errors.append(f"缺少必需字段: {', '.join(missing_cols)}")

        for col in CORE_NUMERIC_COLUMNS:
            if col not in self.df.columns:
                continue
            raw = self.df[col]
            converted = pd.to_numeric(raw, errors='coerce')
            bad_count = int((raw.notna() & converted.isna()).sum())
            if bad_count > 0:
                errors.append(f"字段 {col} 存在 {bad_count} 条非数值记录（请检查是否包含千分位或非法字符）")
            else:
                self.df[col] = converted.fillna(0.0)

        if 'week_number' in self.df.columns and len(self.df) > 0:
            weeks = pd.to_numeric(self.df['week_number'], errors='coerce')
            invalid_weeks = weeks.isna() | (weeks < 1) | (weeks > 53) | (weeks % 1 != 0)
            if invalid_weeks.any():
                errors.append(f"字段 week_number 存在 {int(invalid_weeks.sum())} 条非法值（应为 1-53 的整数）")

        if 'snapshot_date' in self.df.columns and len(self.df) > 0:
            parsed_dates = pd.to_datetime(self.df['snapshot_date'], format='%Y-%m-%d', errors='coerce')
            invalid_dates = self.df['snapshot_date'].notna() & parsed_dates.isna()
            if invalid_dates.any():
                warnings.append(
                    f"字段 snapshot_date 有 {int(invalid_dates.sum())} 条非 YYYY-MM-DD 格式记录"
                )

        if 'matured_premium_yuan' in self.df.columns and (self.df['matured_premium_yuan'] == 0).any():
            zero_cnt = int((self.df['matured_premium_yuan'] == 0).sum())
            warnings.append(f"存在 {zero_cnt} 条满期保费为 0 的记录，对应分组赔付率已按安全除法处理为 0")

        self.validation_errors = errors
        self.validation_warnings = warnings
        return len(errors) == 0, errors, warnings

    def calculate_metrics(self):
        """计算核心指标（先汇总分子分母，再计算比率）。"""
        total_claim = float(self.df['reported_claim_payment_yuan'].sum())
        total_matured = float(self.df['matured_premium_yuan'].sum())
        loss_ratio = safe_pct_scalar(total_claim, total_matured)

        total_expense = float(self.df['expense_amount_yuan'].sum())
        total_signed = float(self.df['signed_premium_yuan'].sum())
        expense_ratio = safe_pct_scalar(total_expense, total_signed)

        combined_ratio = round(loss_ratio + expense_ratio, 2)

        total_margin = float(self.df['marginal_contribution_amount_yuan'].sum())
        margin_ratio = safe_pct_scalar(total_margin, total_signed)

        total_policies = float(self.df['policy_count'].sum())
        total_claims = float(self.df['claim_case_count'].sum())
        claim_freq = safe_pct_scalar(total_claims, total_policies)

        self.metrics = {
            'loss_ratio': loss_ratio,
            'expense_ratio': expense_ratio,
            'combined_ratio': combined_ratio,
            'margin_ratio': margin_ratio,
            'claim_frequency': claim_freq,
            'total_premium': round(total_signed / 10000, 2),  # 万元
            'total_policies': int(round(total_policies)),
            'total_margin': round(total_margin / 10000, 2),  # 万元
        }

        return self.metrics

    def analyze_by_nev(self):
        """新能源车专项分析"""
        df_nev = self.df.copy()
        df_nev['_nev_bool'] = normalize_bool_series(df_nev['is_new_energy_vehicle'])
        df_nev = df_nev[df_nev['_nev_bool'].notna()]

        nev_data = df_nev.groupby('_nev_bool').agg({
            'signed_premium_yuan': 'sum',
            'matured_premium_yuan': 'sum',
            'reported_claim_payment_yuan': 'sum',
            'expense_amount_yuan': 'sum',
            'marginal_contribution_amount_yuan': 'sum',
            'policy_count': 'sum',
            'claim_case_count': 'sum',
        })

        result = {}
        for is_nev, row in nev_data.iterrows():
            label = "新能源车" if bool(is_nev) else "传统车"
            loss_ratio = safe_pct_scalar(row['reported_claim_payment_yuan'], row['matured_premium_yuan'])
            expense_ratio = safe_pct_scalar(row['expense_amount_yuan'], row['signed_premium_yuan'])

            result[label] = {
                'premium': round(float(row['signed_premium_yuan']) / 10000, 2),
                'policies': int(round(float(row['policy_count']))),
                'loss_ratio': loss_ratio,
                'expense_ratio': expense_ratio,
                'combined_ratio': round(loss_ratio + expense_ratio, 2),
                'margin': round(float(row['marginal_contribution_amount_yuan']) / 10000, 2),
            }

        return result

    def analyze_by_branch(self):
        """分支机构绩效分析（按签单保费取前 10）"""
        branch_data = self.df.groupby('third_level_organization').agg({
            'signed_premium_yuan': 'sum',
            'matured_premium_yuan': 'sum',
            'reported_claim_payment_yuan': 'sum',
            'expense_amount_yuan': 'sum',
            'marginal_contribution_amount_yuan': 'sum',
            'policy_count': 'sum',
        }).reset_index()

        branch_data['loss_ratio'] = safe_pct_series(
            branch_data['reported_claim_payment_yuan'],
            branch_data['matured_premium_yuan'],
        )
        branch_data['expense_ratio'] = safe_pct_series(
            branch_data['expense_amount_yuan'],
            branch_data['signed_premium_yuan'],
        )
        branch_data['combined_ratio'] = (
            branch_data['loss_ratio'] + branch_data['expense_ratio']
        ).round(2)
        branch_data['margin_ratio'] = safe_pct_series(
            branch_data['marginal_contribution_amount_yuan'],
            branch_data['signed_premium_yuan'],
        )

        top_branches = branch_data.nlargest(10, 'signed_premium_yuan')
        return top_branches.to_dict('records')

    def analyze_by_risk(self):
        """风险分级分析（A-E 级）"""
        risk_data = self.df[self.df['vehicle_insurance_grade'].notna()].groupby('vehicle_insurance_grade').agg({
            'signed_premium_yuan': 'sum',
            'matured_premium_yuan': 'sum',
            'reported_claim_payment_yuan': 'sum',
            'policy_count': 'sum',
            'claim_case_count': 'sum',
        })

        result = {}
        for grade in ['A', 'B', 'C', 'D', 'E']:
            if grade in risk_data.index:
                row = risk_data.loc[grade]
                loss_ratio = safe_pct_scalar(row['reported_claim_payment_yuan'], row['matured_premium_yuan'])
                claim_freq = safe_pct_scalar(row['claim_case_count'], row['policy_count'])

                result[grade] = {
                    'premium': round(float(row['signed_premium_yuan']) / 10000, 2),
                    'policies': int(round(float(row['policy_count']))),
                    'loss_ratio': loss_ratio,
                    'claim_frequency': claim_freq,
                }

        return result

    def build_report_data(self):
        """组装结构化指标与维度分析数据包（不直接渲染 HTML）。"""
        if self.mode == 'nev':
            analysis_data = self.analyze_by_nev()
            chart_type = 'nev_comparison'
        elif self.mode == 'branch':
            analysis_data = self.analyze_by_branch()
            chart_type = 'branch_performance'
        elif self.mode == 'risk':
            analysis_data = self.analyze_by_risk()
            chart_type = 'risk_analysis'
        else:
            analysis_data = None
            chart_type = 'comprehensive'

        return {
            'metrics': self.metrics,
            'analysis_data': analysis_data,
            'chart_type': chart_type,
            'warnings': list(self.validation_warnings),
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        }

    def generate_html(self, output_path=None):
        """向后兼容别名：返回结构化分析数据包（本脚本不直接渲染 HTML）。"""
        return self.build_report_data()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="车险单周业务指标汇总工具（输出结构化 JSON，支持数据校验）。"
    )
    parser.add_argument('data_path', nargs='?', help='CSV 数据文件路径（位置参数形式）')
    parser.add_argument(
        'positional_mode',
        nargs='?',
        choices=VALID_MODES,
        help='分析模式（位置参数形式：comprehensive | nev | branch | risk）',
    )
    parser.add_argument('--input', '-i', dest='input_path', help='CSV 数据文件路径（命名参数形式）')
    parser.add_argument(
        '--mode',
        '-m',
        dest='named_mode',
        choices=VALID_MODES,
        help='分析模式（命名参数形式：comprehensive | nev | branch | risk）',
    )
    parser.add_argument('--output', '-o', dest='output_path', help='将 JSON 结果写入指定文件路径')
    parser.add_argument(
        '--validate-only',
        action='store_true',
        help='仅校验数据字段与数值合法性并输出校验结果 JSON',
    )
    args = parser.parse_args(argv)

    data_path = args.input_path or args.data_path
    if not data_path:
        parser.error("必须提供 CSV 数据文件路径（位置参数 <data.csv> 或 --input <data.csv>）")

    if args.input_path and args.data_path:
        parser.error("请勿同时传入位置参数数据路径和 --input")

    if args.named_mode and args.positional_mode and args.named_mode != args.positional_mode:
        parser.error("位置参数 mode 与 --mode 冲突，请只指定一个")

    mode = args.named_mode or args.positional_mode or 'comprehensive'
    return data_path, mode, args.output_path, args.validate_only


def main(argv=None):
    """主函数"""
    data_path, mode, output_path, validate_only = parse_args(argv)
    dashboard = InsuranceDashboard(data_path, mode)
    ok = dashboard.load_data()

    if validate_only:
        payload = {
            'valid': ok,
            'file': str(data_path),
            'mode': mode,
            'rows': int(len(dashboard.df)) if dashboard.df is not None else 0,
            'errors': dashboard.validation_errors,
            'warnings': dashboard.validation_warnings,
        }
        rendered = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
        if output_path:
            out = Path(output_path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(rendered + '\n', encoding='utf-8')
            print(f"✓ 校验结果已写入: {out}", file=sys.stderr)
        else:
            print(rendered)
        sys.exit(0 if ok else 1)

    if not ok:
        sys.exit(1)

    dashboard.calculate_metrics()
    result = dashboard.build_report_data()
    rendered = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)

    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(rendered + '\n', encoding='utf-8')
        print(f"✓ JSON 汇总结果已写入: {out}", file=sys.stderr)
    else:
        print(rendered)


if __name__ == '__main__':
    main()
