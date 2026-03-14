#!/usr/bin/env python3
"""
股票量化交易系统 - API 测试脚本
用于验证 Flask 和 FastAPI 迁移前后 API 行为一致性

用法:
    python test_api.py
    python test_api.py --base-url http://localhost:8000
"""
import json
import sys
import time
from dataclasses import dataclass
from dataclasses import field
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.request import Request
from urllib.request import urlopen


# ==================== 测试配置 ====================


@dataclass
class TestConfig:
    """测试配置"""

    base_url: str = "http://localhost:8000"
    timeout: int = 10
    verbose: bool = True


# ==================== 测试用例 ====================


@dataclass
class TestCase:
    """测试用例"""

    name: str
    method: str
    path: str
    params: Optional[Dict] = None
    expected_status: int = 200
    expected_fields: List[str] = field(default_factory=list)
    skip: bool = False
    description: str = ""


# 所有 API 测试用例
TEST_CASES = [
    # Health Check
    TestCase(
        name="Health Check",
        method="GET",
        path="/api/health",
        expected_fields=["status"],
    ),
    # Dashboard API
    TestCase(
        name="Dashboard Stats",
        method="GET",
        path="/api/dashboard/stats",
        expected_fields=["marketIndex", "signalCount", "stockCount"],
    ),
    TestCase(
        name="Market Data",
        method="GET",
        path="/api/dashboard/market",
        expected_fields=["index", "change", "chartData"],
    ),
    TestCase(
        name="Signals",
        method="GET",
        path="/api/dashboard/signals",
        params={"limit": "5"},
        expected_fields=[],
    ),
    TestCase(
        name="Watchlist",
        method="GET",
        path="/api/dashboard/watchlist",
        expected_fields=[],
    ),
    # Stock API
    TestCase(
        name="Search Stock by Code",
        method="GET",
        path="/api/stocks/search",
        params={"q": "600519"},
        expected_fields=["count", "results"],
    ),
    TestCase(
        name="Search Stock by Name",
        method="GET",
        path="/api/stocks/search",
        params={"q": "maotai"},
        expected_fields=["count", "results"],
    ),
    TestCase(
        name="Kline Daily",
        method="GET",
        path="/api/stocks/600519/kline",
        params={"period": "daily"},
        expected_fields=["count", "data", "period"],
    ),
    TestCase(
        name="Kline Weekly",
        method="GET",
        path="/api/stocks/600519/kline",
        params={"period": "weekly"},
        expected_fields=["count", "data", "period"],
    ),
    TestCase(
        name="Stock Info",
        method="GET",
        path="/api/stocks/600519/info",
        expected_fields=["code", "name"],
    ),
    TestCase(
        name="Stock Quote",
        method="GET",
        path="/api/stocks/600519/quote",
        expected_fields=["code", "close_price"],
    ),
    TestCase(
        name="All Stocks",
        method="GET",
        path="/api/stocks/all",
        expected_fields=["count", "stocks"],
    ),
    # Cache API
    TestCase(
        name="Cache Info",
        method="GET",
        path="/api/cache/info",
        expected_fields=["memory_cache_keys"],
    ),
]


# ==================== HTTP 客户端 ====================


class APIClient:
    """简单的 HTTP API 客户端"""

    def __init__(self, config: TestConfig):
        self.config = config

    def request(
        self, method: str, path: str, params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """发送 HTTP 请求"""
        # 构建 URL
        url = f"{self.config.base_url}{path}"
        if params:
            query_string = "&".join(f"{k}={v}" for k, v in params.items())
            url = f"{url}?{query_string}"

        # 创建请求
        req = Request(url, method=method)
        req.add_header("Accept", "application/json")

        try:
            # 发送请求
            start_time = time.time()
            with urlopen(req, timeout=self.config.timeout) as response:
                elapsed = time.time() - start_time
                data = json.loads(response.read().decode())
                return {
                    "status": response.status,
                    "data": data,
                    "elapsed": elapsed,
                    "success": True,
                }
        except HTTPError as e:
            return {"status": e.code, "error": str(e), "success": False, "elapsed": 0}
        except URLError as e:
            return {"status": 0, "error": str(e), "success": False, "elapsed": 0}


# ==================== 测试执行器 ====================


class APITestRunner:
    """API 测试执行器"""

    def __init__(self, config: TestConfig):
        self.config = config
        self.client = APIClient(config)
        self.results: List[Dict] = []

    def run_test(self, test_case: TestCase) -> Dict[str, Any]:
        """运行单个测试用例"""
        if self.config.verbose:
            print(f"  Testing: {test_case.name}...", end=" ")

        # 跳过跳过的测试
        if test_case.skip:
            if self.config.verbose:
                print("SKIP")
            return {"name": test_case.name, "status": "skipped"}

        # 发送请求
        result = self.client.request(test_case.method, test_case.path, test_case.params)

        # 验证状态码
        if not result["success"]:
            if self.config.verbose:
                print(f"FAILED: {result['error']}")
            return {
                "name": test_case.name,
                "status": "failed",
                "error": result["error"],
            }

        if result["status"] != test_case.expected_status:
            if self.config.verbose:
                print(
                    f"FAILED: Status {result['status']} != {test_case.expected_status}"
                )
            return {
                "name": test_case.name,
                "status": "failed",
                "error": f"Status code mismatch",
            }

        # 验证必需字段
        data = result["data"]
        missing_fields = []
        for field in test_case.expected_fields:
            if field not in data:
                missing_fields.append(field)

        if missing_fields:
            if self.config.verbose:
                print(f"FAILED: Missing fields {missing_fields}")
            return {
                "name": test_case.name,
                "status": "failed",
                "error": f"Missing fields: {missing_fields}",
            }

        # 验证数据类型（如果是列表，检查长度）
        if "count" in data and isinstance(data.get("count"), int):
            if "data" in data and isinstance(data["data"], list):
                if len(data["data"]) != data["count"]:
                    if self.config.verbose:
                        print(
                            f"⚠ 警告：count({data['count']}) 与 data 长度 ({len(data['data'])}) 不匹配"
                        )

        # 测试通过
        if self.config.verbose:
            elapsed_ms = result["elapsed"] * 1000
            print(f"PASSED ({elapsed_ms:.1f}ms)")

        return {
            "name": test_case.name,
            "status": "passed",
            "elapsed": result["elapsed"],
            "data_size": len(json.dumps(data)),
        }

    def run_all(self, test_cases: List[TestCase]) -> Dict[str, Any]:
        """运行所有测试"""
        print(f"\n{'='*60}")
        print(f"API Test Started")
        print(f"Base URL: {self.config.base_url}")
        print(f"Test Cases: {len(test_cases)}")
        print(f"{'='*60}\n")

        start_time = time.time()
        self.results = []

        for test_case in test_cases:
            result = self.run_test(test_case)
            self.results.append(result)

        total_time = time.time() - start_time

        # 统计结果
        passed = sum(1 for r in self.results if r["status"] == "passed")
        failed = sum(1 for r in self.results if r["status"] == "failed")
        skipped = sum(1 for r in self.results if r["status"] == "skipped")

        # 打印总结
        print(f"\n{'='*60}")
        print(f"Test Summary")
        print(f"{'='*60}")
        print(f"Total: {len(self.results)}")
        print(f"PASSED: {passed}")
        print(f"FAILED: {failed}")
        print(f"SKIPPED: {skipped}")
        print(f"Total Time: {total_time:.2f}s")
        print(f"{'='*60}\n")

        # 显示失败的测试
        if failed > 0:
            print("Failed Tests:")
            for r in self.results:
                if r["status"] == "failed":
                    print(f"  - {r['name']}: {r.get('error', 'Unknown error')}")
            print()

        return {
            "total": len(self.results),
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "total_time": total_time,
            "results": self.results,
        }


# ==================== 主函数 ====================


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="API 测试脚本")
    parser.add_argument(
        "--base-url", default="http://localhost:8000", help="API 基础 URL"
    )
    parser.add_argument("--timeout", type=int, default=10, help="请求超时时间（秒）")
    parser.add_argument("--quiet", action="store_true", help="静默模式，只显示总结")
    parser.add_argument("--output", help="输出结果到 JSON 文件")

    args = parser.parse_args()

    # 创建配置
    config = TestConfig(
        base_url=args.base_url, timeout=args.timeout, verbose=not args.quiet
    )

    # 创建测试执行器
    runner = APITestRunner(config)

    # 运行测试
    summary = runner.run_all(TEST_CASES)

    # 输出到文件
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        print(f"测试结果已保存到：{args.output}")

    # 返回退出码
    sys.exit(0 if summary["failed"] == 0 else 1)


if __name__ == "__main__":
    main()
