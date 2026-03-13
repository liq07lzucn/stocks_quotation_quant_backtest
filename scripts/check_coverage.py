#!/usr/bin/env python3
"""
覆盖率检查脚本
功能：
- 计算总覆盖率
- 计算增量覆盖率（对比上次提交）
- 检查覆盖率是否达标
- 生成覆盖率报告
"""

import os
import sys
import subprocess
import json
from datetime import datetime
from pathlib import Path

# 配置
PROJECT_ROOT = Path(__file__).parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
REPORT_DIR = PROJECT_ROOT / "test_reports"
COVERAGE_THRESHOLD = 30  # 总覆盖率阈值
INCREMENTAL_THRESHOLD = 50  # 增量覆盖率阈值


def run_command(cmd, cwd=None):
    """运行命令并返回输出"""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=cwd or PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=60
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Timeout"
    except Exception as e:
        return -1, "", str(e)


def get_modified_files():
    """获取本次修改的文件列表"""
    # 获取上次提交以来的修改
    ret, stdout, stderr = run_command("git diff HEAD~1 --name-only")
    if ret != 0:
        # 如果是第一次提交，获取所有文件
        ret, stdout, stderr = run_command("git ls-files scripts/")
    
    files = [f.strip() for f in stdout.split('\n') if f.strip()]
    # 只保留 Python 文件
    py_files = [f for f in files if f.endswith('.py')]
    return py_files


def calculate_coverage():
    """运行测试并计算覆盖率"""
    print("🧪 运行单元测试...")
    
    # 确保 REPORT_DIR 存在
    REPORT_DIR.mkdir(exist_ok=True)
    
    # 运行 pytest
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    cmd = (
        f"{sys.executable} -m pytest tests/ -v --tb=short "
        f"--cov=scripts "
        f"--cov-report=json:test_reports/coverage_{timestamp}.json "
        f"--cov-report=xml:test_reports/coverage_{timestamp}.xml"
    )
    
    ret, stdout, stderr = run_command(cmd)
    
    if ret != 0:
        print(f"❌ 测试失败:\n{stderr}")
        return None, None
    
    # 解析覆盖率报告
    coverage_file = REPORT_DIR / f"coverage_{timestamp}.json"
    if not coverage_file.exists():
        print("❌ 未生成覆盖率报告")
        return None, None
    
    try:
        with open(coverage_file, 'r', encoding='utf-8') as f:
            coverage_data = json.load(f)
    except Exception as e:
        print(f"❌ 读取覆盖率报告失败：{e}")
        return None, None
    
    return coverage_data, stdout


def calculate_total_coverage(coverage_data):
    """计算总覆盖率"""
    totals = coverage_data.get('totals', {})
    covered_lines = totals.get('covered_lines', 0)
    num_statements = totals.get('num_statements', 1)
    
    if num_statements == 0:
        return 0.0
    
    return (covered_lines / num_statements) * 100


def calculate_incremental_coverage(coverage_data, modified_files):
    """计算增量覆盖率"""
    if not modified_files:
        return None
    
    files_data = coverage_data.get('files', {})
    
    total_statements = 0
    total_covered = 0
    
    for file_path, file_data in files_data.items():
        # 只统计修改的文件
        if any(file_path.endswith(mf) for mf in modified_files):
            summary = file_data.get('summary', {})
            total_statements += summary.get('num_statements', 0)
            total_covered += summary.get('covered_lines', 0)
    
    if total_statements == 0:
        return None
    
    return (total_covered / total_statements) * 100


def print_summary(total_coverage, incremental_coverage, test_output):
    """打印覆盖率摘要"""
    print("\n" + "=" * 60)
    print("📊 覆盖率报告")
    print("=" * 60)
    
    # 总覆盖率
    if total_coverage is not None:
        status = "✅" if total_coverage >= COVERAGE_THRESHOLD else "⚠️ "
        print(f"\n{status} 总覆盖率：{total_coverage:.1f}%")
        print(f"   阈值：{COVERAGE_THRESHOLD}%")
        
        if total_coverage < COVERAGE_THRESHOLD:
            print(f"   ❌ 未达到阈值，还需提升 {COVERAGE_THRESHOLD - total_coverage:.1f}%")
        else:
            print(f"   ✅ 已达到阈值")
    else:
        print("\n⚠️  总覆盖率：无法计算")
    
    # 增量覆盖率
    if incremental_coverage is not None:
        status = "✅" if incremental_coverage >= INCREMENTAL_THRESHOLD else "⚠️ "
        print(f"\n{status} 增量覆盖率：{incremental_coverage:.1f}%")
        print(f"   阈值：{INCREMENTAL_THRESHOLD}%")
        
        if incremental_coverage < INCREMENTAL_THRESHOLD:
            print(f"   ❌ 未达到阈值，还需提升 {INCREMENTAL_THRESHOLD - incremental_coverage:.1f}%")
        else:
            print(f"   ✅ 已达到阈值")
    else:
        print("\n⚠️  增量覆盖率：无修改文件或无法计算")
    
    # 测试输出摘要
    if test_output:
        print("\n📝 测试摘要:")
        lines = test_output.split('\n')
        for line in lines:
            if 'passed' in line.lower() or 'failed' in line.lower():
                print(f"   {line.strip()}")
    
    print("\n" + "=" * 60)


def main():
    """主函数"""
    print("=" * 60)
    print("🧪 覆盖率检查脚本")
    print("=" * 60)
    print()
    
    # 获取修改的文件
    print("📝 获取修改的文件...")
    modified_files = get_modified_files()
    print(f"   发现 {len(modified_files)} 个修改的文件")
    
    if modified_files:
        for f in modified_files[:5]:  # 只显示前 5 个
            print(f"   - {f}")
        if len(modified_files) > 5:
            print(f"   ... 还有 {len(modified_files) - 5} 个文件")
    
    print()
    
    # 计算覆盖率
    coverage_data, test_output = calculate_coverage()
    
    if coverage_data is None:
        print("\n❌ 覆盖率计算失败")
        sys.exit(1)
    
    # 计算总覆盖率
    total_coverage = calculate_total_coverage(coverage_data)
    
    # 计算增量覆盖率
    incremental_coverage = calculate_incremental_coverage(coverage_data, modified_files)
    
    # 打印摘要
    print_summary(total_coverage, incremental_coverage, test_output)
    
    # 判断是否通过
    passed = True
    if total_coverage is not None and total_coverage < COVERAGE_THRESHOLD:
        passed = False
    
    if incremental_coverage is not None and incremental_coverage < INCREMENTAL_THRESHOLD:
        passed = False
    
    if passed:
        print("\n✅ 覆盖率检查通过！")
        sys.exit(0)
    else:
        print("\n❌ 覆盖率检查未通过！")
        sys.exit(1)


if __name__ == "__main__":
    main()
