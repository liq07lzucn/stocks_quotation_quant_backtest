#!/bin/bash
# 股票量化交易系统 - 依赖安装脚本

echo "=========================================="
echo "🚀 股票量化系统 - 依赖安装"
echo "=========================================="

# 检测环境
if command -v conda &> /dev/null; then
    echo "✅ 检测到 Conda"
    
    # 检查 myenv 环境
    if conda env list | grep -q "myenv"; then
        echo "✅ myenv 环境已存在"
        echo "📦 使用 myenv 环境安装依赖..."
        
        # 激活环境并安装
        source $(conda info --base)/etc/profile.d/conda.sh
        conda activate myenv
        
        # 安装 requirements.txt
        if [ -f "requirements.txt" ]; then
            pip install -r requirements.txt
            echo "✅ Conda 环境依赖安装完成"
        else
            echo "❌ requirements.txt 不存在"
            exit 1
        fi
        
        conda deactivate
    else
        echo "⚠️  myenv 环境不存在"
        echo "创建新环境？(y/n): "
        read answer
        if [ "$answer" = "y" ]; then
            conda create -n myenv python=3.13 -y
            conda activate myenv
            pip install -r requirements.txt
            echo "✅ 新环境创建并安装完成"
        fi
    fi
    
elif command -v python3 &> /dev/null; then
    echo "⚠️  未检测到 Conda，使用系统 Python"
    
    # 创建虚拟环境
    if [ ! -d "venv" ]; then
        echo "📦 创建虚拟环境..."
        python3 -m venv venv
    fi
    
    # 激活虚拟环境
    source venv/bin/activate
    
    # 安装依赖
    if [ -f "requirements.txt" ]; then
        echo "📦 安装依赖..."
        pip install -r requirements.txt
        echo "✅ 虚拟环境依赖安装完成"
    else
        echo "❌ requirements.txt 不存在"
        exit 1
    fi
    
    deactivate
else
    echo "❌ 未检测到 Python 环境"
    exit 1
fi

echo ""
echo "=========================================="
echo "✅ 安装完成！"
echo "=========================================="
echo ""
echo "使用方法:"
echo "  Conda:  conda activate myenv && python3 scripts/fetch_baostock_data.py"
echo "  Venv:   source venv/bin/activate && python3 scripts/fetch_baostock_data.py"
echo ""
