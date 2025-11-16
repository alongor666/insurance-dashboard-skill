# 🚗 Insurance Dashboard Skill

> 车险业务分析仪表板 - 为中国车险行业量身定制的数据分析与可视化工具

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](http://makeapullrequest.com)

---

## ✨ 特性

- 📊 **单周静态分析** - 全面的业务指标监控
- 📈 **多周趋势分析** - 时间序列洞察与预测
- 🎨 **交互式可视化** - 基于 Chart.js 的动态仪表板
- 🔄 **多维度联动** - 灵活的数据筛选与钻取
- ⚡ **自动化报告** - 一键生成专业分析报告
- 🎯 **风险预警** - 智能识别异常指标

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

**单周分析：**
```bash
python scripts/generate_dashboard.py data/week_46.csv
```

**多周趋势分析：**
```bash
python scripts/multi_week_analyzer.py "data/week_*.csv"
```

### 与 Claude 配合使用

这是一个 **Claude Skill**，可以直接在 Claude 对话中使用：

```
请用我的保单数据生成业务仪表板
```

Claude 会自动：
1. 读取你的数据
2. 运行分析脚本
3. 生成交互式可视化
4. 提供业务洞察

---

## 📊 功能模块

### 1. 核心指标分析

- **综合成本率** - 赔付率 + 费用率
- **边际贡献** - 保费 - 赔款 - 费用
- **保费规模** - 签单保费、满期保费
- **业务量** - 保单件数、出险频率

### 2. 专项分析

| 模式 | 说明 | 命令 |
|------|------|------|
| `comprehensive` | 综合业务总览 | `--mode comprehensive` |
| `nev` | 新能源车专项 | `--mode nev` |
| `branch` | 分支机构绩效 | `--mode branch` |
| `risk` | 风险分级分析 | `--mode risk` |

### 3. 多周趋势

- ⏱️ 时间序列图表
- 📉 同比/环比分析
- 🎯 趋势预测
- ⚠️ 异常检测

---

## 📁 项目结构

```
insurance-dashboard-skill/
├── SKILL.md                    # Claude Skill 主文档
├── README.md                   # 项目说明
├── requirements.txt            # Python 依赖
├── .gitignore                  # Git 忽略配置
│
├── scripts/                    # 分析脚本
│   ├── generate_dashboard.py  # 单周分析
│   └── multi_week_analyzer.py # 多周趋势
│
├── references/                 # 参考文档
│   ├── data-schema.md         # 数据字段说明
│   ├── metrics-calculation.md # 指标计算公式
│   ├── quick-start.md         # 快速入门
│   ├── multi-week-guide.md    # 多周分析指南
│   ├── troubleshooting.md     # 故障排除
│   └── github-integration.md  # GitHub 集成
│
└── assets/                     # 资源文件
    └── themes.json            # 可视化主题配置
```

---

## 💡 使用示例

### 示例 1: 生成周报

```bash
python scripts/generate_dashboard.py \
  data/2025保单第46周变动成本明细表.csv \
  --output reports/week_46_report.html
```

### 示例 2: 新能源车分析

```bash
python scripts/generate_dashboard.py \
  data/week_46.csv \
  --mode nev \
  --output nev_analysis.html
```

### 示例 3: 多周趋势对比

```bash
python scripts/multi_week_analyzer.py \
  data/week_{42..46}.csv \
  > trend_data.json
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

### 导出格式

- **HTML** - 交互式仪表板（默认）
- **PDF** - 打印和分享
- **PPTX** - 演示文稿
- **JSON** - 数据接口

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
