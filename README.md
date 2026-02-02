# 🤖 Paradex Scalping Bot

ربات اسکالپینگ حرفه‌ای برای پلتفرم Paradex با استراتژی ترکیبی ایندیکاتورهای تکنیکال

## ✨ ویژگی‌ها

- **استراتژی اسکالپینگ پیشرفته**: ترکیب RSI، EMA، Bollinger Bands، MACD و تحلیل حجم
- **مدیریت ریسک هوشمند**: Take Profit و Stop Loss خودکار
- **Rate Limit Management**: مدیریت هوشمند محدودیت درخواست‌های API
- **Multi-Symbol Trading**: معامله همزمان چندین جفت ارز
- **Position Management**: مدیریت خودکار پوزیشن‌ها
- **Logging کامل**: ثبت تمام فعالیت‌ها و معاملات

## 📋 پیش‌نیازها

### 1. نصب Python
```bash
python --version  # حداقل Python 3.8+
```

### 2. نصب وابستگی‌ها
```bash
pip install -r requirements.txt --break-system-packages
```

اگر با مشکل نصب TA-Lib مواجه شدید:
```bash
# Ubuntu/Debian
sudo apt-get install build-essential
wget http://prdownloads.sourceforge.net/ta-lib/ta-lib-0.4.0-src.tar.gz
tar -xzf ta-lib-0.4.0-src.tar.gz
cd ta-lib/
./configure --prefix=/usr
make
sudo make install

# یا استفاده از pandas-ta به جای ta-lib
pip install pandas-ta --break-system-packages
```

## 🔧 تنظیمات

### 1. دریافت API Key از Paradex
1. وارد حساب Paradex خود شوید
2. به بخش API Management بروید
3. یک API Key جدید بسازید
4. API Key و Secret را کپی کنید

### 2. تنظیم فایل config.json
فایل `config.json` را ویرایش کنید و اطلاعات API را وارد کنید:

```json
{
  "api": {
    "api_key": "your_actual_api_key",
    "api_secret": "your_actual_api_secret",
    "testnet": true
  }
}
```

⚠️ **هشدار امنیتی**: 
- API Key و Secret خود را هرگز در گیت یا جای عمومی قرار ندهید
- برای تست اولیه حتماً از testnet استفاده کنید

### 3. سفارشی‌سازی استراتژی
می‌توانید پارامترهای زیر را در `config.json` تنظیم کنید:

```json
{
  "trading": {
    "symbols": ["BTC-USD-PERP", "ETH-USD-PERP"],
    "take_profit_percent": 0.5,
    "stop_loss_percent": 0.5,
    "max_position_size_percent": 10.0,
    "max_concurrent_trades": 5
  },
  "indicators": {
    "rsi_period": 14,
    "rsi_oversold": 30,
    "rsi_overbought": 70,
    "ema_short": 9,
    "ema_long": 21
  }
}
```

## 🚀 راه‌اندازی

### روش 1: اجرای مستقیم
```bash
python paradex_scalping_bot.py
```

### روش 2: اجرای با config file
```python
# در فایل اصلی، config را از فایل بخوانید
import json

with open('config.json', 'r') as f:
    config_data = json.load(f)
```

### روش 3: اجرای در پس‌زمینه (Linux/Mac)
```bash
nohup python paradex_scalping_bot.py > bot.log 2>&1 &
```

### روش 4: استفاده از Screen/Tmux
```bash
screen -S paradex_bot
python paradex_scalping_bot.py
# Ctrl+A, D برای detach
# screen -r paradex_bot برای بازگشت
```

## 📊 نحوه کار ربات

### 1. جمع‌آوری داده
- هر 60 ثانیه (1 دقیقه) داده‌های جدید دریافت می‌شود
- 100 کندل آخر برای تحلیل نگه‌داری می‌شود

### 2. تحلیل تکنیکال
ربات از 4 ایندیکاتور استفاده می‌کند:

**RSI (Relative Strength Index)**
- < 30: سیگنال خرید (Oversold)
- > 70: سیگنال فروش (Overbought)

**EMA Crossover**
- EMA کوتاه > EMA بلند: سیگنال خرید
- EMA کوتاه < EMA بلند: سیگنال فروش

**Bollinger Bands**
- قیمت < باند پایین: سیگنال خرید
- قیمت > باند بالا: سیگنال فروش

**MACD**
- Histogram مثبت: سیگنال خرید
- Histogram منفی: سیگنال فروش

### 3. تصمیم‌گیری
- حداقل 3 از 4 ایندیکاتور باید هم‌جهت باشند
- حجم معاملات باید بالای میانگین باشد (1.5x)
- قدرت سیگنال حداقل 75% باشد

### 4. مدیریت پوزیشن
**باز کردن معامله:**
- حداکثر 10% سرمایه در هر معامله
- حداکثر 5 معامله همزمان

**بستن معامله:**
- Take Profit: +0.5%
- Stop Loss: -0.5%
- بررسی هر 60 ثانیه

## 📈 مثال خروجی

```
2024-02-02 10:30:15 - INFO - 🚀 Starting Paradex Scalping Bot...
2024-02-02 10:30:15 - INFO - Symbols: BTC-USD-PERP, ETH-USD-PERP
2024-02-02 10:30:15 - INFO - Config: TP=0.5%, SL=0.5%

2024-02-02 10:31:20 - INFO - 📊 Signal detected for BTC-USD-PERP: BUY (strength: 0.85)
2024-02-02 10:31:21 - INFO - ✅ Opened BUY position for BTC-USD-PERP
2024-02-02 10:31:21 - INFO -    Entry: $43250.50 | TP: $43466.75 | SL: $43034.25
2024-02-02 10:31:21 - INFO -    Quantity: 0.0231 | Value: $1000.00

2024-02-02 10:35:45 - INFO - 🔒 Closed position for BTC-USD-PERP - Take Profit
2024-02-02 10:35:45 - INFO -    Entry: $43250.50 | Exit: $43470.00
2024-02-02 10:35:45 - INFO -    PnL: $5.07 (+0.51%)
```

## ⚠️ هشدارهای مهم

### امنیت
- **هرگز** API Key خود را به اشتراک نگذارید
- از IP Whitelist در تنظیمات Paradex استفاده کنید
- API Key را با دسترسی محدود (فقط Trade) بسازید

### ریسک
- ⚠️ این ربات برای اسکالپینگ طراحی شده و ریسک دارد
- همیشه ابتدا در Testnet تست کنید
- با سرمایه کوچک شروع کنید
- هرگز بیشتر از آنچه می‌توانید از دست بدهید سرمایه‌گذاری نکنید

### Rate Limits
- ربات به صورت خودکار Rate Limit های Paradex را مدیریت می‌کند
- Public endpoints: 1500 req/min
- Private endpoints: 800 req/sec یا 17250 req/min
- توصیه: در تستنت محدودیت‌ها را بررسی کنید

## 🔍 مانیتورینگ و عیب‌یابی

### مشاهده لاگ‌ها
```bash
tail -f paradex_bot.log
```

### بررسی وضعیت ربات
لاگ‌ها شامل اطلاعات زیر هستند:
- سیگنال‌های تشخیص داده شده
- معاملات باز شده
- معاملات بسته شده
- سود/ضرر هر معامله
- خطاها و هشدارها

### مشکلات رایج

**خطای Authentication:**
```
API request failed: 401 Unauthorized
```
✅ راه حل: API Key و Secret را بررسی کنید

**خطای Rate Limit:**
```
Rate limit reached. Sleeping for X seconds
```
✅ راه حل: ربات خودکار منتظر می‌ماند

**خطای Insufficient Balance:**
```
Error opening position: Insufficient balance
```
✅ راه حل: موجودی حساب را بررسی کنید

## 📚 توسعه بیشتر

### افزودن ایندیکاتور جدید
```python
# در کلاس TechnicalIndicators
@staticmethod
def calculate_stochastic(prices: pd.Series, period: int = 14):
    # پیاده‌سازی Stochastic Oscillator
    pass
```

### افزودن استراتژی جدید
```python
# در متد analyze_market
# اضافه کردن شرایط جدید
if stochastic < 20:
    buy_signals += 1
```

### تنظیم Trailing Stop
```python
# فعال‌سازی در config.json
"trailing_stop_enabled": true,
"trailing_stop_percent": 0.3
```

## 📞 پشتیبانی

- مستندات Paradex: https://docs.paradex.trade
- گیتهاب Paradex: https://github.com/tradeparadex
- دیسکورد: https://discord.gg/paradex

## 📝 لایسنس

این پروژه تحت لایسنس MIT منتشر شده است.

## ⚖️ سلب مسئولیت

این ربات صرفاً برای اهداف آموزشی ارائه شده است. استفاده از آن به مسئولیت خود شماست. سازندگان این ربات هیچ مسئولیتی در قبال ضرر و زیان احتمالی ندارند. همیشه تحقیقات خود را انجام دهید و از سرمایه‌ای استفاده کنید که از دست دادن آن برایتان قابل تحمل است.

---

**ساخته شده با ❤️ برای Paradex Traders**
