#!/bin/bash

# اسکریپت نصب سریع Paradex Scalping Bot

echo "=============================================="
echo "🤖 Paradex Scalping Bot - نصب خودکار"
echo "=============================================="
echo ""

# بررسی Python
echo "🔍 بررسی نصب Python..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 نصب نشده است!"
    echo "لطفاً ابتدا Python 3.8 یا بالاتر را نصب کنید."
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo "✅ Python نسخه $PYTHON_VERSION یافت شد"
echo ""

# بررسی pip
echo "🔍 بررسی نصب pip..."
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 نصب نشده است!"
    exit 1
fi
echo "✅ pip3 یافت شد"
echo ""

# نصب وابستگی‌ها
echo "📦 نصب وابستگی‌ها..."
pip3 install aiohttp pandas numpy --break-system-packages

# بررسی نصب pandas-ta
echo ""
echo "📊 نصب کتابخانه ایندیکاتورهای تکنیکال..."
pip3 install pandas-ta --break-system-packages

if [ $? -ne 0 ]; then
    echo "⚠️  خطا در نصب pandas-ta. سعی می‌کنیم با ta-lib ادامه دهیم..."
    
    # تلاش برای نصب TA-Lib
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        echo "🐧 سیستم عامل Linux تشخیص داده شد"
        echo "نصب TA-Lib..."
        
        sudo apt-get update
        sudo apt-get install -y build-essential wget
        
        wget http://prdownloads.sourceforge.net/ta-lib/ta-lib-0.4.0-src.tar.gz
        tar -xzf ta-lib-0.4.0-src.tar.gz
        cd ta-lib/
        ./configure --prefix=/usr
        make
        sudo make install
        cd ..
        rm -rf ta-lib ta-lib-0.4.0-src.tar.gz
        
        pip3 install TA-Lib --break-system-packages
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        echo "🍎 سیستم عامل macOS تشخیص داده شد"
        echo "نصب TA-Lib با Homebrew..."
        
        if ! command -v brew &> /dev/null; then
            echo "❌ Homebrew نصب نشده است!"
            echo "لطفاً از https://brew.sh/ آن را نصب کنید"
            exit 1
        fi
        
        brew install ta-lib
        pip3 install TA-Lib --break-system-packages
    fi
fi

echo ""
echo "✅ نصب وابستگی‌ها کامل شد!"
echo ""

# ایجاد فایل config نمونه اگر وجود نداشته باشد
if [ ! -f "config.json" ]; then
    echo "📝 ایجاد فایل config.json نمونه..."
    cat > config.json << 'EOF'
{
  "api": {
    "api_key": "YOUR_API_KEY_HERE",
    "api_secret": "YOUR_API_SECRET_HERE",
    "testnet": true
  },
  "trading": {
    "symbols": ["BTC-USD-PERP", "ETH-USD-PERP"],
    "take_profit_percent": 0.5,
    "stop_loss_percent": 0.5,
    "max_position_size_percent": 10.0,
    "max_concurrent_trades": 5,
    "timeframe": "1m"
  },
  "indicators": {
    "rsi_period": 14,
    "rsi_oversold": 30,
    "rsi_overbought": 70,
    "ema_short": 9,
    "ema_long": 21,
    "bb_period": 20,
    "bb_std": 2.0,
    "volume_threshold": 1.5
  }
}
EOF
    echo "✅ فایل config.json ایجاد شد"
fi

# اجازه اجرا به فایل‌ها
chmod +x run_bot.py
chmod +x test_api.py

echo ""
echo "=============================================="
echo "✅ نصب با موفقیت کامل شد!"
echo "=============================================="
echo ""
echo "📋 مراحل بعدی:"
echo ""
echo "1. فایل config.json را ویرایش کنید و API Key خود را وارد کنید:"
echo "   nano config.json"
echo ""
echo "2. اتصال به API را تست کنید:"
echo "   python3 test_api.py"
echo ""
echo "3. ربات را اجرا کنید:"
echo "   python3 run_bot.py"
echo ""
echo "📖 برای اطلاعات بیشتر، فایل README.md را مطالعه کنید."
echo ""
