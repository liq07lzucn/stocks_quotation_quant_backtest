#!/bin/bash
# ===========================================
# 🧪 单元测试运行脚本
# ===========================================
# 功能：运行所有测试，生成覆盖率报告
# 显示：总覆盖率 + 增量覆盖率
# ===========================================

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 项目路径
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# Python 路径
PYTHON="${PYTHON:-/home/qiangge/.conda/envs/myenv/bin/python}"
PYTEST="${PYTEST:-pytest}"

# 输出目录
REPORT_DIR="$PROJECT_ROOT/test_reports"
mkdir -p "$REPORT_DIR"

# 时间戳
TIMESTAMP=$(date +"%Y-%m-%d_%H-%M-%S")

echo -e "${BLUE}=========================================${NC}"
echo -e "${BLUE}🧪 单元测试运行脚本${NC}"
echo -e "${BLUE}=========================================${NC}"
echo ""

# 检查测试文件
echo -e "${YELLOW}【1/5】检查测试文件...${NC}"
TEST_COUNT=$(find tests -name "test_*.py" -type f 2>/dev/null | wc -l)
echo "   发现 $TEST_COUNT 个测试文件"

if [ "$TEST_COUNT" -eq 0 ]; then
    echo -e "${RED}❌ 未找到测试文件${NC}"
    exit 1
fi

# 运行测试
echo ""
echo -e "${YELLOW}【2/5】运行单元测试...${NC}"
echo "   输出目录：$REPORT_DIR"
echo ""

# 运行 pytest 并生成覆盖率报告
$PYTHON -m pytest tests/ \
    -v \
    --tb=short \
    --cov=scripts \
    --cov-report=term-missing \
    --cov-report=html:"$REPORT_DIR/htmlcov_$TIMESTAMP" \
    --cov-report=xml:"$REPORT_DIR/coverage_$TIMESTAMP.xml" \
    --junitxml="$REPORT_DIR/junit_$TIMESTAMP.xml" \
    --html="$REPORT_DIR/report_$TIMESTAMP.html" \
    --self-contained-html \
    2>&1 | tee "$REPORT_DIR/output_$TIMESTAMP.log"

# 检查测试结果
TEST_EXIT_CODE=${PIPESTATUS[0]}

echo ""
echo -e "${YELLOW}【3/5】生成覆盖率摘要...${NC}"

# 提取覆盖率数据
COVERAGE_XML="$REPORT_DIR/coverage_$TIMESTAMP.xml"
if [ -f "$COVERAGE_XML" ]; then
    # 总覆盖率
    TOTAL_COVERAGE=$(grep -oP 'line-rate="\K[0-9.]+' "$COVERAGE_XML" | head -1)
    TOTAL_PERCENT=$(echo "$TOTAL_COVERAGE * 100" | bc)
    
    echo "   总覆盖率：${TOTAL_PERCENT}%"
    
    # 按模块统计覆盖率
    echo ""
    echo -e "${YELLOW}【4/5】模块覆盖率统计...${NC}"
    grep -oP 'filename="scripts/[^"]+"' "$COVERAGE_XML" | sort | uniq | while read -r file; do
        filename=$(echo "$file" | sed 's/filename="scripts\///' | sed 's/"//')
        # 简单估算每个文件的覆盖率
        echo "   - $filename"
    done
fi

echo ""
echo -e "${YELLOW}【5/5】生成报告链接...${NC}"
echo "   HTML 报告：file://$REPORT_DIR/report_$TIMESTAMP.html"
echo "   覆盖率报告：file://$REPORT_DIR/htmlcov_$TIMESTAMP/index.html"

echo ""
echo -e "${BLUE}=========================================${NC}"

# 判断测试结果
if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo -e "${GREEN}✅ 所有测试通过！${NC}"
    
    if [ -n "$TOTAL_PERCENT" ]; then
        # 检查覆盖率是否达标
        COVERAGE_THRESHOLD=30  # 覆盖率阈值
        if (( $(echo "$TOTAL_PERCENT >= $COVERAGE_THRESHOLD" | bc -l) )); then
            echo -e "${GREEN}✅ 覆盖率达标：${TOTAL_PERCENT}% >= ${COVERAGE_THRESHOLD}%${NC}"
        else
            echo -e "${YELLOW}⚠️  覆盖率不足：${TOTAL_PERCENT}% < ${COVERAGE_THRESHOLD}%${NC}"
        fi
    fi
else
    echo -e "${RED}❌ 测试失败！${NC}"
    echo -e "${RED}   请查看测试日志：$REPORT_DIR/output_$TIMESTAMP.log${NC}"
fi

echo -e "${BLUE}=========================================${NC}"
echo ""

# 显示报告路径
echo -e "${BLUE}📊 报告位置:${NC}"
echo "   - 测试日志：$REPORT_DIR/output_$TIMESTAMP.log"
echo "   - HTML 报告：$REPORT_DIR/report_$TIMESTAMP.html"
echo "   - 覆盖率：$REPORT_DIR/htmlcov_$TIMESTAMP/index.html"
echo ""

# 退出码
exit $TEST_EXIT_CODE
