---
name: insurance-dashboard
description: 车险业务数据分析与仪表板数据生成技能。支持单周与多周 CSV 数据校验、核心指标与多维结构化 JSON 汇总，以及基于实测汇总结果构建交互式 HTML 仪表板与口径解读。适用于车险数据校验、单周/多周业务分析、新能源车对比、分支机构绩效、风险分级分析及指标口径咨询。
---

# 车险业务分析仪表板

## 1. 目标、意图与口径边界

- **区分咨询与执行**：用户仅询问指标定义、字段含义、阈值解释或方案对比时，直接依据本仓文档作答，不虚构数据或执行无关脚本；用户明确委托分析具体数据（包括以问句形式发起的委托）时，基于真实文件校验、计算并交付目标产物。
- **区分已有口径与未决口径**：
  - 核心指标公式以 `references/metrics-calculation.md` 为准，比率聚合必须**先汇总分子与分母，再计算比率**，禁止对行级比率直接取算术平均。
  - 预警阈值、保费计划目标口径、同比/环比基期等业务参数不在脚本中硬编码；`references/metrics-calculation.md` 中的分层区间仅为参考。任务依赖未约定或存在冲突的阈值/口径时，先向用户确认，或在用户允许自行分析时显式标明所采用的参考假设。
- **用户质疑与事实纠错**：当用户质疑某个数字、公式或结论时，先回查原始 CSV、脚本实测输出与 `references/metrics-calculation.md` 核实事实，依据证据修正或坚持判断，不无条件迎合。
- **状态查询与暂停**：暂停后的状态查询仅汇报当前真实进度与已产出结果，不视作继续写入、推送或扩大范围的新授权。

## 2. 实际能力与可执行契约

本仓库的 Python 脚本负责**数据校验与结构化 JSON 汇总**，日志输出至 `stderr`，纯净 JSON 输出至 `stdout`（或 `--output` 指定文件），出错时返回非零退出码：

### 单周分析（`scripts/generate_dashboard.py`）

```bash
# 仅校验必需字段、数值与周数范围
python3 scripts/generate_dashboard.py --input data.csv --mode comprehensive --validate-only

# 位置参数形式（向后兼容）
python3 scripts/generate_dashboard.py data.csv comprehensive

# 命名参数形式（可选模式: comprehensive | nev | branch | risk）
python3 scripts/generate_dashboard.py --input data.csv --mode nev --output summary.json
```

### 多周趋势分析（`scripts/multi_week_analyzer.py`）

```bash
# 通配符模式（用引号防止 shell 过早展开）或直接传入多个文件
python3 scripts/multi_week_analyzer.py "data/week_*.csv" --output trend.json
python3 scripts/multi_week_analyzer.py data/week_45.csv data/week_46.csv --validate-only
```

### 能力边界（脚本 vs Agent 承接）

| 能力 | 实际归属与要求 |
|------|----------------|
| CSV 校验与核心指标/维度 JSON 汇总 | 由上述两个脚本直接执行（支持 UTF-8 及 UTF-8 with BOM，自动以安全除法避免除零产生 `Infinity`/`NaN`） |
| 交互式 HTML 仪表板 | 脚本**不直接渲染 HTML**；需先运行脚本获取经验证的 JSON，再结合 `assets/themes.json`（按需）组装 HTML |
| 同比/环比增长率、计划达成率、自定义预警 | 脚本当前不自动计算；需在确认数据具备对应字段（如去年同期、`premium_plan_yuan`）与业务口径后单独计算 |
| PDF / PPTX / XLSX 导出 | 本仓库脚本**未内置**导出器；用户需要时须如实说明，仅在具备外部工具且符合授权时转换，或交付 HTML/JSON |

## 3. 安全、隐私与验证红线

- **数据隐私与仓库边界**：真实保单/理赔 CSV 与含业务明细的输出文件严禁提交到 Git、上传公开仓库或用 Git LFS 追踪（遵守 `.gitignore` 对 `*.csv`、`*.xlsx`、`outputs/*` 的忽略规则）。
- **外部写入须明确授权**：`git push`、创建 Release、发布 GitHub Pages、配置自动提交工作流、修改本仓以外文件或覆盖既有输出，均须获得用户逐项明确授权，不得假定自动执行。
- **实测与如实报告**：仅依据实际命令结果汇报指标与交付状态；区分“脚本已计算”“HTML 已组装”与“未执行/受阻”。发生文件缺失、字段缺失、零分母告警或校验失败时，保留原始错误并如实报告，禁止静默忽略或编造数据。

## 4. 按需参考入口与缺失降级

按任务需求查阅对应文档，避免在无需细则时全量加载：

| 触发条件 | 参考入口 |
|----------|----------|
| 核对 CSV 字段名、类型、枚举与保费口径区别 | `references/data-schema.md` |
| 核对赔付率/费用率/综合成本率等公式、加权聚合与参考分层区间 | `references/metrics-calculation.md` |
| 快速上手与单周分析场景示例 | `references/quick-start.md` |
| 多周时间序列组织方式与常见分析思路 | `references/multi-week-guide.md` |
| 编码报错、缺失字段、除零或大文件处理排障 | `references/troubleshooting.md` |
| 配色主题与图表调色板 Token | `assets/themes.json` |
| 可选的 Git/GitHub 集成参考（涉及远端写入须单独授权） | `references/github-integration.md` |

### 入口或字段缺失时的处理

1. **参考文档或主题文件缺失**：如实报告缺失路径，通过脚本 `--help` 或源码确认真实接口，或请用户补充业务定义，不凭记忆补造路径或参数。
2. **CSV 缺少核心必需字段或当前模式必需字段**：执行 `--validate-only` 获取完整缺失字段清单，向用户报告缺项与可能的列名映射，停止受影响指标计算，不填补虚假零值。
3. **CSV 缺少非必需维度字段**（如多周分析缺少 `is_new_energy_vehicle` 或单周 `comprehensive` 模式缺少风险等级）：继续计算不受影响的指标，并在交付结果中显式注明跳过的维度。
