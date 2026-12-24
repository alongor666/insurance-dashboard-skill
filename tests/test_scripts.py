#!/usr/bin/env python3
"""合成数据单元测试：覆盖 generate_dashboard.py 与 multi_week_analyzer.py 的正反场景。"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
GEN_SCRIPT = str(REPO_ROOT / "scripts" / "generate_dashboard.py")
MULTI_SCRIPT = str(REPO_ROOT / "scripts" / "multi_week_analyzer.py")


SYNTHETIC_WEEK_45 = """snapshot_date,policy_start_year,week_number,business_type_category,customer_category_3,insurance_type,coverage_type,chengdu_branch,second_level_organization,third_level_organization,is_new_energy_vehicle,is_transferred_vehicle,renewal_status,vehicle_insurance_grade,highway_risk_grade,terminal_source,signed_premium_yuan,matured_premium_yuan,premium_plan_yuan,commercial_premium_before_discount_yuan,reported_claim_payment_yuan,expense_amount_yuan,marginal_contribution_amount_yuan,policy_count,claim_case_count
2025-11-09,2025,45,非营业客车,非营业客车,商业保险,主全,成都,二级A,机构甲,False,False,续保,A,A,0106移动展业(App),100000,80000,120000,125000,48000,25000,27000,100,12
2025-11-09,2025,45,营业货车,营业货车,商业保险,主全,成都,二级A,机构乙,True,False,转保,D,C,0201电销,50000,0,60000,60000,10000,15000,25000,40,8
"""

SYNTHETIC_WEEK_46 = """snapshot_date,policy_start_year,week_number,business_type_category,customer_category_3,insurance_type,coverage_type,chengdu_branch,second_level_organization,third_level_organization,is_new_energy_vehicle,is_transferred_vehicle,renewal_status,vehicle_insurance_grade,highway_risk_grade,terminal_source,signed_premium_yuan,matured_premium_yuan,premium_plan_yuan,commercial_premium_before_discount_yuan,reported_claim_payment_yuan,expense_amount_yuan,marginal_contribution_amount_yuan,policy_count,claim_case_count
2025-11-16,2025,46,非营业客车,非营业客车,商业保险,主全,成都,二级A,机构甲,否,False,续保,A,A,0106移动展业(App),120000,100000,120000,150000,62000,28000,30000,110,14
2025-11-16,2025,46,营业货车,营业货车,商业保险,主全,成都,二级A,机构乙,是,False,转保,D,C,0201电销,60000,50000,60000,72000,45000,18000,-3000,50,12
"""


def strict_json_loads(text):
    """严格 RFC 8259 解析：拒绝 NaN / Infinity。"""
    def _reject_constant(val):
        raise ValueError(f"非标准 JSON 常量: {val}")

    return json.loads(text, parse_constant=_reject_constant)


class TestGenerateDashboard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.w45 = os.path.join(self.tmp.name, "week_45.csv")
        with open(self.w45, "w", encoding="utf-8-sig") as f:
            f.write(SYNTHETIC_WEEK_45)

    def tearDown(self):
        self.tmp.cleanup()

    def test_positional_and_named_args_equivalent_and_clean_stdout(self):
        r_pos = subprocess.run(
            [sys.executable, GEN_SCRIPT, self.w45, "nev"],
            capture_output=True,
            text=True,
        )
        r_named = subprocess.run(
            [sys.executable, GEN_SCRIPT, "--input", self.w45, "--mode", "nev"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r_pos.returncode, 0, r_pos.stderr)
        self.assertEqual(r_named.returncode, 0, r_named.stderr)

        d_pos = strict_json_loads(r_pos.stdout)
        d_named = strict_json_loads(r_named.stdout)
        self.assertEqual(d_pos["metrics"], d_named["metrics"])
        self.assertEqual(d_pos["analysis_data"], d_named["analysis_data"])
        self.assertEqual(d_pos["chart_type"], "nev_comparison")

        # 手算复核核心聚合口径（先汇总分子分母，再算比率）
        # total_claim = 58000, total_matured = 80000 -> loss_ratio = 72.5%
        # total_expense = 40000, total_signed = 150000 -> expense_ratio = 26.67%
        self.assertEqual(d_pos["metrics"]["loss_ratio"], 72.5)
        self.assertEqual(d_pos["metrics"]["expense_ratio"], 26.67)
        self.assertEqual(d_pos["metrics"]["combined_ratio"], 99.17)
        self.assertEqual(d_pos["metrics"]["margin_ratio"], 34.67)
        self.assertEqual(d_pos["metrics"]["claim_frequency"], 14.29)
        self.assertEqual(d_pos["metrics"]["total_premium"], 15.0)
        self.assertEqual(d_pos["metrics"]["total_policies"], 140)
        self.assertEqual(d_pos["metrics"]["total_margin"], 5.2)

    def test_branch_mode_zero_denominator_no_infinity_and_output_file(self):
        out_path = os.path.join(self.tmp.name, "nested", "branch.json")
        r = subprocess.run(
            [sys.executable, GEN_SCRIPT, "--input", self.w45, "--mode", "branch", "--output", out_path],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(out_path))
        data = strict_json_loads(Path(out_path).read_text(encoding="utf-8"))
        by_org = {row["third_level_organization"]: row for row in data["analysis_data"]}
        self.assertEqual(by_org["机构甲"]["loss_ratio"], 60.0)
        self.assertEqual(by_org["机构乙"]["loss_ratio"], 0.0)
        self.assertTrue(any("满期保费为 0" in w for w in data["warnings"]))

    def test_risk_mode_and_plain_utf8_without_bom(self):
        plain_csv = os.path.join(self.tmp.name, "plain_utf8.csv")
        with open(plain_csv, "w", encoding="utf-8") as f:
            f.write(SYNTHETIC_WEEK_45)

        r = subprocess.run(
            [sys.executable, GEN_SCRIPT, "--input", plain_csv, "--mode", "risk"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        data = strict_json_loads(r.stdout)
        self.assertIn("A", data["analysis_data"])
        self.assertIn("D", data["analysis_data"])
        self.assertEqual(data["analysis_data"]["D"]["loss_ratio"], 0.0)

    def test_validate_only_success_and_missing_column_failure(self):
        r_ok = subprocess.run(
            [sys.executable, GEN_SCRIPT, "--input", self.w45, "--mode", "comprehensive", "--validate-only"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r_ok.returncode, 0, r_ok.stderr)
        ok_payload = strict_json_loads(r_ok.stdout)
        self.assertTrue(ok_payload["valid"])
        self.assertEqual(ok_payload["rows"], 2)

        bad_csv = os.path.join(self.tmp.name, "bad.csv")
        with open(bad_csv, "w", encoding="utf-8") as f:
            f.write("week_number,signed_premium_yuan\n54,\"1,000\"\n")

        r_bad = subprocess.run(
            [sys.executable, GEN_SCRIPT, "--input", bad_csv, "--mode", "nev", "--validate-only"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(r_bad.returncode, 0)
        bad_payload = strict_json_loads(r_bad.stdout)
        self.assertFalse(bad_payload["valid"])
        joined = " ".join(bad_payload["errors"])
        self.assertIn("缺少必需字段", joined)
        self.assertIn("is_new_energy_vehicle", joined)
        self.assertIn("week_number", joined)

    def test_missing_file_and_invalid_mode_exit_nonzero(self):
        r_missing = subprocess.run(
            [sys.executable, GEN_SCRIPT, os.path.join(self.tmp.name, "does_not_exist.csv")],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(r_missing.returncode, 0)
        self.assertEqual(r_missing.stdout.strip(), "")

        r_mode = subprocess.run(
            [sys.executable, GEN_SCRIPT, "--input", self.w45, "--mode", "unknown"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(r_mode.returncode, 0)


class TestMultiWeekAnalyzer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.w45 = os.path.join(self.tmp.name, "week_45.csv")
        self.w46 = os.path.join(self.tmp.name, "week_46.csv")
        with open(self.w45, "w", encoding="utf-8-sig") as f:
            f.write(SYNTHETIC_WEEK_45)
        with open(self.w46, "w", encoding="utf-8-sig") as f:
            f.write(SYNTHETIC_WEEK_46)

    def tearDown(self):
        self.tmp.cleanup()

    def test_multiple_file_args_loads_all_files_no_silent_drop(self):
        r = subprocess.run(
            [sys.executable, MULTI_SCRIPT, self.w45, self.w46],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        data = strict_json_loads(r.stdout)
        self.assertEqual(data["metadata"]["files_loaded"], 2)
        self.assertEqual(data["metadata"]["weeks"], [45, 46])
        self.assertEqual(data["metadata"]["total_records"], 4)
        # 检查中文布尔表达("是"/"否")在第 46 周也能被正确归类
        nev_weeks = [row["week_number"] for row in data["nev_trend"]["nev"]]
        trad_weeks = [row["week_number"] for row in data["nev_trend"]["traditional"]]
        self.assertEqual(nev_weeks, [45, 46])
        self.assertEqual(trad_weeks, [45, 46])

    def test_glob_pattern_and_output_file(self):
        out_path = os.path.join(self.tmp.name, "trend.json")
        pattern = os.path.join(self.tmp.name, "week_*.csv")
        r = subprocess.run(
            [sys.executable, MULTI_SCRIPT, pattern, "--output", out_path],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        data = strict_json_loads(Path(out_path).read_text(encoding="utf-8"))
        self.assertEqual(data["metadata"]["weeks"], [45, 46])
        self.assertEqual(len(data["weekly_trend"]), 2)

    def test_missing_optional_dimension_degrades_gracefully(self):
        minimal_csv = os.path.join(self.tmp.name, "minimal.csv")
        with open(minimal_csv, "w", encoding="utf-8") as f:
            f.write(
                "week_number,signed_premium_yuan,matured_premium_yuan,"
                "reported_claim_payment_yuan,expense_amount_yuan,"
                "marginal_contribution_amount_yuan,policy_count,claim_case_count\n"
                "45,100000,80000,48000,25000,27000,100,12\n"
            )
        r = subprocess.run(
            [sys.executable, MULTI_SCRIPT, minimal_csv],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        data = strict_json_loads(r.stdout)
        self.assertEqual(len(data["weekly_trend"]), 1)
        self.assertIsNone(data["nev_trend"])
        self.assertIsNone(data["dimensions"]["branch"])

    def test_missing_file_in_multi_arg_fails_instead_of_silent_skip(self):
        missing = os.path.join(self.tmp.name, "missing.csv")
        r = subprocess.run(
            [sys.executable, MULTI_SCRIPT, self.w45, missing],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(r.returncode, 0)

    def test_validate_only_reports_missing_required_columns(self):
        bad_csv = os.path.join(self.tmp.name, "missing_week.csv")
        with open(bad_csv, "w", encoding="utf-8") as f:
            f.write("signed_premium_yuan\n100000\n")
        r = subprocess.run(
            [sys.executable, MULTI_SCRIPT, bad_csv, "--validate-only"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(r.returncode, 0)
        payload = strict_json_loads(r.stdout)
        self.assertFalse(payload["valid"])
        self.assertTrue(any("week_number" in err for err in payload["errors"]))


if __name__ == "__main__":
    unittest.main()
