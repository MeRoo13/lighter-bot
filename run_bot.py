#!/usr/bin/env python3
"""
راه‌انداز ساده برای ربات اسکالپینگ Paradex
این اسکریپت config.json را می‌خواند و ربات را اجرا می‌کند
"""

import asyncio
import json
import sys
from pathlib import Path

# import کردن ربات اصلی
from paradex_scalping_bot import ParadexAPI, ScalpingBot, TradeConfig


def load_config(config_path: str = "config.json") -> dict:
    """خواندن فایل تنظیمات"""
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"❌ فایل {config_path} پیدا نشد!")
        print("لطفاً ابتدا فایل config.json را ایجاد و تنظیم کنید.")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ خطا در خواندن فایل JSON: {e}")
        sys.exit(1)


def validate_config(config: dict) -> bool:
    """اعتبارسنجی تنظیمات"""
    required_fields = {
        'api': ['api_key', 'api_secret'],
        'trading': ['symbols', 'take_profit_percent', 'stop_loss_percent']
    }
    
    for section, fields in required_fields.items():
        if section not in config:
            print(f"❌ بخش '{section}' در config.json یافت نشد!")
            return False
        
        for field in fields:
            if field not in config[section]:
                print(f"❌ فیلد '{field}' در بخش '{section}' یافت نشد!")
                return False
    
    # بررسی API Key
    if config['api']['api_key'] == "YOUR_API_KEY_HERE":
        print("❌ لطفاً API Key واقعی خود را در config.json وارد کنید!")
        return False
    
    if config['api']['api_secret'] == "YOUR_API_SECRET_HERE":
        print("❌ لطفاً API Secret واقعی خود را در config.json وارد کنید!")
        return False
    
    return True


async def main():
    """تابع اصلی"""
    print("=" * 60)
    print("🤖 Paradex Scalping Bot - راه‌انداز")
    print("=" * 60)
    
    # خواندن تنظیمات
    print("\n📂 در حال خواندن تنظیمات...")
    config = load_config()
    
    # اعتبارسنجی
    print("✅ در حال اعتبارسنجی تنظیمات...")
    if not validate_config(config):
        sys.exit(1)
    
    # نمایش اطلاعات
    print("\n📊 تنظیمات ربات:")
    print(f"   🌐 محیط: {'Testnet' if config['api'].get('testnet', True) else 'Production'}")
    print(f"   💱 جفت ارزها: {', '.join(config['trading']['symbols'])}")
    print(f"   📈 Take Profit: {config['trading']['take_profit_percent']}%")
    print(f"   📉 Stop Loss: {config['trading']['stop_loss_percent']}%")
    print(f"   💰 حداکثر سایز پوزیشن: {config['trading']['max_position_size_percent']}%")
    print(f"   🔢 حداکثر معاملات همزمان: {config['trading']['max_concurrent_trades']}")
    print(f"   ⏱️  تایم فریم: {config['trading']['timeframe']}")
    
    # تأیید کاربر
    if config['api'].get('testnet', True):
        print("\n⚠️  شما در حال استفاده از Testnet هستید.")
    else:
        print("\n⚠️  هشدار: شما در حال استفاده از Production (Real Money) هستید!")
        response = input("آیا مطمئن هستید که می‌خواهید ادامه دهید؟ (yes/no): ")
        if response.lower() != 'yes':
            print("عملیات لغو شد.")
            sys.exit(0)
    
    # ساخت TradeConfig
    trade_config = TradeConfig(
        take_profit_percent=config['trading']['take_profit_percent'],
        stop_loss_percent=config['trading']['stop_loss_percent'],
        max_position_size_percent=config['trading']['max_position_size_percent'],
        max_concurrent_trades=config['trading']['max_concurrent_trades'],
        timeframe=config['trading']['timeframe']
    )
    
    # اگر indicators در config موجود باشد
    if 'indicators' in config:
        ind = config['indicators']
        trade_config.rsi_period = ind.get('rsi_period', 14)
        trade_config.rsi_oversold = ind.get('rsi_oversold', 30)
        trade_config.rsi_overbought = ind.get('rsi_overbought', 70)
        trade_config.ema_short = ind.get('ema_short', 9)
        trade_config.ema_long = ind.get('ema_long', 21)
        trade_config.bb_period = ind.get('bb_period', 20)
        trade_config.bb_std = ind.get('bb_std', 2.0)
        trade_config.volume_threshold = ind.get('volume_threshold', 1.5)
    
    # راه‌اندازی ربات
    print("\n🚀 در حال راه‌اندازی ربات...")
    print("برای توقف ربات، Ctrl+C را فشار دهید.\n")
    
    async with ParadexAPI(
        api_key=config['api']['api_key'],
        api_secret=config['api']['api_secret'],
        testnet=config['api'].get('testnet', True)
    ) as api:
        bot = ScalpingBot(api, trade_config, config['trading']['symbols'])
        
        try:
            await bot.start()
        except KeyboardInterrupt:
            print("\n\n⏹️  سیگنال توقف دریافت شد...")
            bot.stop()
            print("✅ ربات با موفقیت متوقف شد.")
        except Exception as e:
            print(f"\n❌ خطای جدی: {e}")
            bot.stop()
            sys.exit(1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"\n❌ خطا در اجرای ربات: {e}")
        sys.exit(1)
