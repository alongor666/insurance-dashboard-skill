# 关键指标计算公式

> 说明：本文档中的计算公式与聚合规则为标准业务口径；各指标下方的“解读”区间仅为通用参考，实际预警或考核阈值以用户及业务约定为准。

## 核心比率指标

### 1. 赔付率 (Loss Ratio)

```
赔付率 = 已发生赔款 / 满期保费 × 100%

Loss Ratio = reported_claim_payment_yuan / matured_premium_yuan × 100%
```

**解读**:
- < 60%: 优秀
- 60-70%: 良好
- 70-85%: 合格
- > 85%: 需关注

### 2. 费用率 (Expense Ratio)

```
费用率 = 费用金额 / 签单保费 × 100%

Expense Ratio = expense_amount_yuan / signed_premium_yuan × 100%
```

**解读**:
- < 25%: 优秀
- 25-30%: 良好
- 30-35%: 合格
- > 35%: 需优化

### 3. 综合成本率 (Combined Ratio)

```
综合成本率 = 赔付率 + 费用率

Combined Ratio = Loss Ratio + Expense Ratio
```

**解读**:
- < 95%: 盈利良好
- 95-100%: 盈亏平衡
- > 100%: 承保亏损

### 4. 边际贡献率 (Marginal Contribution Ratio)

```
边际贡献率 = 边际贡献金额 / 签单保费 × 100%

MCR = marginal_contribution_amount_yuan / signed_premium_yuan × 100%
```

## 业务量指标

### 5. 出险率 (Claim Frequency)

```
出险率 = 出险件数 / 保单件数 × 100%

Claim Frequency = claim_case_count / policy_count × 100%
```

### 6. 件均保费 (Average Premium per Policy)

```
件均保费 = 签单保费 / 保单件数

Avg Premium = signed_premium_yuan / policy_count
```

### 7. 件均赔款 (Average Claim per Incident)

```
件均赔款 = 已发生赔款 / 出险件数

Avg Claim = reported_claim_payment_yuan / claim_case_count
```

## 计划达成指标

### 8. 保费计划达成率 (Premium Plan Achievement)

```
达成率 = 签单保费 / 保费计划 × 100%

Achievement = signed_premium_yuan / premium_plan_yuan × 100%
```

### 9. 折扣系数 (Discount Factor)

仅适用于商业险：

```
折扣系数 = 签单保费 / 折前保费

Discount = signed_premium_yuan / commercial_premium_before_discount_yuan
```

## 同比环比指标

### 10. 同比增长率 (Year-over-Year Growth)

```
同比增长率 = (本期值 - 去年同期值) / 去年同期值 × 100%

YoY Growth = (current_value - last_year_value) / last_year_value × 100%
```

### 11. 环比增长率 (Period-over-Period Growth)

```
环比增长率 = (本期值 - 上期值) / 上期值 × 100%

PoP Growth = (current_value - previous_value) / previous_value × 100%
```

## 聚合计算注意事项

### 比率指标聚合

**错误做法**:
```python
# ❌ 不要直接平均赔付率
avg_loss_ratio = df['loss_ratio'].mean()
```

**正确做法**:
```python
# ✓ 先汇总分子分母，再计算比率
total_claim = df['reported_claim_payment_yuan'].sum()
total_premium = df['matured_premium_yuan'].sum()
loss_ratio = total_claim / total_premium
```

### 加权平均

当需要计算平均值时，应使用加权平均：

```python
# 加权平均件均保费
weighted_avg_premium = (
    df['signed_premium_yuan'].sum() / 
    df['policy_count'].sum()
)
```

## 数据清洗规则

### 除零处理

```python
def safe_divide(numerator, denominator, default=0):
    """安全除法，避免除零错误"""
    if denominator == 0 or pd.isna(denominator):
        return default
    return numerator / denominator
```

### 异常值处理

- 赔付率 > 200% → 标记为异常，单独分析
- 费用率 > 50% → 检查数据质量
- 负数边际贡献 → 正常（表示亏损）

## 多维度分析示例

### 按业务类型聚合

```python
grouped = df.groupby('business_type_category').agg({
    'signed_premium_yuan': 'sum',
    'matured_premium_yuan': 'sum',
    'reported_claim_payment_yuan': 'sum',
    'expense_amount_yuan': 'sum',
    'policy_count': 'sum',
    'claim_case_count': 'sum'
})

grouped['loss_ratio'] = (
    grouped['reported_claim_payment_yuan'] / 
    grouped['matured_premium_yuan']
)
```

### 按时间趋势分析

```python
weekly_trend = df.groupby('week_number').agg({
    'signed_premium_yuan': 'sum',
    'marginal_contribution_amount_yuan': 'sum'
}).sort_index()
```
