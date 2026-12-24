# GitHub 集成参考

> 安全与授权提示：
> 1. **禁止提交真实业务数据**：严禁将真实保单/理赔 CSV、Excel 或含敏感业务明细的输出文件提交到 Git、公开仓库或 Git LFS（保持 `.gitignore` 对 `*.csv`、`*.xlsx`、`outputs/*` 的忽略规则）。
> 2. **远端写入须显式授权**：`git push`、创建 Tag/Release、启用 GitHub Pages 或配置自动提交工作流，均须用户逐项确认授权，不可默认自动执行。

## 🔗 将 Skill 集成到 Git 项目

```bash
# 1. 克隆你的项目仓库
git clone https://github.com/<your-username>/<your-repo>.git

# 2. 将本仓库中的 SKILL.md、scripts/、references/、assets/ 复制到项目技能目录
cp -r SKILL.md scripts references assets <your-repo>/skills/insurance-dashboard/

# 3. 检查 git status，确认不包含任何真实 CSV/敏感输出后再提交
cd <your-repo>
git status
git add skills/insurance-dashboard
git commit -m "Add insurance-dashboard skill"
```

如需推送到远端分支，请在用户明确授权后执行 `git push`。

---

## 📁 推荐的项目结构

```
insurance-analytics/
├── README.md                    # 项目说明
├── requirements.txt             # Python 依赖
├── .gitignore                   # 忽略真实数据与敏感输出
│
├── skills/                      # Skills 目录
│   └── insurance-dashboard/
│       ├── SKILL.md
│       ├── scripts/
│       ├── references/
│       └── assets/
│
├── data/                        # 本地数据目录（须在 .gitignore 中排除真实业务文件）
│   └── raw/
│
├── outputs/                     # 本地输出目录（须在 .gitignore 中排除真实业务报告）
│   ├── json/                    # 脚本输出的汇总 JSON
│   └── dashboards/              # 组装后的 HTML 仪表板
│
└── tests/                       # 仅使用脱敏/合成数据的自动化测试
```

---

## ⚙️ 持续集成与本地校验示例

### 1. 使用合成数据的单元测试

创建 `tests/test_dashboard.py`（仅使用合成数据，不依赖真实业务文件）：

```python
from scripts.generate_dashboard import InsuranceDashboard


def test_metrics_calculation(synthetic_csv_path):
    dashboard = InsuranceDashboard(synthetic_csv_path)
    assert dashboard.load_data() is True
    metrics = dashboard.calculate_metrics()

    assert metrics['loss_ratio'] >= 0
    assert metrics['combined_ratio'] >= 0
    assert metrics['total_premium'] >= 0
```

### 2. 本地校验命令（不提交真实 CSV）

如需在本地处理 CSV 前校验表头与数值格式，使用脚本内置的 `--validate-only` 参数：

```bash
python3 scripts/generate_dashboard.py --input data/raw/week_46.csv --validate-only
python3 scripts/multi_week_analyzer.py "data/raw/week_*.csv" --validate-only
```

### 3. GitHub Actions 测试工作流（仅跑代码与合成测试）

```yaml
name: Tests

on:
  pull_request:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: python3 -m unittest discover -s tests -v
```

---

## 🔐 敏感信息与发布注意事项

- 凭据、API Token、数据库连接串仅通过环境变量或 GitHub Secrets 注入，禁止写入代码或文档。
- 如需部署静态页面（如 GitHub Pages）或发布 Release，必须先确认产出内容已完全脱敏且获得明确发布授权。
- 避免将自动化任务直接配置为向 `main` 分支无审核推送；建议通过独立分支与 Pull Request 评审后合并。
