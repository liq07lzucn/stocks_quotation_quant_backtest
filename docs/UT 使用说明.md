# 🧪 单元测试使用说明

## 📋 快速开始

### 运行所有测试

```bash
# 方式 1: 使用脚本（推荐）
./scripts/run_tests.sh

# 方式 2: 直接运行 pytest
pytest tests/ -v

# 方式 3: 检查覆盖率
python3 scripts/check_coverage.py
```

---

## 📊 覆盖率要求

### 阈值标准

| 类型 | 阈值 | 说明 |
|------|------|------|
| **总覆盖率** | ≥ 30% | 整个项目的覆盖率 |
| **增量覆盖率** | ≥ 50% | 新提交代码的覆盖率 |

### 检查流程

```bash
# 提交前检查
python3 scripts/check_coverage.py

# 如果通过率不达标，会显示：
# ❌ 未达到阈值，还需提升 X%
```

---

## 📁 测试目录结构

```
tests/
├── __init__.py
├── test_fetch_baostock_data.py    # 日线下载测试
├── test_check_progress.py          # 进度检查测试
├── test_strategies/                # 策略测试
│   ├── test_rsi_expert.py
│   ├── test_td_sequential.py
│   └── test_magic_five_lines.py
└── ...
```

---

## 📝 测试报告

### 报告位置

运行测试后，报告保存在：

```
test_reports/
├── output_2026-03-13_19-33-12.log      # 测试日志
├── report_2026-03-13_19-33-12.html     # HTML 报告
├── junit_2026-03-13_19-33-12.xml       # JUnit XML
├── coverage_2026-03-13_19-33-12.json   # 覆盖率 JSON
├── coverage_2026-03-13_19-33-12.xml    # 覆盖率 XML
└── htmlcov_2026-03-13_19-33-12/        # HTML 覆盖率报告
    └── index.html
```

### 查看报告

```bash
# 在浏览器中打开 HTML 报告
xdg-open test_reports/report_*.html

# 查看覆盖率详情
xdg-open test_reports/htmlcov_*/index.html
```

---

## 🎯 编写测试规范

### 文件命名

```python
# 测试文件名
test_<module>.py

# 测试类名
Test<ClassName>

# 测试方法名
test_<function>_<scenario>_<expected>
```

### 基本结构

```python
import pytest
from unittest.mock import Mock, patch

class TestFunctionName:
    """测试功能说明"""
    
    @pytest.fixture
    def setup(self):
        """测试准备"""
        pass
    
    def test_success_case(self, setup):
        """测试成功场景"""
        assert result == expected
    
    def test_error_case(self, setup):
        """测试错误场景"""
        with pytest.raises(Exception):
            do_something()
    
    def test_edge_case(self, setup):
        """测试边界场景"""
        assert result is not None
```

### 覆盖率要求

**每个新函数必须包含**:

1. ✅ 正常场景测试
2. ✅ 异常场景测试
3. ✅ 边界条件测试

**示例**:

```python
def test_fetch_daily_data_success(self, mock_bs):
    """测试成功获取数据"""
    # Arrange
    mock_rs = Mock()
    mock_rs.error_code = '0'
    mock_rs.next.side_effect = [True, False]
    mock_rs.get_row_data.side_effect = [
        ['2026-03-12', '10.5', '11.0', '10.3', '10.94', '1000000', '10000000', '10.5', '4.2']
    ]
    mock_bs.query_history_k_data_plus.return_value = mock_rs
    
    # Act
    result = fetch_daily_data("000001", "2026-03-12", "2026-03-12")
    
    # Assert
    assert len(result) == 1
    assert result[0]['code'] == "000001"
    assert result[0]['close'] == 10.94
```

---

## ✅ CI/CD 集成

### 提交前检查清单

```bash
# 1. 运行测试
pytest tests/ -v

# 2. 检查覆盖率
python3 scripts/check_coverage.py

# 3. 确保所有测试通过
# ✅ 64 passed

# 4. 确保覆盖率达标
# ✅ 总覆盖率：30% >= 30%
# ✅ 增量覆盖率：50% >= 50%
```

### Git Hook（可选）

```bash
# 在 .git/hooks/pre-commit 中添加
#!/bin/bash
python3 scripts/check_coverage.py
if [ $? -ne 0 ]; then
    echo "❌ 覆盖率检查未通过"
    exit 1
fi
```

---

## 📈 当前状态

### 测试统计

| 项目 | 数量 |
|------|------|
| **测试文件** | 5 个 |
| **测试用例** | 64 个 |
| **通过率** | 100% ✅ |
| **总覆盖率** | 2.0% ⚠️ |
| **增量覆盖率** | N/A |

### 覆盖率目标

| 阶段 | 目标 | 当前 | 状态 |
|------|------|------|------|
| **阶段 1** | 30% | 2.0% | ⏳ 进行中 |
| **阶段 2** | 60% | - | ⏭️ 待开始 |
| **阶段 3** | 80% | - | ⏭️ 待开始 |

---

## 🔧 故障排查

### 问题 1: pytest-cov 未安装

```bash
# 安装依赖
pip install pytest pytest-cov pytest-html pytest-mock
```

### 问题 2: 测试文件未找到

```bash
# 检查测试目录
ls tests/test_*.py

# 确保文件名以 test_开头
```

### 问题 3: 覆盖率报告未生成

```bash
# 检查输出目录
ls -la test_reports/

# 手动创建目录
mkdir -p test_reports
```

---

## 📞 最佳实践

1. **先写测试，再写代码** (TDD)
2. **每个函数至少 3 个测试用例**
3. **测试命名要清晰**
4. **使用 Mock 隔离依赖**
5. **定期查看覆盖率报告**
6. **覆盖率不是目标，质量才是**

---

**最后更新**: 2026-03-13  
**维护者**: 龙虾 41 号 🦞
