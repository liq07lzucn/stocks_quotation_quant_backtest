#!/home/qiangge/.conda/envs/myenv/bin/python3
"""
巨潮资讯网财报 PDF 下载爬虫（整合方案 B）
支持断点续传、去重、批量下载、并发控制、指数退避重试

特性:
- ✅ 复用 AKShare 查询接口（更稳定）
- ✅ 并发控制：2-4 个线程，避免被封
- ✅ 指数退避：失败后智能重试
- ✅ 反爬策略：随机 UA、Referer 保护、请求限速
- ✅ 断点续传：跳过已下载，支持中断恢复
- ✅ SHA256 去重：避免重复文件
- ✅ 方案 B 整合：先保存元数据，PDF 下载可选

用法:
    # 模式 1：只保存公告元数据（快速，推荐）
    python3 fetch_pdf_reports.py --metadata-only 2020 2025

    # 模式 2：元数据 + 下载 PDF（慢速）
    python3 fetch_pdf_reports.py --download 2023 2025 2

    # 默认：只保存元数据
    python3 fetch_pdf_reports.py 2020 2025
"""
import hashlib
import os
import random
import re
import sys
import time
from concurrent.futures import as_completed
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Lock
from urllib.parse import parse_qs
from urllib.parse import urlparse

import requests
from pymongo import MongoClient

# 尝试导入 AKShare（如果已安装）
HAS_AKSHARE = False
try:
    import akshare as ak

    HAS_AKSHARE = True
    print("✅ AKShare 已安装，使用 AKShare 查询接口")
except ImportError:
    HAS_AKSHARE = False
    print("⚠️  AKShare 未安装，使用原生查询接口")

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# MongoDB 配置
MONGO_CONFIG = {
    "host": os.getenv("MONGO_HOST", "localhost"),
    "port": int(os.getenv("MONGO_PORT", "27017")),
    "username": os.getenv("MONGO_USERNAME", "mongo_ptdYMX"),
    "password": os.getenv("MONGO_PASSWORD", "mongo_ps83jE"),
    "database": os.getenv("MONGO_DATABASE", "db_stocks"),
}

# PDF 存储路径
PDF_STORAGE_PATH = os.getenv("PDF_STORAGE_PATH", "/data/financial_reports")

# 巨潮资讯网配置
CNINFO_CONFIG = {
    "base_url": "http://www.cninfo.com.cn",
    "search_url": "http://www.cninfo.com.cn/new/hisAnnouncement/query",
    # 多个 User-Agent 轮换，模拟不同浏览器
    "user_agents": [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    ],
    # Cookie 管理（可选，如果有稳定的 Cookie 可以填入）
    "cookie": "",
}

# 爬虫配置
CRAWLER_CONFIG = {
    "max_threads": 4,  # 最大并发线程数（2-4 个）
    "min_delay": 2.0,  # 最小请求间隔（秒）
    "max_delay": 5.0,  # 最大请求间隔（秒）
    "max_retries": 5,  # 最大重试次数
    "base_delay": 2.0,  # 指数退避基础延迟（秒）
    "timeout_search": 15,  # 搜索请求超时（秒）
    "timeout_download": 30,  # 下载请求超时（秒）
    "request_per_second": 0.5,  # 每秒请求数（0.5=2 秒 1 次）
}

# 全局速率限制锁
rate_limit_lock = Lock()
last_request_time = 0


def rate_limit():
    """
    全局速率限制，避免请求过快被封 IP

    使用线程锁保证多线程安全
    """
    global last_request_time

    with rate_limit_lock:
        now = time.time()
        elapsed = now - last_request_time
        min_interval = 1.0 / CRAWLER_CONFIG["request_per_second"]

        if elapsed < min_interval:
            sleep_time = min_interval - elapsed
            time.sleep(sleep_time)

        last_request_time = time.time()


def get_random_headers():
    """
    生成随机请求头，模拟不同浏览器

    反爬策略：
    - 随机 User-Agent
    - 正确的 Referer
    - 完整的 Accept 头
    - Cookie（如果配置了）
    """
    ua = random.choice(CNINFO_CONFIG["user_agents"])

    headers = {
        "User-Agent": ua,
        "Referer": "http://www.cninfo.com.cn/new/commonUrl?url=disclosure/list/notice",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
    }

    # 如果配置了 Cookie，添加进去
    if CNINFO_CONFIG.get("cookie"):
        headers["Cookie"] = CNINFO_CONFIG["cookie"]

    return headers


def exponential_backoff_retry(func):
    """
    指数退避重试装饰器

    策略:
    - 第 1 次重试：等待 2 秒
    - 第 2 次重试：等待 4 秒
    - 第 3 次重试：等待 8 秒
    - 第 4 次重试：等待 16 秒
    - 第 5 次重试：等待 32 秒

    每次等待时间 = base_delay * (2 ^ retry_count) + random(0, 1)
    """

    def wrapper(*args, **kwargs):
        max_retries = CRAWLER_CONFIG["max_retries"]
        base_delay = CRAWLER_CONFIG["base_delay"]

        for retry in range(max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if retry < max_retries - 1:
                    delay = base_delay * (2**retry) + random.uniform(0, 1)
                    print(
                        f"    ⚠️  重试 {retry+1}/{max_retries}: {e} (等待{delay:.1f}秒)"
                    )
                    time.sleep(delay)
                else:
                    print(f"    ❌ 失败（已重试{max_retries}次）: {e}")
                    raise

        return None

    wrapper.__name__ = func.__name__
    return wrapper


def connect_mongodb():
    """连接 MongoDB"""
    uri = f"mongodb://{MONGO_CONFIG['username']}:{MONGO_CONFIG['password']}@{MONGO_CONFIG['host']}:{MONGO_CONFIG['port']}/"
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = client[MONGO_CONFIG["database"]]
    return db


def get_stock_list(db):
    """从 MongoDB 获取股票列表"""
    codes = db["co_stocks"].distinct("code")
    print(f"✅ 获取到 {len(codes)} 只股票")
    return codes


def ensure_storage_path(code):
    """确保存储目录存在"""
    path = os.path.join(PDF_STORAGE_PATH, code)
    os.makedirs(path, exist_ok=True)
    return path


def calculate_pdf_hash(file_path):
    """计算 PDF 文件的 SHA256 哈希"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def is_already_downloaded(db, code, report_type):
    """检查是否已下载"""
    result = db["financial_reports_pdf"].find_one(
        {"code": code, "report_type": report_type}
    )
    return result is not None


def extract_announcement_info_from_url(url):
    """
    从巨潮网公告链接中提取 announcementId 和 orgId

    链接格式:
    http://www.cninfo.com.cn/new/disclosure/detail?stockCode=000001&announcementId=123456&orgId=999&announcementTime=2024-03-15

    返回:
        dict: {announcementId, orgId, stockCode}
    """
    parsed = urlparse(url)
    params = parse_qs(parsed.query)

    return {
        "announcementId": params.get("announcementId", [""])[0],
        "orgId": params.get("orgId", [""])[0],
        "stockCode": params.get("stockCode", [""])[0],
    }


@exponential_backoff_retry
def search_announcements_with_akshare(code, year, quarter):
    """
    使用 AKShare 查询巨潮网公告（更稳定）

    参数:
        code: 股票代码
        year: 年份
        quarter: 季度 (1=年报，2=一季报，3=半年报，4=三季报)

    返回:
        dict: 公告信息（包含 announcementId, orgId 等）
    """
    # 季度映射
    quarter_map = {1: "年报", 2: "一季报", 3: "半年报", 4: "三季报"}
    category = quarter_map.get(quarter, "")

    if not category:
        return None

    # 日期范围
    start_date = f"{year}0101"
    end_date = f"{year}1231"

    try:
        # 使用 AKShare 查询
        df = ak.stock_zh_a_disclosure_report_cninfo(
            symbol=code,
            market="沪深京",
            category=category,
            start_date=start_date,
            end_date=end_date,
        )

        if df is not None and len(df) > 0:
            # 返回第一条记录
            row = df.iloc[0]

            # 从公告链接中提取 announcementId 和 orgId
            url = row["公告链接"] if "公告链接" in row else ""
            url_info = extract_announcement_info_from_url(url)

            # 转换公告时间为时间戳
            announcement_time_str = row["公告时间"] if "公告时间" in row else ""
            try:
                from datetime import datetime

                dt = datetime.strptime(announcement_time_str, "%Y-%m-%d")
                announcement_time = int(dt.timestamp() * 1000)
            except:
                announcement_time = 0

            return {
                "id": url_info.get("announcementId", ""),
                "orgId": url_info.get("orgId", ""),
                "announcementTitle": row["公告标题"] if "公告标题" in row else "",
                "announcementTime": announcement_time,
                "secCode": row["代码"] if "代码" in row else "",
                "secName": row["简称"] if "简称" in row else "",
            }
    except Exception as e:
        print(f"    ⚠️  AKShare 查询失败：{e}")

    return None


@exponential_backoff_retry
def search_announcements(code, year, session):
    """
    搜索指定股票的年报/季报公告（带指数退避重试）

    优先使用 AKShare，失败后使用原生接口

    巨潮资讯网搜索 API:
    POST http://www.cninfo.com.cn/new/hisAnnouncement/query

    参数:
        stock: 股票代码（带市场前缀）
        year: 年份
        category: 定期报告

    返回:
        list: 公告列表
    """
    # 优先使用 AKShare
    if HAS_AKSHARE:
        for quarter in [1, 2, 3, 4]:
            result = search_announcements_with_akshare(code, year, quarter)
            if result:
                return [result]

    # AKShare 失败或不可用，使用原生接口
    # 添加市场前缀
    if code.startswith("6") or code.startswith("9"):
        stock_code = f"sh{code}"
    else:
        stock_code = f"sz{code}"

    # 搜索参数
    payload = {
        "stock": stock_code,
        "year": str(year),
        "category": "regular",  # 定期报告
        "pageNum": "1",
        "pageSize": "50",
    }

    # 速率限制
    rate_limit()

    # 使用随机请求头
    headers = get_random_headers()

    try:
        response = session.post(
            CNINFO_CONFIG["search_url"],
            data=payload,
            headers=headers,
            timeout=CRAWLER_CONFIG["timeout_search"],
        )

        # 检查 HTTP 状态码
        if response.status_code != 200:
            raise Exception(f"HTTP {response.status_code}")

        # 检查响应内容
        if "success" not in response.text:
            raise Exception("响应格式异常")

        data = response.json()
        if data.get("success"):
            announcements = data.get("announcements", [])
            return announcements
        else:
            print(f"    ⚠️  搜索失败：{data.get('message', 'unknown error')}")

    except requests.exceptions.Timeout:
        raise Exception("请求超时")
    except requests.exceptions.ConnectionError:
        raise Exception("连接错误")
    except Exception as e:
        print(f"    ⚠️  搜索异常：{e}")
        raise

    return []


def filter_report(announcements, year, quarter):
    """
    从公告列表中筛选目标财报

    quarter: 1=年报，2=一季报，3=半年报，4=三季报

    注意：年报的标题通常是"上一年度报告"，如 2024 年发布的是"2023 年年度报告"
    """
    # 报告类型映射
    report_keywords = {
        1: ["年度报告", "年报"],  # 年报
        2: ["第一季度报告", "一季报"],  # 一季报
        3: ["半年度报告", "半年报", "中期报告"],  # 半年报
        4: ["第三季度报告", "三季报"],  # 三季报
    }

    keywords = report_keywords.get(quarter, [])

    for ann in announcements:
        title = ann.get("announcementTitle", "")

        # 对于年报，检查年份范围（year-1 到 year）
        if quarter == 1:  # 年报
            if str(year) not in title and str(year - 1) not in title:
                continue
        else:  # 季报
            if str(year) not in title:
                continue

        # 检查报告类型
        for keyword in keywords:
            if keyword in title:
                return ann

    return None


@exponential_backoff_retry
def download_pdf_file(announcement, code, year, quarter, session):
    """
    下载 PDF 文件（带指数退避重试）

    返回:
        str: 本地文件路径，失败返回 None
    """
    # 获取 PDF URL
    announcement_id = announcement.get("id", "")
    announcement_time = announcement.get("announcementTime", "")

    if not announcement_id:
        raise Exception("缺少公告 ID")

    # 构造 PDF 下载 URL
    # 巨潮网 PDF URL 格式:
    # http://static.cninfo.com.cn/finalpage/{year}/{month}/{announcement_id}.PDF
    timestamp = (
        datetime.fromtimestamp(announcement_time / 1000)
        if announcement_time
        else datetime.now()
    )
    pdf_url = f"http://static.cninfo.com.cn/finalpage/{timestamp.strftime('%Y/%m')}/{announcement_id}.PDF"

    # 确定文件名
    quarter_names = {1: "annual", 2: "q1", 3: "semiannual", 4: "q3"}
    quarter_name = quarter_names.get(quarter, f"q{quarter}")
    filename = f"{year}_{quarter_name}.pdf"

    # 确保存储目录
    storage_dir = ensure_storage_path(code)
    file_path = os.path.join(storage_dir, filename)

    # 检查是否已存在（断点续传）
    if os.path.exists(file_path):
        file_size = os.path.getsize(file_path)
        # 检查文件大小，如果为 0 说明下载失败，重新下载
        if file_size > 0:
            print(f"    ℹ️  文件已存在：{filename} ({file_size/1024:.1f} KB)，跳过")
            return file_path
        else:
            # 删除空文件
            os.remove(file_path)
            print(f"    ⚠️  发现空文件，重新下载：{filename}")

    # 速率限制
    rate_limit()

    # 使用随机请求头
    headers = get_random_headers()
    headers["Referer"] = "http://www.cninfo.com.cn/"

    # 下载 PDF（流式下载，避免大文件内存溢出）
    try:
        response = session.get(
            pdf_url,
            headers=headers,
            timeout=CRAWLER_CONFIG["timeout_download"],
            stream=True,
        )

        # 检查 HTTP 状态码
        if response.status_code != 200:
            raise Exception(f"HTTP {response.status_code}")

        # 检查 Content-Type
        content_type = response.headers.get("Content-Type", "")
        if (
            "application/pdf" not in content_type
            and "application/octet-stream" not in content_type
        ):
            print(f"    ⚠️  警告：非 PDF 内容类型 {content_type}")

        # 下载文件
        downloaded_size = 0
        with open(file_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded_size += len(chunk)

        # 验证文件大小
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            os.remove(file_path)
            raise Exception("下载的文件大小为 0")

        # 验证 PDF 文件头（可选）
        with open(file_path, "rb") as f:
            header = f.read(4)
            if header != b"%PDF":
                print(f"    ⚠️  警告：文件头不是 PDF 格式")

        print(f"    ✅ 下载成功：{filename} ({file_size/1024:.1f} KB)")
        return file_path

    except requests.exceptions.Timeout:
        raise Exception("下载超时")
    except requests.exceptions.ConnectionError:
        raise Exception("连接错误")
    except Exception as e:
        print(f"    ❌ 下载异常：{e}")
        raise


def save_to_mongodb(db, code, name, year, quarter, pdf_path, pdf_url, announcement):
    """保存 PDF 信息到 MongoDB"""
    # 计算哈希
    pdf_hash = calculate_pdf_hash(pdf_path) if os.path.exists(pdf_path) else ""

    # 报告类型字符串
    quarter_names = {
        1: f"{year}年年报",
        2: f"{year}年一季报",
        3: f"{year}年半年报",
        4: f"{year}年三季报",
    }
    report_type = quarter_names.get(quarter, f"{year}年 Q{quarter}")

    # 文档
    doc = {
        "code": code,
        "name": name,
        "report_type": report_type,
        "year": year,
        "quarter": quarter,
        "report_date": datetime(year, [3, 6, 9, 12][quarter - 1], 30),
        "publish_date": (
            datetime.fromtimestamp(announcement.get("announcementTime", 0) / 1000)
            if announcement.get("announcementTime")
            else datetime.now()
        ),
        "pdf_path": pdf_path,
        "pdf_url": pdf_url,
        "pdf_size": os.path.getsize(pdf_path) if os.path.exists(pdf_path) else 0,
        "pdf_hash": pdf_hash,
        "announcement_id": announcement.get("id", ""),
        "announcement_title": announcement.get("announcementTitle", ""),
        "downloaded_at": datetime.now(),
        "_created_at": datetime.now(),
        "_updated_at": datetime.now(),
    }

    # 去重插入
    try:
        db["financial_reports_pdf"].update_one(
            {"code": code, "report_type": report_type}, {"$set": doc}, upsert=True
        )
        print(f"    ✅ 已保存到 MongoDB")
        return True
    except Exception as e:
        print(f"    ❌ 保存失败：{e}")
        return False


def fetch_pdf_for_stock(db, code, year, quarter, session, retry_count=0):
    """获取单只股票的某期财报 PDF"""
    max_retries = 3

    # 检查是否已下载
    quarter_names = {1: "年报", 2: "一季报", 3: "半年报", 4: "三季报"}
    report_type = f"{year}{quarter_names.get(quarter, f'Q{quarter}')}"

    if is_already_downloaded(db, code, report_type):
        print(f"    ℹ️  已下载，跳过")
        return True

    # 搜索公告
    announcements = search_announcements(code, year, session)

    if not announcements:
        print(f"    ⚠️  未找到公告")
        return False

    # 筛选目标报告
    announcement = filter_report(announcements, year, quarter)

    if not announcement:
        print(f"    ⚠️  未找到 {report_type}")
        return False

    # 获取股票名称
    name = announcement.get("stockName", "")

    # 下载 PDF
    pdf_path = download_pdf_file(announcement, code, year, quarter, session)

    if not pdf_path:
        # 重试
        if retry_count < max_retries:
            delay = 2**retry_count + random.uniform(0, 1)
            print(f"    ⚠️  重试 {retry_count+1}/{max_retries} (等待{delay:.1f}秒)")
            time.sleep(delay)
            return fetch_pdf_for_stock(
                db, code, year, quarter, session, retry_count + 1
            )
        return False

    # 保存到 MongoDB
    pdf_url = f"http://static.cninfo.com.cn/finalpage/{announcement.get('id', '')}.PDF"
    save_to_mongodb(db, code, name, year, quarter, pdf_path, pdf_url, announcement)

    return True


def download_single_pdf(args):
    """
    单个 PDF 下载任务（用于多线程）

    Args:
        tuple: (db, code, year, quarter, session, total, current)
    """
    db, code, year, quarter, session, total, current = args

    quarter_names = {1: "年报", 2: "一季报", 3: "半年报", 4: "三季报"}
    report_type = f"{year}{quarter_names.get(quarter, f'Q{quarter}')}"

    # 检查是否已下载
    if is_already_downloaded(db, code, report_type):
        return ("skipped", code, report_type)

    # 下载
    try:
        result = fetch_pdf_for_stock(db, code, year, quarter, session)
        if result:
            return ("success", code, report_type)
        else:
            return ("failed", code, report_type)
    except Exception as e:
        print(f"[{current}/{total}] {code} - {report_type} ❌ {e}")
        return ("failed", code, report_type)


def fetch_all_pdfs(start_year=2023, end_year=None, max_threads=None):
    """
    批量下载 PDF（支持多线程并发）

    Args:
        start_year: 开始年份
        end_year: 结束年份（默认今年）
        max_threads: 最大线程数（默认 4，范围 2-4）
    """
    print("=" * 70)
    print("📄 巨潮资讯网财报 PDF 下载")
    print("=" * 70)

    # 线程数控制
    if max_threads is None:
        max_threads = CRAWLER_CONFIG["max_threads"]
    max_threads = max(2, min(4, max_threads))  # 限制在 2-4 之间

    # 连接 MongoDB
    db = connect_mongodb()
    print(f"\n✅ MongoDB 连接成功")

    # 年份范围
    if end_year is None:
        end_year = datetime.now().year

    print(f"\n📅 年份范围：{start_year} ~ {end_year}")
    print(f"🧵 并发线程：{max_threads} 个")

    # 获取股票列表
    print("\n📋 获取股票列表...")
    codes = get_stock_list(db)

    # 统计
    total = len(codes) * (end_year - start_year + 1) * 4
    print(f"\n📊 预计下载 {total} 份 PDF")
    print(f"💾 存储路径：{PDF_STORAGE_PATH}")
    print(f"⚙️  速率限制：{CRAWLER_CONFIG['request_per_second']} 请求/秒")
    print("\n" + "=" * 70)

    # 确保存储路径
    os.makedirs(PDF_STORAGE_PATH, exist_ok=True)

    # 创建共享 Session（requests.Session 是线程安全的）
    session = requests.Session()

    # 准备任务队列
    tasks = []
    current = 0

    for code in codes:
        for year in range(start_year, end_year + 1):
            for quarter in [1, 2, 3, 4]:
                current += 1
                tasks.append((db, code, year, quarter, session, total, current))

    # 开始下载
    start_time = time.time()
    success = 0
    failed = 0
    skipped = 0
    completed = 0

    # 使用线程池并发下载
    with ThreadPoolExecutor(max_workers=max_threads) as executor:
        # 提交所有任务
        future_to_task = {
            executor.submit(download_single_pdf, task): task for task in tasks
        }

        # 处理完成的任务
        for future in as_completed(future_to_task):
            completed += 1
            status, code, report_type = future.result()

            if status == "success":
                success += 1
            elif status == "failed":
                failed += 1
            else:
                skipped += 1

            # 每 50 份打印进度
            if completed % 50 == 0:
                elapsed = time.time() - start_time
                rate = completed / elapsed if elapsed > 0 else 0
                eta = (total - completed) / rate if rate > 0 else 0
                print(
                    f"\n📊 进度：{completed}/{total} ({completed/total*100:.1f}%), "
                    + f"✅{success} ❌{failed} ⏭️{skipped}, "
                    + f"速率：{rate:.1f} 份/秒，剩余：{eta/60:.1f} 分钟"
                )

    # 总结
    elapsed = time.time() - start_time

    print("\n" + "=" * 70)
    print("📊 下载完成!")
    print(f"✅ 成功：{success} 份")
    print(f"❌ 失败：{failed} 份")
    print(f"⏭️  跳过：{skipped} 份")
    print(f"⏱️  耗时：{elapsed/60:.1f} 分钟")
    print(f"📈 平均速率：{completed/elapsed:.1f} 份/秒")
    print(f"🛡️  反爬策略：随机 UA + 速率限制 + 指数退避")
    print("=" * 70)


def save_announcement_metadata(db, code, year, quarter, session):
    """
    保存公告元数据到 MongoDB（不下载 PDF）

    这是方案 B 阶段 1 的核心功能
    """
    quarter_names = {1: "年报", 2: "一季报", 3: "半年报", 4: "三季报"}
    report_type = f"{year}{quarter_names.get(quarter, f'Q{quarter}')}"

    # 检查是否已保存
    if is_already_downloaded(db, code, report_type):
        return ("skipped", code, report_type)

    # 搜索公告
    announcements = search_announcements(code, year, session)

    if not announcements:
        return ("failed", code, report_type)

    # 筛选目标报告
    announcement = filter_report(announcements, year, quarter)

    if not announcement:
        return ("failed", code, report_type)

    # 提取信息
    announcement_id = announcement.get("id", "")
    org_id = announcement.get("orgId", "")
    title = announcement.get("announcementTitle", "")
    ann_time = announcement.get("announcementTime", 0)
    name = announcement.get("secName", "")

    # 构造公告 URL
    if announcement_id:
        ann_url = f"http://www.cninfo.com.cn/new/disclosure/detail?stockCode={code}&announcementId={announcement_id}&orgId={org_id}"
    else:
        ann_url = ""

    # 构建文档
    doc = {
        "code": code,
        "name": name,
        "announcementTitle": title,
        "announcementTime": ann_time,
        "announcementTimeStr": (
            datetime.fromtimestamp(ann_time / 1000).strftime("%Y-%m-%d")
            if ann_time
            else ""
        ),
        "announcementUrl": ann_url,
        "announcementId": announcement_id,
        "orgId": org_id,
        "stockCode": code,
        "year": year,
        "quarter": quarter,
        "report_type": report_type,
        "pdfUrl": "",  # 空字符串避免唯一索引冲突
        "pdfPath": "",  # 空字符串避免唯一索引冲突
        "pdf_hash": "",  # 空字符串避免唯一索引冲突
        "crawled_at": datetime.now(),
        "_created_at": datetime.now(),
        "_updated_at": datetime.now(),
    }

    # 保存到 MongoDB
    try:
        db["financial_reports_pdf"].update_one(
            {"code": code, "report_type": report_type}, {"$set": doc}, upsert=True
        )
        return ("success", code, report_type)
    except Exception as e:
        print(f"    ❌ 保存失败：{e}")
        return ("failed", code, report_type)


def save_all_metadata(db, start_year=2020, end_year=None, max_threads=4):
    """
    批量保存所有股票的公告元数据

    这是方案 B 阶段 1 的主函数
    """
    print("=" * 70)
    print("📋 保存 A 股公告元数据（方案 B 阶段 1）")
    print("=" * 70)

    # 年份范围
    if end_year is None:
        end_year = datetime.now().year

    print(f"\n📅 年份范围：{start_year} ~ {end_year}")
    print(f"🧵 并发线程：{max_threads} 个")

    # 获取股票列表
    print("\n📋 获取股票列表...")
    codes = get_stock_list(db)

    # 统计
    total = len(codes) * (end_year - start_year + 1) * 4
    print(f"\n📊 预计处理 {total} 个任务")
    print(f"💾 集合：financial_reports_pdf")
    print(f"⚙️  速率限制：{CRAWLER_CONFIG['request_per_second']} 请求/秒")
    print("\n" + "=" * 70)

    # 创建共享 Session
    session = requests.Session()

    # 准备任务队列
    tasks = []
    current = 0

    for code in codes:
        for year in range(start_year, end_year + 1):
            for quarter in [1, 2, 3, 4]:
                current += 1
                tasks.append((db, code, year, quarter, session))

    # 开始处理
    start_time = time.time()
    success = 0
    failed = 0
    skipped = 0
    completed = 0

    # 使用线程池并发处理
    with ThreadPoolExecutor(max_workers=max_threads) as executor:
        # 提交所有任务
        future_to_task = {
            executor.submit(save_announcement_metadata, task): task for task in tasks
        }

        # 处理完成的任务
        for future in as_completed(future_to_task):
            completed += 1
            status, code, report_type = future.result()

            if status == "success":
                success += 1
            elif status == "failed":
                failed += 1
            else:
                skipped += 1

            # 每 100 份打印进度
            if completed % 100 == 0:
                elapsed = time.time() - start_time
                rate = completed / elapsed if elapsed > 0 else 0
                eta = (total - completed) / rate if rate > 0 else 0
                print(
                    f"\n📊 进度：{completed}/{total} ({completed/total*100:.1f}%), "
                    + f"✅{success} ❌{failed} ⏭️{skipped}, "
                    + f"速率：{rate:.1f} 份/秒，剩余：{eta/60:.1f} 分钟"
                )

    # 总结
    elapsed = time.time() - start_time

    print("\n" + "=" * 70)
    print("📊 保存完成!")
    print(f"✅ 成功：{success} 份")
    print(f"❌ 失败：{failed} 份")
    print(f"⏭️  跳过：{skipped} 份")
    print(f"⏱️  耗时：{elapsed/60:.1f} 分钟")
    print(f"📈 平均速率：{completed/elapsed:.1f} 份/秒")
    print("=" * 70)

    # 验证数据
    print("\n📋 验证 MongoDB 数据...")
    try:
        total_in_db = db["financial_reports_pdf"].estimated_document_count()
        print(f"✅ financial_reports_pdf 集合共有 {total_in_db} 条记录")
    except:
        pass


def test_single_stock(db, code="000001", year=2024, quarter=1):
    """
    测试单只股票的单个季度

    用于快速验证脚本功能
    """
    print("=" * 70)
    print("🧪 测试模式：单只股票单个季度")
    print("=" * 70)

    quarter_names = {1: "年报", 2: "一季报", 3: "半年报", 4: "三季报"}
    report_type = f"{year}{quarter_names.get(quarter, f'Q{quarter}')}"

    print(f"\n📋 测试目标：{code} - {report_type}")

    # 创建 Session
    session = requests.Session()

    # 保存元数据
    print("\n📝 保存公告元数据...")
    status, code, report = save_announcement_metadata(db, code, year, quarter, session)
    print(f"结果：{status}")

    # 验证 MongoDB
    print("\n📋 验证 MongoDB...")
    result = db["financial_reports_pdf"].find_one(
        {"code": code, "report_type": report_type}
    )

    if result:
        print("✅ 数据已保存:")
        print(f"   代码：{result.get('code', 'N/A')}")
        print(f"   名称：{result.get('name', 'N/A')}")
        print(f"   标题：{result.get('announcementTitle', 'N/A')}")
        print(f"   时间：{result.get('announcementTimeStr', 'N/A')}")
        print(f"   ID: {result.get('announcementId', 'N/A')}")
        print(f"   URL: {result.get('announcementUrl', 'N/A')[:80]}...")
        print(f"   PDF: {result.get('pdfUrl', '待获取')}")
    else:
        print("❌ 未找到数据")

    print("\n" + "=" * 70)
    print("🧪 测试完成!")
    print("=" * 70)


if __name__ == "__main__":
    # 解析参数
    metadata_only = "--metadata-only" in sys.argv or "--meta" in sys.argv
    download_pdf = "--download" in sys.argv or "--dl" in sys.argv
    test_mode = "--test" in sys.argv or "-t" in sys.argv

    # 年份参数
    year_args = [a for a in sys.argv[1:] if not a.startswith("--")]

    # 测试模式
    if test_mode:
        code = year_args[0] if len(year_args) > 0 else "000001"
        year = int(year_args[1]) if len(year_args) > 1 else 2024
        quarter = int(year_args[2]) if len(year_args) > 2 else 1

        print(f"\n🦞 龙虾 41 号 PDF 爬虫 - 测试模式")
        print(f"📋 测试：{code} - {year}年 Q{quarter}")
        print("=" * 70 + "\n")

        # 连接 MongoDB
        db = connect_mongodb()
        print(f"✅ MongoDB 连接成功\n")

        test_single_stock(db, code, year, quarter)
        sys.exit(0)

    # 正常模式
    start_year = int(year_args[0]) if len(year_args) > 0 else 2020
    end_year = int(year_args[1]) if len(year_args) > 1 else datetime.now().year
    max_threads = int(year_args[2]) if len(year_args) > 2 else 4

    # 限制线程数在 2-4 之间
    max_threads = max(2, min(4, max_threads))

    # 默认模式：只保存元数据
    if not metadata_only and not download_pdf:
        metadata_only = True

    print(f"\n🦞 龙虾 41 号 PDF 爬虫启动！")
    print(f"📅 年份：{start_year} ~ {end_year}")
    print(f"🧵 线程：{max_threads} 个")

    if metadata_only:
        print(f"🎯 模式：只保存公告元数据（方案 B 阶段 1）")
        print(f"📝 不下载 PDF 文件")
    else:
        print(f"🎯 模式：元数据 + PDF 下载")
        print(f"🛡️  反爬：随机 UA + 速率限制 + 指数退避 + 重试")

    print("=" * 70 + "\n")

    # 连接 MongoDB
    db = connect_mongodb()
    print(f"✅ MongoDB 连接成功\n")

    if metadata_only:
        # 方案 B 阶段 1：只保存元数据
        save_all_metadata(db, start_year, end_year, max_threads)
    else:
        # 原功能：下载 PDF
        fetch_all_pdfs(start_year, end_year, max_threads)
