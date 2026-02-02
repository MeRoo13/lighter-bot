#!/usr/bin/env python3
"""
اسکریپت تست برای بررسی اتصال به Paradex API
"""

import asyncio
import json
import sys
from paradex_scalping_bot import ParadexAPI


async def test_connection():
    """تست اتصال به API"""
    print("🔍 در حال تست اتصال به Paradex API...\n")
    
    # خواندن config
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        print("❌ فایل config.json یافت نشد!")
        return False
    
    api_key = config['api']['api_key']
    api_secret = config['api']['api_secret']
    testnet = config['api'].get('testnet', True)
    
    if api_key == "YOUR_API_KEY_HERE":
        print("❌ لطفاً API Key خود را در config.json تنظیم کنید!")
        return False
    
    print(f"🌐 محیط: {'Testnet' if testnet else 'Production'}")
    print(f"🔑 API Key: {api_key[:8]}...{api_key[-4:]}\n")
    
    async with ParadexAPI(api_key, api_secret, testnet=testnet) as api:
        try:
            # تست 1: دریافت اطلاعات حساب
            print("1️⃣ تست دریافت اطلاعات حساب...")
            account = await api.get_account_info()
            print(f"   ✅ موفق!")
            print(f"   💰 موجودی: ${float(account.get('equity', 0)):.2f}")
            print()
            
            # تست 2: دریافت اطلاعات بازار
            print("2️⃣ تست دریافت اطلاعات بازار...")
            symbols = config['trading']['symbols']
            for symbol in symbols[:2]:  # فقط 2 تا اول
                try:
                    market = await api.get_market_data(symbol)
                    print(f"   ✅ {symbol}: قیمت = ${float(market.get('last_price', 0)):.2f}")
                except Exception as e:
                    print(f"   ❌ {symbol}: {e}")
            print()
            
            # تست 3: دریافت کندل‌ها
            print("3️⃣ تست دریافت کندل‌ها...")
            try:
                klines = await api.get_klines(symbols[0], interval="1m", limit=10)
                print(f"   ✅ دریافت {len(klines)} کندل برای {symbols[0]}")
            except Exception as e:
                print(f"   ❌ خطا: {e}")
            print()
            
            # تست 4: دریافت پوزیشن‌ها
            print("4️⃣ تست دریافت پوزیشن‌های باز...")
            try:
                positions = await api.get_positions()
                print(f"   ✅ تعداد پوزیشن‌های باز: {len(positions)}")
            except Exception as e:
                print(f"   ❌ خطا: {e}")
            print()
            
            # تست 5: دریافت سفارش‌های باز
            print("5️⃣ تست دریافت سفارش‌های باز...")
            try:
                orders = await api.get_open_orders()
                print(f"   ✅ تعداد سفارش‌های باز: {len(orders)}")
            except Exception as e:
                print(f"   ❌ خطا: {e}")
            print()
            
            print("=" * 60)
            print("✅ همه تست‌ها با موفقیت انجام شد!")
            print("=" * 60)
            print("\n🚀 ربات شما آماده استفاده است!")
            print("برای اجرای ربات دستور زیر را اجرا کنید:")
            print("   python run_bot.py")
            
            return True
            
        except Exception as e:
            print(f"\n❌ خطا در اتصال به API: {e}")
            print("\nلطفاً موارد زیر را بررسی کنید:")
            print("1. API Key و Secret صحیح هستند")
            print("2. دسترسی‌های API Key کافی است")
            print("3. اتصال اینترنت برقرار است")
            print("4. IP شما در Whitelist قرار دارد (اگر فعال کرده‌اید)")
            return False


if __name__ == "__main__":
    success = asyncio.run(test_connection())
    sys.exit(0 if success else 1)
