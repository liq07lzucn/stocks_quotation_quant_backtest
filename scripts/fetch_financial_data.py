#!/home/qiangge/.conda/envs/myenv/bin/python3
"""
获取 A 股财报数据（财务指标 + PDF 下载）
支持断点续传
"""

import sys
import os
import time
import random
from datetime import datetime
from pymongo import MongoClient
import baostock as bs
import hashlib

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# MongoDB 配置
MONGO_CONFIG = {
    "host": os.getenv("MONGO_HOST", "localhost"),
    "port": int(os.getenv("MONGO_PORT", "27017")),
    "username": os.getenv("MONGO_USERNAME", "mongo_ptdYMX"),
    "password": os.getenv("MONGO_PASSWORD", "mongo_ps83jE"),
    "database": os.getenv("MONGO_DATABASE", "db_stocks")
}

# PDF 存储路径
PDF_STORAGE_PATH = os.getenv("PDF_STORAGE_PATH", "/data/financial_reports")

def connect_mongodb():
    """连接 MongoDB"""
    uri = f"mongodb://{MONGO_CONFIG['username']}:{MONGO_CONFIG['password']}@{MONGO_CONFIG['host']}:{MONGO_CONFIG['port']}/"
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = client[MONGO_CONFIG['database']]
    return db

def get_stock_list(db):
    """从 MongoDB 获取股票列表"""
    codes = db['co_stocks'].distinct('code')
    print(f"✅ 获取到 {len(codes)} 只股票")
    return codes

def fetch_financial_indicators(code, year, quarter, retry_count=0):
    """
    获取单只股票的财务指标（支持指数退避重试）
    
    Args:
        code: 股票代码（不含市场前缀）
        year: 年份
        quarter: 季度 (1,2,3,4)
        retry_count: 当前重试次数
    
    Returns:
        dict: 财务指标数据
    """
    bs_code = f"sh.{code}" if code.startswith('6') or code.startswith('9') else f"sz.{code}"
    
    max_retries = 5
    base_delay = 2
    
    indicators = {
        'code': code,
        'year': year,
        'quarter': quarter,
        'report_type': f"{year}Q{quarter}",
    }
    
    try:
        # 1. 盈利能力
        rs = bs.query_profit_data(bs_code, year, quarter)
        if rs.error_code == '0' and rs.next():
            row = rs.get_row_data()
            fields = rs.fields
            for i, field in enumerate(fields):
                if i < len(row) and row[i]:
                    try:
                        indicators[field] = float(row[i]) if '.' in row[i] else row[i]
                    except:
                        indicators[field] = row[i]
        
        # 2. 营运能力
        rs = bs.query_operation_data(bs_code, year, quarter)
        if rs.error_code == '0' and rs.next():
            row = rs.get_row_data()
            fields = rs.fields
            for i, field in enumerate(fields):
                if i < len(row) and row[i]:
                    try:
                        indicators[f"op_{field}"] = float(row[i]) if '.' in row[i] else row[i]
                    except:
                        indicators[f"op_{field}"] = row[i]
        
        # 3. 成长能力
        rs = bs.query_growth_data(bs_code, year, quarter)
        if rs.error_code == '0' and rs.next():
            row = rs.get_row_data()
            fields = rs.fields
            for i, field in enumerate(fields):
                if i < len(row) and row[i]:
                    try:
                        indicators[f"growth_{field}"] = float(row[i]) if '.' in row[i] else row[i]
                    except:
                        indicators[f"growth_{field}"] = row[i]
        
        # 4. 偿债能力
        rs = bs.query_balance_data(bs_code, year, quarter)
        if rs.error_code == '0' and rs.next():
            row = rs.get_row_data()
            fields = rs.fields
            for i, field in enumerate(fields):
                if i < len(row) and row[i]:
                    try:
                        indicators[f"balance_{field}"] = float(row[i]) if '.' in row[i] else row[i]
                    except:
                        indicators[f"balance_{field}"] = row[i]
        
        indicators['_created_at'] = datetime.utcnow()
        return indicators
    
    except Exception as e:
        # 指数退避重试
        if retry_count < max_retries:
            delay = base_delay * (2 ** retry_count) + random.uniform(0, 1)
            print(f"    ⚠️  重试 {retry_count+1}/{max_retries}: {e} (等待{delay:.1f}秒)")
            time.sleep(delay)
            return fetch_financial_indicators(code, year, quarter, retry_count + 1)
        else:
            print(f"    ❌ 获取失败（重试{max_retries}次）: {e}")
            return None

def download_pdf(code, year, quarter, pdf_url=None):
    """
    下载财报 PDF（暂未实现，需要巨潮资讯网接口）
    
    巨潮资讯网示例：
    http://www.cninfo.com.cn/new/commonUrl?url=disclosure/list/notice
    
    目前返回 None，后续实现
    """
    # TODO: 实现巨潮资讯网 PDF 下载
    # 需要：
    # 1. 模拟登录
    # 2. 搜索公告
    # 3. 下载 PDF
    return None

def fetch_all_financial_data(start_year=2020, end_year=None):
    """
    获取全市场财务数据
    
    Args:
        start_year: 开始年份
        end_year: 结束年份（默认今年）
    """
    print("=" * 70)
    print("🚀 获取 A 股财报数据")
    print("=" * 70)
    
    # 连接 MongoDB
    db = connect_mongodb()
    print(f"\n✅ MongoDB 连接成功")
    
    # 年份范围
    if end_year is None:
        end_year = datetime.now().year
    
    print(f"\n📅 年份范围：{start_year} ~ {end_year}")
    
    # 获取股票列表
    print("\n📋 获取股票列表...")
    codes = get_stock_list(db)
    
    # 登录 Baostock
    print("\n📋 登录 Baostock...")
    bs.login()
    print("✅ 登录成功")
    
    # 获取已有数据
    col = db['financial_indicators']
    existing_count = col.count_documents({})
    print(f"\n📊 当前已有 {existing_count} 条财务数据")
    
    # 获取数据
    total_inserted = 0
    success_count = 0
    error_count = 0
    
    for i, code in enumerate(codes, 1):
        print(f"\n[{i:4d}/{len(codes)}] {code}")
        
        # 检查是否已有数据
        existing = col.count_documents({"code": code})
        if existing >= (end_year - start_year + 1) * 4:
            print(f"  ⏭️  数据已完整，跳过")
            success_count += 1
            continue
        
        # 获取各年度季度数据
        for year in range(start_year, end_year + 1):
            for quarter in [1, 2, 3, 4]:
                # 检查是否已有
                exists = col.count_documents({
                    "code": code,
                    "year": year,
                    "quarter": quarter
                })
                
                if exists > 0:
                    continue
                
                # 获取财务指标
                indicators = fetch_financial_indicators(code, year, quarter)
                
                if not indicators:
                    error_count += 1
                    continue
                
                # 插入数据库
                try:
                    col.update_one(
                        {"code": code, "year": year, "quarter": quarter},
                        {"$set": indicators},
                        upsert=True
                    )
                    print(f"  ✅ {year}Q{quarter}: 已插入")
                    total_inserted += 1
                except Exception as e:
                    print(f"  ❌ {year}Q{quarter}: 插入失败 - {e}")
                    error_count += 1
        
        success_count += 1
        
        # 每 100 只股票显示进度
        if i % 100 == 0:
            print(f"\n📊 进度：{i}/{len(codes)}，已插入 {total_inserted} 条记录")
        
        # 稳定下载：每只股票后延时 2 秒（避免 API 限流）
        time.sleep(2)
    
    # 登出
    bs.logout()
    
    print("\n" + "=" * 70)
    print(f"🎉 完成！")
    print(f"   成功：{success_count} 只")
    print(f"   失败：{error_count} 只")
    print(f"   新增：{total_inserted} 条记录")
    print("=" * 70)
    
    # 最终统计
    print("\n📊 最终数据状态:")
    total_count = col.count_documents({})
    code_count = len(col.distinct('code'))
    year_range = col.distinct('year')
    print(f"  总记录数：{total_count:,}")
    print(f"  股票数：{code_count}")
    print(f"  年份范围：{min(year_range) if year_range else 'N/A'} ~ {max(year_range) if year_range else 'N/A'}")

if __name__ == "__main__":
    start_year = int(sys.argv[1]) if len(sys.argv) > 1 else 2020
    end_year = int(sys.argv[2]) if len(sys.argv) > 2 else None
    
    print(f"\n⚠️  获取全市场财务数据需要较长时间")
    print(f"   年份范围：{start_year} ~ {end_year or '今年'}")
    print(f"   预计时间：约 30-60 分钟\n")
    
    fetch_all_financial_data(start_year=start_year, end_year=end_year)
