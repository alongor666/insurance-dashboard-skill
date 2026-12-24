# 保险业务分析仪表板 - 快速开始

## 📦 安装依赖

```bash
pip install pandas numpy --break-system-packages
```

## 🚀 5分钟快速上手

### 方法 1: 通过 AI Agent 协作使用

在提供本地 CSV 文件路径的前提下，可向支持本 Skill 的 Agent 发起委托，例如：

```
请用 data/week_46.csv 生成综合业务分析汇总，并组装交互式 HTML 仪表板
```

Agent 应按以下可验证顺序执行：
1. 调用 `scripts/generate_dashboard.py --validate-only` 或直接加载校验数据
2. 运行脚本计算核心指标与维度 JSON（纯 JSON 输出至 stdout 或 `--output`）
3. 仅在用户需要 HTML 时，基于实测 JSON 与 `assets/themes.json` 组装仪表板文件
4. 如实报告任何缺失字段、零分母警告或未执行项

---

### 方法 2: 命令行使用

```bash
# 仅校验数据
python3 scripts/generate_dashboard.py --input data.csv --mode comprehensive --validate-only

# 综合分析（位置参数或命名参数均可，输出结构化 JSON）
python3 scripts/generate_dashboard.py data.csv comprehensive
python3 scripts/generate_dashboard.py --input data.csv --mode comprehensive --output summary.json

# 新能源车专项分析
python3 scripts/generate_dashboard.py --input data.csv --mode nev --output nev_summary.json

# 分支机构绩效
python3 scripts/generate_dashboard.py --input data.csv --mode branch --output branch_summary.json

# 风险分级分析
python3 scripts/generate_dashboard.py --input data.csv --mode risk --output risk_summary.json
```

---

## 💡 常用场景

### 场景 1: 每周业务报告

```
请用第46周数据生成业务周报,包括:
1. 核心指标概览
2. 新能源车 vs 传统车对比
3. 分支机构TOP10排名
4. 风险预警提示
```

### 场景 2: 新能源车专项分析

```
分析新能源车业务表现,重点关注:
- 与传统车的成本率差异
- 赔付率高的原因
- 改善建议
```

### 场景 3: 分支机构绩效评估

```
生成分支机构综合评分雷达图,评估维度:
- 保费规模
- 赔付率
- 费用率
- 边际贡献率
- 业务增长率
```

### 场景 4: 风险定价复盘

```
按车险风险等级(A-E)分析定价合理性:
- 各等级的赔付率分布
- 出险频率对比
- 定价优化建议
```

---

## 📊 理解输出结果

### 核心指标字段（脚本 JSON 输出）

- **total_premium**: 签单保费总和（万元）
- **total_policies**: 承保保单总数（件）
- **loss_ratio**: 赔付率 = 已发生赔款 / 满期保费 × 100%
- **expense_ratio**: 费用率 = 费用金额 / 签单保费 × 100%
- **combined_ratio**: 综合成本率 = 赔付率 + 费用率
- **total_margin / margin_ratio**: 基于 `marginal_contribution_amount_yuan` 汇总的边际贡献（万元）及边际贡献率（%）

### 参考健康度区间（非硬编码阈值）

以下区间仅供通用参考，实际业务考核或预警标准以用户约定为准：

| 指标 | 优秀 | 良好 | 合格 | 需改进 |
|------|------|------|------|--------|
| 赔付率 | < 60% | 60-70% | 70-85% | > 85% |
| 费用率 | < 25% | 25-30% | 30-35% | > 35% |
| 综合成本率 | < 95% | 95-100% | 100-105% | > 105% |

---

## 🎨 自定义主题

使用不同的视觉主题:

```
请用 McKinsey 主题生成报告  # 专业商务风格
请用 Apple 主题生成报告     # 现代简约风格
请用金融稳健主题生成报告    # 保守稳重风格
```

---

## 🔄 自动化工作流

### 每周自动生成报告

创建一个自动化脚本 `weekly_report.sh`:

```bash
#!/bin/bash
# 获取最新数据
WEEK=$(date +%V)
DATA_FILE="2025保单第${WEEK}周变动成本明细表.csv"

# 生成结构化 JSON 汇总
python3 scripts/generate_dashboard.py \
    --input "$DATA_FILE" \
    --mode comprehensive \
    --output "outputs/week_${WEEK}_summary.json"

echo "第 ${WEEK} 周 JSON 汇总已生成"
```

---

## 📈 高级分析

### 多周趋势对比

```
对比第42-46周的业务变化趋势,生成折线图显示:
- 保费增长曲线
- 赔付率变化
- 综合成本率走势
```

### 细分维度分析

```
按以下维度交叉分析:
- 业务类型 × 新能源车
- 风险等级 × 续转保
- 分支机构 × 险种类型
```

---

## 🔧 技巧与窍门

### 1. 数据筛选

```
只分析乐山地区的数据
只看商业险的情况
排除10吨以下的业务类型
```

### 2. 对标分析

```
将我们的指标与行业平均水平对比
(需要提供行业基准数据)
```

### 3. 预警设置

```
标记出赔付率 > 85% 的业务组合
高亮综合成本率 > 100% 的分支机构
```

---

## 📥 输出形态说明

- **JSON** - 脚本直接输出的结构化汇总（默认输出至 `stdout`，或通过 `--output` 写文件）
- **HTML** - 需基于脚本生成的 JSON 与 `assets/themes.json` 另行组装交互式页面
- **PDF / PPTX / Excel** - 本仓库脚本未内置对应导出器；如确需导出，须借助外部工具或在确认需求后单独实现

---

## 🎯 最佳实践

1. **每周定期分析** - 建立固定的数据更新和分析节奏
2. **关注异常值** - 重点关注预警标记的业务
3. **趋势而非快照** - 多周数据对比更有洞察价值
4. **深入钻取** - 从宏观到微观,逐层分析问题
5. **数据驱动决策** - 基于分析结果制定业务策略

---

## 📞 需要帮助?

可向 Agent 询问口径或排查问题（纯咨询场景不会擅自执行脚本或修改文件）:
```
这个指标是什么意思?
为什么新能源车赔付率这么高?
如何改善费用率?
给我一些降低综合成本率的建议
```
