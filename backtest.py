#!/usr/bin/env python3
"""
Backtesting Module - تست استراتژی روی داده‌های تاریخی
"""

import asyncio
import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict
import logging
from dataclasses import dataclass, asdict

from paradex_scalping_bot import (
    TechnicalIndicators,
    TradeConfig,
    ParadexAPI
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class BacktestResult:
    """نتایج بک‌تست"""
    total_trades: int
    winning_trades: int
    losing_trades: int
    total_profit: float
    total_loss: float
    net_profit: float
    win_rate: float
    profit_factor: float
    max_drawdown: float
    sharpe_ratio: float
    avg_profit_per_trade: float
    avg_loss_per_trade: float
    largest_win: float
    largest_loss: float
    trades: List[Dict]


class Backtester:
    """کلاس بک‌تست"""
    
    def __init__(self, config: TradeConfig, initial_balance: float = 10000):
        self.config = config
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.trades: List[Dict] = []
        self.equity_curve: List[float] = [initial_balance]
        
    def fetch_historical_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        دریافت داده‌های تاریخی
        در حالت واقعی باید از API دریافت شود
        """
        # این یک نمونه است - در واقعیت باید از API بخوانید
        logger.info(f"Fetching historical data for {symbol} from {start_date} to {end_date}")
        
        # شبیه‌سازی داده (در پروژه واقعی از API استفاده کنید)
        dates = pd.date_range(start=start_date, end=end_date, freq='1min')
        n = len(dates)
        
        # تولید داده تصادفی برای نمونه
        np.random.seed(42)
        base_price = 40000 if 'BTC' in symbol else 2500
        
        df = pd.DataFrame({
            'timestamp': dates,
            'open': base_price + np.random.randn(n).cumsum() * 50,
            'high': base_price + np.random.randn(n).cumsum() * 50 + 10,
            'low': base_price + np.random.randn(n).cumsum() * 50 - 10,
            'close': base_price + np.random.randn(n).cumsum() * 50,
            'volume': np.random.randint(100, 1000, n)
        })
        
        return df
    
    def analyze_candle(self, df: pd.DataFrame, index: int) -> Dict:
        """تحلیل یک کندل"""
        # گرفتن داده‌های قبلی برای محاسبه ایندیکاتورها
        lookback = min(100, index + 1)
        prices = df['close'].iloc[max(0, index - lookback):index + 1]
        volumes = df['volume'].iloc[max(0, index - lookback):index + 1]
        
        if len(prices) < 50:
            return {"signal": "NEUTRAL", "strength": 0}
        
        # محاسبه ایندیکاتورها
        rsi = TechnicalIndicators.calculate_rsi(prices, self.config.rsi_period)
        ema_short = TechnicalIndicators.calculate_ema(prices, self.config.ema_short)
        ema_long = TechnicalIndicators.calculate_ema(prices, self.config.ema_long)
        bb = TechnicalIndicators.calculate_bollinger_bands(prices, self.config.bb_period, self.config.bb_std)
        macd = TechnicalIndicators.calculate_macd(prices)
        
        current_price = prices.iloc[-1]
        avg_volume = volumes.mean()
        current_volume = volumes.iloc[-1]
        
        # سیگنال‌ها
        buy_signals = 0
        sell_signals = 0
        
        if rsi < self.config.rsi_oversold:
            buy_signals += 1
        elif rsi > self.config.rsi_overbought:
            sell_signals += 1
        
        if ema_short > ema_long:
            buy_signals += 1
        else:
            sell_signals += 1
        
        if current_price < bb['lower']:
            buy_signals += 1
        elif current_price > bb['upper']:
            sell_signals += 1
        
        if macd['histogram'] > 0:
            buy_signals += 1
        else:
            sell_signals += 1
        
        volume_spike = current_volume > (avg_volume * self.config.volume_threshold)
        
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
            "price": current_price,
            "rsi": rsi
        }
    
    def execute_trade(self, entry_price: float, side: str, timestamp: datetime) -> Dict:
        """اجرای یک معامله"""
        # محاسبه حجم
        position_size = self.balance * (self.config.max_position_size_percent / 100)
        quantity = position_size / entry_price
        
        # محاسبه TP و SL
        if side == "BUY":
            take_profit = entry_price * (1 + self.config.take_profit_percent / 100)
            stop_loss = entry_price * (1 - self.config.stop_loss_percent / 100)
        else:
            take_profit = entry_price * (1 - self.config.take_profit_percent / 100)
            stop_loss = entry_price * (1 + self.config.stop_loss_percent / 100)
        
        return {
            'entry_time': timestamp,
            'entry_price': entry_price,
            'side': side,
            'quantity': quantity,
            'position_size': position_size,
            'take_profit': take_profit,
            'stop_loss': stop_loss,
            'exit_time': None,
            'exit_price': None,
            'pnl': 0,
            'pnl_percent': 0,
            'result': None
        }
    
    def check_exit(self, trade: Dict, current_price: float, timestamp: datetime) -> bool:
        """بررسی شرایط خروج"""
        if trade['side'] == "BUY":
            if current_price >= trade['take_profit']:
                self.close_trade(trade, current_price, timestamp, "TP")
                return True
            elif current_price <= trade['stop_loss']:
                self.close_trade(trade, current_price, timestamp, "SL")
                return True
        else:
            if current_price <= trade['take_profit']:
                self.close_trade(trade, current_price, timestamp, "TP")
                return True
            elif current_price >= trade['stop_loss']:
                self.close_trade(trade, current_price, timestamp, "SL")
                return True
        return False
    
    def close_trade(self, trade: Dict, exit_price: float, timestamp: datetime, result: str):
        """بستن معامله"""
        trade['exit_time'] = timestamp
        trade['exit_price'] = exit_price
        trade['result'] = result
        
        # محاسبه سود/ضرر
        if trade['side'] == "BUY":
            trade['pnl'] = (exit_price - trade['entry_price']) * trade['quantity']
            trade['pnl_percent'] = ((exit_price - trade['entry_price']) / trade['entry_price']) * 100
        else:
            trade['pnl'] = (trade['entry_price'] - exit_price) * trade['quantity']
            trade['pnl_percent'] = ((trade['entry_price'] - exit_price) / trade['entry_price']) * 100
        
        self.balance += trade['pnl']
        self.equity_curve.append(self.balance)
        self.trades.append(trade.copy())
        
        logger.info(f"{result} - {trade['side']} | Entry: ${trade['entry_price']:.2f} | Exit: ${exit_price:.2f} | PnL: ${trade['pnl']:.2f}")
    
    def run_backtest(self, symbol: str, start_date: str, end_date: str) -> BacktestResult:
        """اجرای بک‌تست"""
        logger.info(f"Starting backtest for {symbol}")
        logger.info(f"Period: {start_date} to {end_date}")
        logger.info(f"Initial Balance: ${self.initial_balance:.2f}")
        
        # دریافت داده‌ها
        df = self.fetch_historical_data(symbol, start_date, end_date)
        
        # معاملات باز
        open_trades = []
        max_trades = self.config.max_concurrent_trades
        
        # حلقه اصلی
        for i in range(len(df)):
            current_candle = df.iloc[i]
            current_price = current_candle['close']
            current_time = current_candle['timestamp']
            
            # بررسی معاملات باز
            for trade in open_trades[:]:
                if self.check_exit(trade, current_price, current_time):
                    open_trades.remove(trade)
            
            # بررسی سیگنال جدید
            if len(open_trades) < max_trades and i >= 50:
                analysis = self.analyze_candle(df, i)
                
                if analysis['signal'] in ['BUY', 'SELL'] and analysis['strength'] >= 0.75:
                    new_trade = self.execute_trade(
                        entry_price=current_price,
                        side=analysis['signal'],
                        timestamp=current_time
                    )
                    open_trades.append(new_trade)
                    logger.info(f"Opened {analysis['signal']} at ${current_price:.2f}")
        
        # بستن معاملات باقی‌مانده
        for trade in open_trades:
            self.close_trade(trade, df.iloc[-1]['close'], df.iloc[-1]['timestamp'], "FORCED")
        
        # محاسبه نتایج
        return self.calculate_results()
    
    def calculate_results(self) -> BacktestResult:
        """محاسبه نتایج بک‌تست"""
        if not self.trades:
            return BacktestResult(
                total_trades=0,
                winning_trades=0,
                losing_trades=0,
                total_profit=0,
                total_loss=0,
                net_profit=0,
                win_rate=0,
                profit_factor=0,
                max_drawdown=0,
                sharpe_ratio=0,
                avg_profit_per_trade=0,
                avg_loss_per_trade=0,
                largest_win=0,
                largest_loss=0,
                trades=[]
            )
        
        trades_df = pd.DataFrame(self.trades)
        
        winning = trades_df[trades_df['pnl'] > 0]
        losing = trades_df[trades_df['pnl'] <= 0]
        
        total_profit = winning['pnl'].sum() if len(winning) > 0 else 0
        total_loss = abs(losing['pnl'].sum()) if len(losing) > 0 else 0
        
        # محاسبه Max Drawdown
        equity_series = pd.Series(self.equity_curve)
        running_max = equity_series.expanding().max()
        drawdown = (equity_series - running_max) / running_max
        max_drawdown = abs(drawdown.min()) * 100
        
        # محاسبه Sharpe Ratio
        returns = trades_df['pnl_percent'] / 100
        sharpe_ratio = (returns.mean() / returns.std()) * np.sqrt(252) if returns.std() > 0 else 0
        
        result = BacktestResult(
            total_trades=len(self.trades),
            winning_trades=len(winning),
            losing_trades=len(losing),
            total_profit=total_profit,
            total_loss=total_loss,
            net_profit=self.balance - self.initial_balance,
            win_rate=(len(winning) / len(self.trades)) * 100,
            profit_factor=total_profit / total_loss if total_loss > 0 else float('inf'),
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe_ratio,
            avg_profit_per_trade=winning['pnl'].mean() if len(winning) > 0 else 0,
            avg_loss_per_trade=losing['pnl'].mean() if len(losing) > 0 else 0,
            largest_win=winning['pnl'].max() if len(winning) > 0 else 0,
            largest_loss=losing['pnl'].min() if len(losing) > 0 else 0,
            trades=self.trades
        )
        
        return result
    
    def print_results(self, result: BacktestResult):
        """چاپ نتایج"""
        print("\n" + "=" * 60)
        print("📊 نتایج Backtest")
        print("=" * 60)
        print(f"\n💰 مالی:")
        print(f"   سرمایه اولیه: ${self.initial_balance:,.2f}")
        print(f"   سرمایه نهایی: ${self.balance:,.2f}")
        print(f"   سود/ضرر خالص: ${result.net_profit:,.2f} ({(result.net_profit/self.initial_balance)*100:+.2f}%)")
        print(f"   کل سود: ${result.total_profit:,.2f}")
        print(f"   کل ضرر: ${result.total_loss:,.2f}")
        
        print(f"\n📈 معاملات:")
        print(f"   تعداد کل معاملات: {result.total_trades}")
        print(f"   معاملات سودآور: {result.winning_trades} ({result.win_rate:.1f}%)")
        print(f"   معاملات ضررده: {result.losing_trades}")
        
        print(f"\n📊 متریک‌ها:")
        print(f"   Profit Factor: {result.profit_factor:.2f}")
        print(f"   Sharpe Ratio: {result.sharpe_ratio:.2f}")
        print(f"   Max Drawdown: {result.max_drawdown:.2f}%")
        print(f"   میانگین سود: ${result.avg_profit_per_trade:.2f}")
        print(f"   میانگین ضرر: ${result.avg_loss_per_trade:.2f}")
        print(f"   بزرگترین سود: ${result.largest_win:.2f}")
        print(f"   بزرگترین ضرر: ${result.largest_loss:.2f}")
        
        print("\n" + "=" * 60)


def main():
    """تابع اصلی"""
    # خواندن config
    with open('config.json', 'r') as f:
        config_data = json.load(f)
    
    # تنظیمات
    config = TradeConfig(
        take_profit_percent=config_data['trading']['take_profit_percent'],
        stop_loss_percent=config_data['trading']['stop_loss_percent'],
        max_position_size_percent=config_data['trading']['max_position_size_percent'],
        max_concurrent_trades=config_data['trading']['max_concurrent_trades'],
        timeframe=config_data['trading']['timeframe']
    )
    
    # اجرای بک‌تست
    backtester = Backtester(config, initial_balance=10000)
    
    result = backtester.run_backtest(
        symbol="BTC-USD-PERP",
        start_date="2024-01-01",
        end_date="2024-01-31"
    )
    
    backtester.print_results(result)
    
    # ذخیره نتایج
    with open('backtest_results.json', 'w') as f:
        json.dump(asdict(result), f, indent=2, default=str)
    
    print("\n✅ نتایج در فایل backtest_results.json ذخیره شد")


if __name__ == "__main__":
    main()
