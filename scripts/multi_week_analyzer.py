#!/usr/bin/env python3
"""
多周趋势分析引擎
支持单文件、多文件列表与通配符输入，输出结构化 JSON 趋势数据包。
"""

import argparse
import glob
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = [
    'week_number',
    'signed_premium_yuan',
    'matured_premium_yuan',
    'reported_claim_payment_yuan',
    'expense_amount_yuan',
    'marginal_contribution_amount_yuan',
    'policy_count',
    'claim_case_count',
]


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


class NumpyEncoder(json.JSONEncoder):
    """处理 numpy 类型的 JSON 编码器"""

    def default(self, obj):
        if isinstance(obj, (np.integer, np.int64)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float64)):
            return float(obj)
        elif isinstance(obj, np.bool_):
            return bool(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


class MultiWeekAnalyzer:
    """多周趋势分析器"""

    def __init__(self, data_sources):
        """
        初始化分析器

        Args:
            data_sources: str or list - CSV 文件路径、通配符或路径/通配符列表
        """
        self.data_sources = data_sources
        self.df_all = None
        self.weeks_available = []
        self.loaded_files = []
        self.validation_errors = []
        self.validation_warnings = []
        self.dimensions = {
            'time': ['week_number', 'snapshot_date'],
            'business': ['business_type_category', 'insurance_type', 'coverage_type'],
            'geography': ['chengdu_branch', 'second_level_organization', 'third_level_organization'],
            'vehicle': ['is_new_energy_vehicle', 'is_transferred_vehicle', 'renewal_status'],
            'risk': ['vehicle_insurance_grade', 'highway_risk_grade'],
            'channel': ['terminal_source'],
        }

    def _resolve_files(self):
        sources = [self.data_sources] if isinstance(self.data_sources, str) else list(self.data_sources)
        resolved = []
        seen = set()

        for src in sources:
            if any(ch in src for ch in ('*', '?', '[')):
                matched = sorted(glob.glob(src))
                if not matched:
                    raise ValueError(f"通配符未匹配到任何文件: {src}")
                candidates = matched
            else:
                candidates = [src]

            for path in candidates:
                norm = os.path.abspath(path)
                if norm not in seen:
                    seen.add(norm)
                    resolved.append(path)

        return resolved

    def load_multi_week_data(self):
        """加载多周数据并执行字段与数值校验。"""
        self.validation_errors = []
        self.validation_warnings = []
        self.loaded_files = []

        files = self._resolve_files()
        dfs = []
        load_failures = []

        for file in files:
            try:
                df = pd.read_csv(file, encoding='utf-8-sig')
                dfs.append(df)
                self.loaded_files.append(file)
                print(f"✓ 加载: {os.path.basename(file)} ({len(df)} 条记录)", file=sys.stderr)
            except Exception as e:
                msg = f"加载失败: {file} - {e}"
                load_failures.append(msg)
                print(f"✗ {msg}", file=sys.stderr)

        if load_failures:
            self.validation_errors.extend(load_failures)
            raise ValueError("; ".join(load_failures))

        if not dfs:
            msg = "没有成功加载任何数据文件"
            self.validation_errors.append(msg)
            raise ValueError(msg)

        self.df_all = pd.concat(dfs, ignore_index=True)

        is_valid, errors, warnings = self.validate_data()
        for w in warnings:
            print(f"! 警告: {w}", file=sys.stderr)
        if not is_valid:
            for err in errors:
                print(f"✗ 数据校验失败: {err}", file=sys.stderr)
            raise ValueError("; ".join(errors))

        self.weeks_available = sorted(int(w) for w in self.df_all['week_number'].unique())

        print(f"✓ 总计加载 {len(self.df_all)} 条记录（{len(self.loaded_files)} 个文件）", file=sys.stderr)
        print(f"✓ 周数范围: 第 {min(self.weeks_available)} - {max(self.weeks_available)} 周", file=sys.stderr)

        return self.df_all

    def validate_data(self):
        """校验必需字段、数值合法性与周数范围。"""
        errors = []
        warnings = []

        if self.df_all is None or len(self.df_all) == 0:
            errors.append("合并后的 CSV 数据为空（0 条记录）")
            self.validation_errors = errors
            self.validation_warnings = warnings
            return False, errors, warnings

        missing_cols = [c for c in REQUIRED_COLUMNS if c not in self.df_all.columns]
        if missing_cols:
            errors.append(f"缺少必需字段: {', '.join(missing_cols)}")

        for col in REQUIRED_COLUMNS:
            if col not in self.df_all.columns:
                continue
            raw = self.df_all[col]
            converted = pd.to_numeric(raw, errors='coerce')
            bad_count = int((raw.notna() & converted.isna()).sum())
            if bad_count > 0:
                errors.append(f"字段 {col} 存在 {bad_count} 条非数值记录")
            elif col == 'week_number':
                invalid_weeks = converted.isna() | (converted < 1) | (converted > 53) | (converted % 1 != 0)
                if invalid_weeks.any():
                    errors.append(f"字段 week_number 存在 {int(invalid_weeks.sum())} 条非法值（应为 1-53 的整数）")
                else:
                    self.df_all[col] = converted.astype(int)
            else:
                self.df_all[col] = converted.fillna(0.0)

        if 'matured_premium_yuan' in self.df_all.columns and (self.df_all['matured_premium_yuan'] == 0).any():
            zero_cnt = int((self.df_all['matured_premium_yuan'] == 0).sum())
            warnings.append(f"存在 {zero_cnt} 条满期保费为 0 的记录，对应分组赔付率已按安全除法处理为 0")

        self.validation_errors = errors
        self.validation_warnings = warnings
        return len(errors) == 0, errors, warnings

    def calculate_weekly_metrics(self):
        """计算每周核心指标"""
        weekly = self.df_all.groupby('week_number').agg({
            'signed_premium_yuan': 'sum',
            'matured_premium_yuan': 'sum',
            'reported_claim_payment_yuan': 'sum',
            'expense_amount_yuan': 'sum',
            'marginal_contribution_amount_yuan': 'sum',
            'policy_count': 'sum',
            'claim_case_count': 'sum',
        }).reset_index().sort_values('week_number')

        weekly['loss_ratio'] = safe_pct_series(
            weekly['reported_claim_payment_yuan'],
            weekly['matured_premium_yuan'],
        )
        weekly['expense_ratio'] = safe_pct_series(
            weekly['expense_amount_yuan'],
            weekly['signed_premium_yuan'],
        )
        weekly['combined_ratio'] = (weekly['loss_ratio'] + weekly['expense_ratio']).round(2)
        weekly['margin_ratio'] = safe_pct_series(
            weekly['marginal_contribution_amount_yuan'],
            weekly['signed_premium_yuan'],
        )
        weekly['claim_frequency'] = safe_pct_series(
            weekly['claim_case_count'],
            weekly['policy_count'],
        )

        for col in [
            'signed_premium_yuan',
            'matured_premium_yuan',
            'reported_claim_payment_yuan',
            'expense_amount_yuan',
            'marginal_contribution_amount_yuan',
        ]:
            weekly[col] = (weekly[col] / 10000).round(2)

        return weekly.to_dict('records')

    def analyze_by_dimension(self, dimension, top_n=10):
        """按指定维度分析"""
        if dimension not in self.df_all.columns:
            return None

        sub = self.df_all[self.df_all[dimension].notna()]
        if len(sub) == 0:
            return []

        grouped = sub.groupby([dimension, 'week_number']).agg({
            'signed_premium_yuan': 'sum',
            'matured_premium_yuan': 'sum',
            'reported_claim_payment_yuan': 'sum',
            'expense_amount_yuan': 'sum',
            'policy_count': 'sum',
        }).reset_index()

        grouped['loss_ratio'] = safe_pct_series(
            grouped['reported_claim_payment_yuan'],
            grouped['matured_premium_yuan'],
        )
        grouped['expense_ratio'] = safe_pct_series(
            grouped['expense_amount_yuan'],
            grouped['signed_premium_yuan'],
        )
        grouped['combined_ratio'] = (grouped['loss_ratio'] + grouped['expense_ratio']).round(2)
        grouped['signed_premium_yuan'] = (grouped['signed_premium_yuan'] / 10000).round(2)

        if top_n:
            top_categories = (
                grouped.groupby(dimension)['signed_premium_yuan']
                .sum()
                .nlargest(top_n)
                .index.tolist()
            )
            grouped = grouped[grouped[dimension].isin(top_categories)]

        return grouped.sort_values(['week_number', dimension]).to_dict('records')

    def analyze_nev_trend(self):
        """新能源车趋势分析"""
        if 'is_new_energy_vehicle' not in self.df_all.columns:
            return None

        df_nev = self.df_all.copy()
        df_nev['_nev_bool'] = normalize_bool_series(df_nev['is_new_energy_vehicle'])
        df_nev = df_nev[df_nev['_nev_bool'].notna()]
        if len(df_nev) == 0:
            return {'traditional': [], 'nev': []}

        nev_weekly = df_nev.groupby(['week_number', '_nev_bool']).agg({
            'signed_premium_yuan': 'sum',
            'matured_premium_yuan': 'sum',
            'reported_claim_payment_yuan': 'sum',
            'expense_amount_yuan': 'sum',
            'policy_count': 'sum',
        }).reset_index().sort_values('week_number')

        nev_weekly['is_new_energy_vehicle'] = nev_weekly['_nev_bool'].astype(bool)
        nev_weekly = nev_weekly.drop(columns=['_nev_bool'])

        nev_weekly['loss_ratio'] = safe_pct_series(
            nev_weekly['reported_claim_payment_yuan'],
            nev_weekly['matured_premium_yuan'],
        )
        nev_weekly['expense_ratio'] = safe_pct_series(
            nev_weekly['expense_amount_yuan'],
            nev_weekly['signed_premium_yuan'],
        )
        nev_weekly['combined_ratio'] = (
            nev_weekly['loss_ratio'] + nev_weekly['expense_ratio']
        ).round(2)
        nev_weekly['signed_premium_yuan'] = (nev_weekly['signed_premium_yuan'] / 10000).round(2)

        return {
            'traditional': nev_weekly[~nev_weekly['is_new_energy_vehicle']].to_dict('records'),
            'nev': nev_weekly[nev_weekly['is_new_energy_vehicle']].to_dict('records'),
        }

    def generate_interactive_data(self):
        """生成完整的结构化趋势数据包"""
        return {
            'metadata': {
                'weeks': self.weeks_available,
                'files_loaded': len(self.loaded_files),
                'total_records': len(self.df_all),
                'dimensions_available': self.dimensions,
                'warnings': list(self.validation_warnings),
                'generated_at': datetime.now().isoformat(),
            },
            'weekly_trend': self.calculate_weekly_metrics(),
            'nev_trend': self.analyze_nev_trend(),
            'dimensions': {
                'branch': self.analyze_by_dimension('third_level_organization', top_n=10),
                'business_type': self.analyze_by_dimension('business_type_category', top_n=8),
                'insurance_type': self.analyze_by_dimension('insurance_type', top_n=None),
                'risk_grade': self.analyze_by_dimension('vehicle_insurance_grade', top_n=None),
            },
        }


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="车险多周趋势汇总工具（支持单文件、多文件与通配符，输出结构化 JSON）。"
    )
    parser.add_argument(
        'inputs',
        nargs='+',
        help='一个或多个 CSV 文件路径或通配符（例如 "data/week_*.csv" 或 data/week_42.csv data/week_43.csv）',
    )
    parser.add_argument('--output', '-o', dest='output_path', help='将 JSON 结果写入指定文件路径')
    parser.add_argument(
        '--validate-only',
        action='store_true',
        help='仅校验多周 CSV 文件字段与数值合法性并输出校验结果 JSON',
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    analyzer = MultiWeekAnalyzer(args.inputs)

    try:
        analyzer.load_multi_week_data()
        ok = True
    except Exception as e:
        ok = False
        if not analyzer.validation_errors:
            analyzer.validation_errors.append(str(e))
            print(f"✗ {e}", file=sys.stderr)

    if args.validate_only:
        payload = {
            'valid': ok,
            'files_loaded': len(analyzer.loaded_files),
            'weeks': analyzer.weeks_available,
            'rows': int(len(analyzer.df_all)) if analyzer.df_all is not None else 0,
            'errors': analyzer.validation_errors,
            'warnings': analyzer.validation_warnings,
        }
        rendered = json.dumps(payload, ensure_ascii=False, indent=2, cls=NumpyEncoder, allow_nan=False)
        if args.output_path:
            out = Path(args.output_path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(rendered + '\n', encoding='utf-8')
            print(f"✓ 校验结果已写入: {out}", file=sys.stderr)
        else:
            print(rendered)
        sys.exit(0 if ok else 1)

    if not ok:
        sys.exit(1)

    data_package = analyzer.generate_interactive_data()
    rendered = json.dumps(data_package, ensure_ascii=False, indent=2, cls=NumpyEncoder, allow_nan=False)

    if args.output_path:
        out = Path(args.output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(rendered + '\n', encoding='utf-8')
        print(f"✓ 多周趋势 JSON 已写入: {out}", file=sys.stderr)
    else:
        print(rendered)


if __name__ == '__main__':
    main()
