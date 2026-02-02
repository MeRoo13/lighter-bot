"""
Paradex Scalping Bot
استراتژی: اسکالپینگ با ترکیب ایندیکاتورهای تکنیکال
- حد سود: 0.5%
- حد ضرر: 0.5%
- تایم فریم: 1 دقیقه
- حداکثر 5 معامله همزمان
- حداکثر 10% سرمایه در هر معامله
"""

import asyncio
import time
import hmac
import hashlib
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass
import aiohttp
import pandas as pd
import numpy as np
from collections import deque

# تنظیمات لاگ
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('paradex_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class TradeConfig:
    """تنظیمات معاملاتی"""
    take_profit_percent: float = 0.5  # درصد سود
    stop_loss_percent: float = 0.5    # درصد ضرر
    max_position_size_percent: float = 10.0  # درصد از کل سرمایه
    max_concurrent_trades: int = 5    # حداکثر معاملات همزمان
    timeframe: str = "1m"             # تایم فریم
    
    # پارامترهای ایندیکاتورها
    rsi_period: int = 14
    rsi_oversold: int = 30
    rsi_overbought: int = 70
    
    ema_short: int = 9
    ema_long: int = 21
    
    bb_period: int = 20
    bb_std: float = 2.0
    
    volume_threshold: float = 1.5  # حجم باید 1.5 برابر میانگین باشه


@dataclass
class Position:
    """اطلاعات یک پوزیشن باز"""
    symbol: str
    side: str  # "BUY" or "SELL"
    entry_price: float
    quantity: float
    entry_time: datetime
    take_profit_price: float
    stop_loss_price: float
    order_id: str


class TechnicalIndicators:
    """محاسبه ایندیکاتورهای تکنیکال"""
    
    @staticmethod
    def calculate_rsi(prices: pd.Series, period: int = 14) -> float:
        """محاسبه RSI"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi.iloc[-1]
    
    @staticmethod
    def calculate_ema(prices: pd.Series, period: int) -> float:
        """محاسبه EMA"""
        return prices.ewm(span=period, adjust=False).mean().iloc[-1]
    
    @staticmethod
    def calculate_bollinger_bands(prices: pd.Series, period: int = 20, std: float = 2.0):
        """محاسبه باندهای بولینگر"""
        sma = prices.rolling(window=period).mean()
        rolling_std = prices.rolling(window=period).std()
        
        upper_band = sma + (rolling_std * std)
        lower_band = sma - (rolling_std * std)
        
        return {
            'upper': upper_band.iloc[-1],
            'middle': sma.iloc[-1],
            'lower': lower_band.iloc[-1]
        }
    
    @staticmethod
    def calculate_macd(prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
        """محاسبه MACD"""
        ema_fast = prices.ewm(span=fast, adjust=False).mean()
        ema_slow = prices.ewm(span=slow, adjust=False).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - signal_line
        
        return {
            'macd': macd_line.iloc[-1],
            'signal': signal_line.iloc[-1],
            'histogram': histogram.iloc[-1]
        }


class ParadexAPI:
    """کلاس برای ارتباط با API پارادکس"""
    
    def __init__(self, api_key: str, api_secret: str, testnet: bool = False):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = "https://api.testnet.paradex.trade/v1" if testnet else "https://api.prod.paradex.trade/v1"
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Rate limit tracking
        self.request_queue = deque(maxlen=600)  # برای ترکینگ درخواست‌ها
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def _generate_signature(self, timestamp: int, method: str, path: str, body: str = "") -> str:
        """تولید امضای درخواست"""
        message = f"{timestamp}{method}{path}{body}"
        signature = hmac.new(
            self.api_secret.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    async def _check_rate_limit(self):
        """بررسی محدودیت تعداد درخواست"""
        current_time = time.time()
        # حذف درخواست‌های قدیمی‌تر از 1 دقیقه
        while self.request_queue and current_time - self.request_queue[0] > 60:
            self.request_queue.popleft()
        
        # اگر به حد مجاز رسیدیم، صبر کن
        if len(self.request_queue) >= 500:  # کمتر از حد مجاز برای امنیت
            sleep_time = 60 - (current_time - self.request_queue[0])
            if sleep_time > 0:
                logger.warning(f"Rate limit reached. Sleeping for {sleep_time:.2f} seconds")
                await asyncio.sleep(sleep_time)
        
        self.request_queue.append(current_time)
    
    async def _request(self, method: str, endpoint: str, params: dict = None, data: dict = None) -> dict:
        """ارسال درخواست به API"""
        await self._check_rate_limit()
        
        url = f"{self.base_url}{endpoint}"
        timestamp = int(time.time() * 1000)
        
        body = json.dumps(data) if data else ""
        signature = self._generate_signature(timestamp, method, endpoint, body)
        
        headers = {
            "PARADEX-API-KEY": self.api_key,
            "PARADEX-SIGNATURE": signature,
            "PARADEX-TIMESTAMP": str(timestamp),
            "Content-Type": "application/json"
        }
        
        try:
            async with self.session.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=data
            ) as response:
                response.raise_for_status()
                return await response.json()
        except aiohttp.ClientError as e:
            logger.error(f"API request failed: {e}")
            raise
    
    async def get_account_info(self) -> dict:
        """دریافت اطلاعات حساب"""
        return await self._request("GET", "/account")
    
    async def get_market_data(self, symbol: str) -> dict:
        """دریافت اطلاعات بازار"""
        return await self._request("GET", f"/markets/{symbol}")
    
    async def get_orderbook(self, symbol: str) -> dict:
        """دریافت دفترچه سفارش"""
        return await self._request("GET", f"/markets/{symbol}/orderbook")
    
    async def get_klines(self, symbol: str, interval: str = "1m", limit: int = 100) -> List[dict]:
        """دریافت کندل‌ها"""
        params = {
            "interval": interval,
            "limit": limit
        }
        return await self._request("GET", f"/markets/{symbol}/klines", params=params)
    
    async def place_order(self, symbol: str, side: str, order_type: str, 
                         quantity: float, price: float = None) -> dict:
        """ثبت سفارش"""
        order_data = {
            "market": symbol,
            "side": side,
            "type": order_type,
            "size": str(quantity)
        }
        
        if price and order_type == "LIMIT":
            order_data["price"] = str(price)
        
        return await self._request("POST", "/orders", data=order_data)
    
    async def cancel_order(self, order_id: str) -> dict:
        """کنسل کردن سفارش"""
        return await self._request("DELETE", f"/orders/{order_id}")
    
    async def get_open_orders(self, symbol: str = None) -> List[dict]:
        """دریافت سفارش‌های باز"""
        params = {"market": symbol} if symbol else {}
        return await self._request("GET", "/orders", params=params)
    
    async def get_positions(self) -> List[dict]:
        """دریافت پوزیشن‌های باز"""
        account = await self.get_account_info()
        return account.get("positions", [])


class ScalpingBot:
    """ربات اسکالپینگ اصلی"""
    
    def __init__(self, api: ParadexAPI, config: TradeConfig, symbols: List[str]):
        self.api = api
        self.config = config
        self.symbols = symbols
        self.positions: Dict[str, Position] = {}
        self.price_history: Dict[str, deque] = {symbol: deque(maxlen=100) for symbol in symbols}
        self.volume_history: Dict[str, deque] = {symbol: deque(maxlen=100) for symbol in symbols}
        self.is_running = False
        
    async def get_available_balance(self) -> float:
        """دریافت موجودی قابل استفاده"""
        account = await self.api.get_account_info()
        # فرض می‌کنیم balance در USDC است
        return float(account.get("equity", 0))
    
    async def update_market_data(self, symbol: str):
        """به‌روزرسانی داده‌های بازار"""
        try:
            klines = await self.api.get_klines(symbol, interval=self.config.timeframe, limit=100)
            
            for kline in klines:
                close_price = float(kline['close'])
                volume = float(kline['volume'])
                
                self.price_history[symbol].append(close_price)
                self.volume_history[symbol].append(volume)
                
        except Exception as e:
            logger.error(f"Error updating market data for {symbol}: {e}")
    
    def analyze_market(self, symbol: str) -> Dict[str, any]:
        """تحلیل بازار با ترکیب ایندیکاتورها"""
        if len(self.price_history[symbol]) < 50:
            return {"signal": "NEUTRAL", "strength": 0}
        
        prices = pd.Series(list(self.price_history[symbol]))
        volumes = pd.Series(list(self.volume_history[symbol]))
        
        # محاسبه ایندیکاتورها
        rsi = TechnicalIndicators.calculate_rsi(prices, self.config.rsi_period)
        ema_short = TechnicalIndicators.calculate_ema(prices, self.config.ema_short)
        ema_long = TechnicalIndicators.calculate_ema(prices, self.config.ema_long)
        bb = TechnicalIndicators.calculate_bollinger_bands(prices, self.config.bb_period, self.config.bb_std)
        macd = TechnicalIndicators.calculate_macd(prices)
        
        current_price = prices.iloc[-1]
        avg_volume = volumes.mean()
        current_volume = volumes.iloc[-1]
        
        # محاسبه سیگنال
        buy_signals = 0
        sell_signals = 0
        
        # سیگنال RSI
        if rsi < self.config.rsi_oversold:
            buy_signals += 1
        elif rsi > self.config.rsi_overbought:
            sell_signals += 1
        
        # سیگنال EMA Crossover
        if ema_short > ema_long:
            buy_signals += 1
        else:
            sell_signals += 1
        
        # سیگنال Bollinger Bands
        if current_price < bb['lower']:
            buy_signals += 1
        elif current_price > bb['upper']:
            sell_signals += 1
        
        # سیگنال MACD
        if macd['histogram'] > 0:
            buy_signals += 1
        else:
            sell_signals += 1
        
        # بررسی حجم
        volume_spike = current_volume > (avg_volume * self.config.volume_threshold)
        
        # تصمیم‌گیری نهایی
        signal = "NEUTRAL"
        strength = 0
        
        if buy_signals >= 3 and volume_spike:
            signal = "BUY"
            strength = buy_signals / 4
        elif sell_signals >= 3 and volume_spike:
            signal = "SELL"
            strength = sell_signals / 4
        
        return {
            "signal": signal,
            "strength": strength,
            "rsi": rsi,
            "ema_short": ema_short,
            "ema_long": ema_long,
            "current_price": current_price,
            "bb": bb,
            "macd": macd,
            "volume_spike": volume_spike
        }
    
    async def open_position(self, symbol: str, side: str, analysis: dict):
        """باز کردن پوزیشن جدید"""
        try:
            # بررسی تعداد پوزیشن‌های باز
            if len(self.positions) >= self.config.max_concurrent_trades:
                logger.info(f"Maximum concurrent trades reached ({self.config.max_concurrent_trades})")
                return
            
            # محاسبه حجم معامله
            balance = await self.get_available_balance()
            position_size_usd = balance * (self.config.max_position_size_percent / 100)
            current_price = analysis['current_price']
            quantity = position_size_usd / current_price
            
            # محاسبه Take Profit و Stop Loss
            if side == "BUY":
                take_profit_price = current_price * (1 + self.config.take_profit_percent / 100)
                stop_loss_price = current_price * (1 - self.config.stop_loss_percent / 100)
            else:
                take_profit_price = current_price * (1 - self.config.take_profit_percent / 100)
                stop_loss_price = current_price * (1 + self.config.stop_loss_percent / 100)
            
            # ثبت سفارش
            order = await self.api.place_order(
                symbol=symbol,
                side=side,
                order_type="MARKET",
                quantity=quantity
            )
            
            # ذخیره پوزیشن
            position = Position(
                symbol=symbol,
                side=side,
                entry_price=current_price,
                quantity=quantity,
                entry_time=datetime.now(),
                take_profit_price=take_profit_price,
                stop_loss_price=stop_loss_price,
                order_id=order.get('id')
            )
            
            self.positions[symbol] = position
            
            logger.info(f"✅ Opened {side} position for {symbol}")
            logger.info(f"   Entry: ${current_price:.2f} | TP: ${take_profit_price:.2f} | SL: ${stop_loss_price:.2f}")
            logger.info(f"   Quantity: {quantity:.4f} | Value: ${position_size_usd:.2f}")
            
        except Exception as e:
            logger.error(f"Error opening position for {symbol}: {e}")
    
    async def check_and_close_position(self, symbol: str):
        """بررسی و بستن پوزیشن در صورت رسیدن به TP/SL"""
        if symbol not in self.positions:
            return
        
        position = self.positions[symbol]
        current_price = self.price_history[symbol][-1]
        
        should_close = False
        reason = ""
        
        # بررسی Take Profit
        if position.side == "BUY" and current_price >= position.take_profit_price:
            should_close = True
            reason = "Take Profit"
        elif position.side == "SELL" and current_price <= position.take_profit_price:
            should_close = True
            reason = "Take Profit"
        
        # بررسی Stop Loss
        if position.side == "BUY" and current_price <= position.stop_loss_price:
            should_close = True
            reason = "Stop Loss"
        elif position.side == "SELL" and current_price >= position.stop_loss_price:
            should_close = True
            reason = "Stop Loss"
        
        if should_close:
            await self.close_position(symbol, reason, current_price)
    
    async def close_position(self, symbol: str, reason: str, current_price: float):
        """بستن پوزیشن"""
        try:
            position = self.positions[symbol]
            
            # ثبت سفارش بستن
            close_side = "SELL" if position.side == "BUY" else "BUY"
            order = await self.api.place_order(
                symbol=symbol,
                side=close_side,
                order_type="MARKET",
                quantity=position.quantity
            )
            
            # محاسبه سود/ضرر
            if position.side == "BUY":
                pnl = (current_price - position.entry_price) * position.quantity
                pnl_percent = ((current_price - position.entry_price) / position.entry_price) * 100
            else:
                pnl = (position.entry_price - current_price) * position.quantity
                pnl_percent = ((position.entry_price - current_price) / position.entry_price) * 100
            
            # حذف پوزیشن
            del self.positions[symbol]
            
            logger.info(f"🔒 Closed position for {symbol} - {reason}")
            logger.info(f"   Entry: ${position.entry_price:.2f} | Exit: ${current_price:.2f}")
            logger.info(f"   PnL: ${pnl:.2f} ({pnl_percent:+.2f}%)")
            
        except Exception as e:
            logger.error(f"Error closing position for {symbol}: {e}")
    
    async def trading_loop(self):
        """حلقه اصلی معاملاتی"""
        logger.info("🚀 Starting Paradex Scalping Bot...")
        logger.info(f"Symbols: {', '.join(self.symbols)}")
        logger.info(f"Config: TP={self.config.take_profit_percent}%, SL={self.config.stop_loss_percent}%")
        
        self.is_running = True
        
        while self.is_running:
            try:
                for symbol in self.symbols:
                    # به‌روزرسانی داده‌های بازار
                    await self.update_market_data(symbol)
                    
                    # بررسی پوزیشن‌های باز
                    await self.check_and_close_position(symbol)
                    
                    # اگر پوزیشن باز نداریم، بررسی سیگنال جدید
                    if symbol not in self.positions:
                        analysis = self.analyze_market(symbol)
                        
                        if analysis['signal'] in ['BUY', 'SELL'] and analysis['strength'] >= 0.75:
                            logger.info(f"📊 Signal detected for {symbol}: {analysis['signal']} (strength: {analysis['strength']:.2f})")
                            await self.open_position(symbol, analysis['signal'], analysis)
                
                # صبر 60 ثانیه برای کندل بعدی (1 دقیقه)
                await asyncio.sleep(60)
                
            except Exception as e:
                logger.error(f"Error in trading loop: {e}")
                await asyncio.sleep(5)
    
    async def start(self):
        """شروع ربات"""
        await self.trading_loop()
    
    def stop(self):
        """توقف ربات"""
        logger.info("Stopping bot...")
        self.is_running = False


async def main():
    """تابع اصلی"""
    
    # ⚠️ تنظیمات API - این مقادیر را با اطلاعات واقعی خود جایگزین کنید
    API_KEY = "YOUR_API_KEY_HERE"
    API_SECRET = "YOUR_API_SECRET_HERE"
    USE_TESTNET = True  # True برای تستنت، False برای mainnet
    
    # سمبل‌های مورد نظر برای معامله
    SYMBOLS = ["BTC-USD-PERP", "ETH-USD-PERP"]
    
    # تنظیمات معاملاتی
    config = TradeConfig(
        take_profit_percent=0.5,
        stop_loss_percent=0.5,
        max_position_size_percent=10.0,
        max_concurrent_trades=5,
        timeframe="1m"
    )
    
    # راه‌اندازی ربات
    async with ParadexAPI(API_KEY, API_SECRET, testnet=USE_TESTNET) as api:
        bot = ScalpingBot(api, config, SYMBOLS)
        
        try:
            await bot.start()
        except KeyboardInterrupt:
            logger.info("Received stop signal")
            bot.stop()
        except Exception as e:
            logger.error(f"Fatal error: {e}")
            bot.stop()


if __name__ == "__main__":
    asyncio.run(main())
