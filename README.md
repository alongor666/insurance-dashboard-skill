# 🚗 Insurance Dashboard Skill

> 车险业务分析仪表板 - 为中国车险行业量身定制的数据分析与可视化工具

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](http://makeapullrequest.com)

---

## ✨ 特性

- 📊 **单周静态分析** - CSV 校验与核心指标、维度结构化 JSON 汇总
- 📈 **多周趋势分析** - 多文件/通配符聚合与时间序列 JSON 输出
- 🎨 **主题与可视化素材** - 内置 `assets/themes.json` 配色与图表调色板，便于组装 Chart.js 交互式 HTML 仪表板
- 🔄 **多维度拆解** - 支持新能源车、分支机构、风险分级、险种与业务类型维度
- ✅ **内置数据校验** - 通过 `--validate-only` 检查必需字段、数值与周数范围，出错返回非零退出码

---

## 🚀 快速开始

### 安装

```bash
# 克隆仓库
git clone https://github.com/alongor666/insurance-dashboard-skill.git
cd insurance-dashboard-skill

# 安装依赖
pip install -r requirements.txt
```

### 基础使用

**数据校验（单周/多周）：**
```bash
python3 scripts/generate_dashboard.py --input data/week_46.csv --validate-only
python3 scripts/multi_week_analyzer.py "data/week_*.csv" --validate-only
```

**单周分析（输出结构化 JSON）：**
```bash
python3 scripts/generate_dashboard.py data/week_46.csv
# 或使用命名参数写入文件
python3 scripts/generate_dashboard.py --input data/week_46.csv --mode comprehensive --output summary.json
```

**多周趋势分析（输出结构化 JSON）：**
```bash
python3 scripts/multi_week_analyzer.py "data/week_*.csv" --output trend_data.json
# 也支持直接传入多个文件
python3 scripts/multi_week_analyzer.py data/week_45.csv data/week_46.csv --output trend_data.json
```

### 作为 Agent Skill 使用

本仓库根目录包含标准 `SKILL.md`，可在支持 Agent Skills 的工具中加载使用：

- **口径/字段咨询**：直接基于 `references/metrics-calculation.md` 和 `references/data-schema.md` 回答，不虚构数据。
- **数据分析委托**：提供本地 CSV 路径后，先运行脚本校验并输出实测 JSON，再按需结合 `assets/themes.json` 组装 HTML 仪表板或业务解读。
- **安全边界**：真实保单/理赔 CSV 及含业务明细的输出严禁提交到 Git；任何远端推送或发布均须用户明确授权。

---

## 📊 功能模块

### 1. 核心指标分析

- **综合成本率** - 赔付率 + 费用率
- **边际贡献** - 基于 `marginal_contribution_amount_yuan` 汇总计算边际贡献额及边际贡献率
- **保费规模** - 签单保费、满期保费
- **业务量** - 保单件数、出险件数与出险率

### 2. 专项分析

| 模式 | 说明 | 命令 |
|------|------|------|
| `comprehensive` | 综合业务总览 | `--mode comprehensive` |
| `nev` | 新能源车专项 | `--mode nev` |
| `branch` | 分支机构绩效 | `--mode branch` |
| `risk` | 风险分级分析 | `--mode risk` |

### 3. 多周趋势

- ⏱️ 周度核心指标时间序列 JSON
- 🚗 新能源车 vs 传统车周度对比
- 🏢 分支机构、业务类型、险种、风险等级多周拆解
- 📐 同比/环比与自定义预警可在 JSON 基础上按确认的业务口径扩展计算

---

## 📁 项目结构

```
insurance-dashboard-skill/
├── SKILL.md                    # Agent Skill 指令母本
├── README.md                   # 项目说明
├── requirements.txt            # Python 依赖
├── .gitignore                  # Git 忽略配置（默认忽略 CSV/XLSX/outputs）
│
├── scripts/                    # 数据校验与 JSON 汇总脚本
│   ├── generate_dashboard.py  # 单周校验与汇总
│   └── multi_week_analyzer.py # 多周校验与趋势汇总
│
├── references/                 # 按需参考文档
│   ├── data-schema.md         # 数据字段说明
│   ├── metrics-calculation.md # 指标计算公式
│   ├── quick-start.md         # 快速入门
│   ├── multi-week-guide.md    # 多周分析指南
│   ├── troubleshooting.md     # 故障排除
│   └── github-integration.md  # GitHub 集成参考
│
├── tests/                      # 合成数据单元测试与指令契约校验
│   ├── test_scripts.py        # 脚本功能与回归测试
│   └── test_instruction_contract.py # SKILL.md 与引用完整性校验
│
└── assets/                     # 资源文件
    └── themes.json            # 可视化主题配色配置
```

---

## 💡 使用示例

### 示例 1: 生成单周汇总 JSON

```bash
python3 scripts/generate_dashboard.py \
  --input data/2025保单第46周变动成本明细表.csv \
  --output reports/week_46_summary.json
```

### 示例 2: 新能源车专项分析

```bash
python3 scripts/generate_dashboard.py \
  --input data/week_46.csv \
  --mode nev \
  --output nev_analysis.json
```

### 示例 3: 多周趋势对比

```bash
python3 scripts/multi_week_analyzer.py \
  data/week_{42..46}.csv \
  --output trend_data.json
```

---

## 📈 数据格式要求

CSV 文件必需字段：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `snapshot_date` | date | 快照日期 |
| `week_number` | int | 周数 (1-53) |
| `signed_premium_yuan` | float | 签单保费(元) |
| `matured_premium_yuan` | float | 满期保费(元) |
| `reported_claim_payment_yuan` | float | 已发生赔款(元) |
| `expense_amount_yuan` | float | 费用金额(元) |
| `policy_count` | int | 保单件数 |

详细字段说明见 [data-schema.md](references/data-schema.md)

---

## 🎨 可视化主题

支持 4 种预设主题：

1. **McKinsey** - 专业商务风格
2. **Apple** - 现代简约风格
3. **Financial** - 金融稳健风格
4. **Modern** - 科技渐变风格

自定义主题配置：[assets/themes.json](assets/themes.json)

---

## 🔧 高级功能

### 自动化报告

```bash
# 每周六自动生成报告
0 8 * * 6 python scripts/multi_week_analyzer.py "data/*.csv"
```

### 与 GitHub Actions 集成

参考 [github-integration.md](references/github-integration.md) 设置自动化工作流。

### 输出形态说明

- **JSON** - 脚本直接输出的结构化指标与趋势数据包（`stdout` 或 `--output`）
- **HTML** - 基于脚本输出的 JSON 与 `assets/themes.json` 组装的交互式仪表板
- **PDF / PPTX / XLSX** - 本仓库脚本未内置导出器，如需此类格式需借助外部工具或另行开发

---

## 📖 文档

- [快速入门指南](references/quick-start.md)
- [多周趋势分析完全指南](references/multi-week-guide.md)
- [指标计算公式](references/metrics-calculation.md)
- [故障排除](references/troubleshooting.md)
- [GitHub 集成教程](references/github-integration.md)

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

### 开发流程

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📝 更新日志

### v2.0.0 (2025-11-16)
- ✨ 新增多周趋势分析功能
- 🎨 全新交互式仪表板设计
- 📊 增强数据可视化能力
- 🔧 优化分析脚本性能

### v1.0.0 (2025-11-16)
- 🎉 首次发布
- 📊 单周业务分析
- 🚗 新能源车专项分析
- 🏢 分支机构绩效评估

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 🙏 致谢

- [Chart.js](https://www.chartjs.org/) - 强大的图表库
- [Pandas](https://pandas.pydata.org/) - 数据分析工具
- [Claude AI](https://www.anthropic.com/claude) - AI 辅助开发

---

## 📧 联系方式

- **作者**: Alongor
- **GitHub**: [@alongor666](https://github.com/alongor666)
- **项目主页**: [insurance-dashboard-skill](https://github.com/alongor666/insurance-dashboard-skill)

---

<div align="center">

**⭐ 如果这个项目对你有帮助，请给个 Star！**

Made with ❤️ for the Insurance Industry

</div>
