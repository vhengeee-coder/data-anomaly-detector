---
name: data-anomaly-detector
description: 数据异常预警分析工具。自动分析数据中的异常值、突变点、趋势变化，生成异常预警报告。支持多种数据格式输入，提供异常原因分析和建议。当用户需要分析数据异常、检测数据问题时触发。
---

# 数据异常预警分析

## 概述

本skill帮助用户自动检测和分析数据中的异常情况，包括异常值、突变点、趋势异常等，并生成详细的异常预警报告，提供可能的原因分析和处理建议。

**核心能力：**
- 多种异常检测算法（统计方法、趋势分析、突变检测）
- 支持多种数据格式（CSV、JSON、表格文本）
- 自动生成异常预警报告
- 异常原因智能分析
- 处理建议生成
- 历史异常记录追踪

---

## 快速命令参考

所有操作通过 `scripts/anomaly_detector.py` 脚本执行。

### 初始化
```bash
python scripts/anomaly_detector.py init
```

### 异常检测
```bash
# 从JSON数据检测
python scripts/anomaly_detector.py detect --json '{"data":[100,105,98,500,102]}'

# 从CSV文件检测
python scripts/anomaly_detector.py detect --file "sales_data.csv" --column "sales"

# 从表格文本检测
python scripts/anomaly_detector.py detect --text "
日期,销售额
2024-01-01,1000
2024-01-02,1050
2024-01-03,5000
2024-01-04,980
"

# 指定检测方法
python scripts/anomaly_detector.py detect --json '...' --method zscore

# 设置敏感度
python scripts/anomaly_detector.py detect --json '...' --sensitivity high
```

### 报告管理
```bash
# 列出历史报告
python scripts/anomaly_detector.py list

# 查看报告详情
python scripts/anomaly_detector.py view --id report_xxx

# 导出报告
python scripts/anomaly_detector.py export --id report_xxx --format markdown
```

### 配置管理
```bash
# 查看检测配置
python scripts/anomaly_detector.py config show

# 设置阈值
python scripts/anomaly_detector.py config set --threshold 3.0

# 设置检测方法
python scripts/anomaly_detector.py config set --method iqr
```

---

## 数据存储结构

```
data/
├── reports.json          # 异常报告存储
└── config.json           # 检测配置
```

### reports.json 格式

```json
{
  "reports": [
    {
      "id": "report_20240107_001",
      "created_at": "2024-01-07T10:00:00Z",
      "data_info": {
        "source": "json",
        "count": 100,
        "time_range": "2024-01-01 ~ 2024-01-07"
      },
      "anomalies": [
        {
          "index": 45,
          "value": 5000,
          "expected_range": [950, 1100],
          "deviation": 4.5,
          "type": "spike",
          "severity": "high",
          "possible_causes": ["数据录入错误", "促销活动", "系统异常"],
          "suggestions": ["核实数据来源", "检查是否有促销活动"]
        }
      ],
      "summary": {
        "total_anomalies": 3,
        "high_severity": 1,
        "medium_severity": 2,
        "trend": "上升"
      }
    }
  ]
}
```

---

## 异常检测方法

### 1. Z-Score方法 (zscore)
基于标准差的统计方法，适用于正态分布数据。
- 阈值默认：3（可调整）
- 敏感度：低/中/高对应不同阈值

### 2. IQR方法 (iqr)
基于四分位距的方法，对异常值更鲁棒。
- 默认系数：1.5
- 适用于非正态分布数据

### 3. 趋势分析方法 (trend)
检测数据趋势的突变点。
- 使用移动平均检测趋势变化
- 适用于时间序列数据

### 4. 综合方法 (combined)
综合多种方法，提高检测准确率。

---

## 工作流程

### 流程一：交互式检测

```
用户: 帮我分析这组销售数据有没有异常
AI: 📊 请提供您的数据，支持以下格式：
    1. 直接粘贴数据（表格或列表）
    2. 提供CSV文件路径
    3. JSON格式数据

用户: [粘贴数据]
     日期,销售额
     2024-01-01,1000
     2024-01-02,1050
     2024-01-03,980
     2024-01-04,5000
     2024-01-05,1020
     2024-01-06,990
     2024-01-07,1010

AI: 🔍 正在分析数据...

    ✅ 分析完成！发现 1 个异常点

    ⚠️ **异常预警报告**
    
    ## 数据概览
    - 数据量：7条
    - 平均值：1,293
    - 标准差：1,478
    - 正常范围：[850, 1,150]
    
    ## 异常详情
    
    ### 🔴 高严重性异常
    | 日期 | 实际值 | 预期范围 | 偏离程度 |
    |------|--------|---------|---------|
    | 2024-01-04 | 5,000 | 850-1,150 | +334% |
    
    **可能原因：**
    1. 数据录入错误（可能性：高）
    2. 特殊促销活动
    3. 系统统计异常
    
    **处理建议：**
    1. 核实该日期数据来源
    2. 检查是否有促销活动记录
    3. 如确认错误，建议修正或剔除
    
    ## 趋势分析
    整体趋势：平稳（排除异常后）
    
    ---
    是否需要保存此报告？
```

### 流程二：快速检测

```bash
python scripts/anomaly_detector.py detect --json '{"values":[100,105,98,500,102,99,103]}' --name "销售数据"
```

---

## 意图识别

| 意图 | 触发关键词 | 映射命令 |
|------|-----------|---------|
| 异常检测 | "分析数据异常"、"检测异常值"、"数据有没有问题" | `detect` |
| 查看报告 | "异常报告"、"之前的分析结果" | `list` |
| 设置配置 | "调整检测阈值"、"设置敏感度" | `config set` |

---

## 错误处理

```
# 数据格式错误
用户: 帮我分析数据异常
AI: 📊 请提供需要分析的数据。
    支持格式：
    - 表格文本（带表头）
    - JSON数组
    - CSV文件路径

# 数据量不足
AI: ⚠️ 数据量不足（少于5条），无法进行有效的异常检测。
    请提供更多数据点。

# 无法解析数据
AI: ❌ 无法解析数据格式，请检查数据格式是否正确。
    示例格式：
    日期,数值
    2024-01-01,100
    2024-01-02,105
```

---

## 依赖

- Python >= 3.8
- 无需额外第三方库（使用标准库实现统计算法）

## 许可证

MIT License
