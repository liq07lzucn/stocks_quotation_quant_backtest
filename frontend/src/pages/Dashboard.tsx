import { useState, useEffect } from "react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import {
  TrendingUp,
  TrendingDown,
  Activity,
  Database,
  Clock,
} from "lucide-react";
import styles from "./Dashboard.module.css";

interface StatCardProps {
  title: string;
  value: string;
  change?: number;
  icon: React.ElementType;
}

function StatCard({ title, value, change, icon: Icon }: StatCardProps) {
  return (
    <div className={styles.statCard}>
      <div className={styles.statHeader}>
        <span className={styles.statTitle}>{title}</span>
        <Icon size={20} className={styles.statIcon} />
      </div>
      <div className={styles.statValue}>{value}</div>
      {change !== undefined && (
        <div className={change >= 0 ? styles.statUp : styles.statDown}>
          {change >= 0 ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
          <span>{Math.abs(change)}%</span>
        </div>
      )}
    </div>
  );
}

interface Signal {
  time: string;
  code: string;
  name: string;
  type: string;
  strategy: string;
  price: number;
}

interface Stock {
  code: string;
  name: string;
  price: number;
  change: number;
  volume: number;
}

const defaultChartData = [
  { time: "09:30", price: 3245.8 },
  { time: "10:00", price: 3251.2 },
  { time: "10:30", price: 3248.6 },
  { time: "11:00", price: 3255.4 },
  { time: "11:30", price: 3260.1 },
  { time: "13:00", price: 3258.3 },
  { time: "13:30", price: 3265.7 },
  { time: "14:00", price: 3271.2 },
  { time: "14:30", price: 3268.9 },
  { time: "15:00", price: 3275.4 },
];

const defaultSignals = [
  {
    time: "10:25",
    code: "000001",
    name: "平安银行",
    type: "buy",
    strategy: "TD Sequential",
    price: 12.45,
  },
  {
    time: "11:15",
    code: "600036",
    name: "招商银行",
    type: "sell",
    strategy: "RSI Expert",
    price: 38.92,
  },
  {
    time: "14:30",
    code: "000858",
    name: "五粮液",
    type: "buy",
    strategy: "Magic Five Lines",
    price: 142.3,
  },
];

const defaultStocks = [
  {
    code: "000001",
    name: "平安银行",
    price: 12.45,
    change: 1.23,
    volume: 45230000,
  },
  {
    code: "600036",
    name: "招商银行",
    price: 38.92,
    change: -0.56,
    volume: 32100000,
  },
  {
    code: "000858",
    name: "五粮液",
    price: 142.3,
    change: 2.87,
    volume: 18500000,
  },
  {
    code: "600519",
    name: "贵州茅台",
    price: 1685.5,
    change: 0.95,
    volume: 9800000,
  },
  {
    code: "000002",
    name: "万科A",
    price: 8.32,
    change: -1.42,
    volume: 67800000,
  },
];

export function Dashboard() {
  const [timeRange, setTimeRange] = useState("1d");
  const [marketData, setMarketData] = useState(defaultChartData);
  const [signals, setSignals] = useState<Signal[]>(defaultSignals);
  const [stocks, setStocks] = useState<Stock[]>(defaultStocks);
  const [stats, setStats] = useState({
    marketIndex: "3,275.40",
    indexChange: 0.92,
    signalCount: 12,
    signalChange: 3,
    stockCount: 156,
    tradeCount: 8,
    lastUpdate: "15:00:05",
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    fetchData();
    // 自动刷新：每 30 秒更新一次
    const interval = setInterval(() => {
      fetchData(true);
    }, 30000);
    return () => clearInterval(interval);
  }, []);

  const fetchData = async (isRefresh = false) => {
    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }
    setError(null);

    try {
      const [statsRes, marketRes, signalsRes, watchlistRes] =
        await Promise.allSettled([
          fetch("/api/dashboard/stats", { signal: AbortSignal.timeout(5000) }),
          fetch("/api/dashboard/market", { signal: AbortSignal.timeout(5000) }),
          fetch("/api/dashboard/signals?limit=10", {
            signal: AbortSignal.timeout(5000),
          }),
          fetch("/api/dashboard/watchlist", {
            signal: AbortSignal.timeout(5000),
          }),
        ]);

      let hasError = false;

      if (statsRes.status === "fulfilled" && statsRes.value.ok) {
        const statsData = await statsRes.value.json();
        setStats({
          marketIndex:
            statsData.marketIndex?.toLocaleString() || stats.marketIndex,
          indexChange: statsData.indexChange ?? stats.indexChange,
          signalCount: statsData.signalCount ?? stats.signalCount,
          signalChange: statsData.signalChange ?? stats.signalChange,
          stockCount: statsData.stockCount ?? stats.stockCount,
          tradeCount: statsData.tradeCount ?? stats.tradeCount,
          lastUpdate:
            statsData.lastUpdate || new Date().toLocaleTimeString("zh-CN"),
        });
      } else {
        hasError = true;
      }

      if (marketRes.status === "fulfilled" && marketRes.value.ok) {
        const marketDataResult = await marketRes.value.json();
        if (marketDataResult.chartData?.length > 0) {
          setMarketData(marketDataResult.chartData);
        }
      }

      if (signalsRes.status === "fulfilled" && signalsRes.value.ok) {
        const signalsData = await signalsRes.value.json();
        if (signalsData.length > 0) {
          setSignals(signalsData);
        }
      }

      if (watchlistRes.status === "fulfilled" && watchlistRes.value.ok) {
        const watchlistData = await watchlistRes.value.json();
        if (watchlistData.length > 0) {
          setStocks(
            watchlistData.map((s: any) => ({
              code: s.code,
              name: s.name,
              price: s.price || s.current_price || 0,
              change: s.change || 0,
              volume: s.volume || 0,
            }))
          );
        }
      }

      if (hasError && !isRefresh) {
        setError("部分数据加载失败，使用演示数据");
      }
    } catch (err) {
      console.error("数据加载错误:", err);
      if (!isRefresh) {
        setError("网络连接失败，使用演示数据");
      }
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const handleManualRefresh = () => {
    fetchData(true);
  };

  return (
    <div className={styles.dashboard}>
      <header className={styles.header}>
        <h1 className={styles.title}>数据看板</h1>
        <div className={styles.headerActions}>
          <div className={styles.timeRange}>
            {["1d", "1w", "1m", "3m"].map((range) => (
              <button
                key={range}
                className={timeRange === range ? styles.timeRangeActive : ""}
                onClick={() => setTimeRange(range)}
              >
                {range}
              </button>
            ))}
          </div>
          <button
            className={styles.refreshButton}
            onClick={handleManualRefresh}
            disabled={refreshing}
            title="刷新数据"
          >
            {refreshing ? "⟳" : "↻"}
          </button>
          <div className={styles.lastUpdate}>
            <Clock size={14} />
            <span>最后更新: {stats.lastUpdate}</span>
          </div>
        </div>
      </header>

      {error && <div className={styles.errorBanner}>⚠️ {error}</div>}

      {loading && (
        <div className={styles.loadingOverlay}>
          <div className={styles.spinner}></div>
          <span>加载数据中...</span>
        </div>
      )}

      <div className={styles.stats}>
        <StatCard
          title="实时行情"
          value={stats.marketIndex}
          change={stats.indexChange}
          icon={Activity}
        />
        <StatCard
          title="策略信号"
          value={stats.signalCount.toString()}
          change={stats.signalChange}
          icon={TrendingUp}
        />
        <StatCard
          title="监控股票"
          value={stats.stockCount.toString()}
          icon={Database}
        />
        <StatCard
          title="今日交易"
          value={stats.tradeCount.toString()}
          change={-2}
          icon={TrendingDown}
        />
      </div>

      <div className={styles.grid}>
        <div className={styles.chartSection}>
          <div className={styles.card}>
            <div className={styles.cardHeader}>
              <h2>大盘走势</h2>
              <span className={styles.cardTag}>上证指数</span>
            </div>
            <div className={styles.chart}>
              <ResponsiveContainer width="100%" height={280}>
                <AreaChart data={marketData}>
                  <defs>
                    <linearGradient
                      id="priceGradient"
                      x1="0"
                      y1="0"
                      x2="0"
                      y2="1"
                    >
                      <stop offset="0%" stopColor="#00d4aa" stopOpacity={0.3} />
                      <stop offset="100%" stopColor="#00d4aa" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#2a2a38" />
                  <XAxis
                    dataKey="time"
                    stroke="#5a5a6a"
                    fontSize={12}
                    tickLine={false}
                  />
                  <YAxis
                    stroke="#5a5a6a"
                    fontSize={12}
                    tickLine={false}
                    domain={["dataMin - 10", "dataMax + 10"]}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "#1a1a24",
                      border: "1px solid #2a2a38",
                      borderRadius: "8px",
                    }}
                    labelStyle={{ color: "#8b8b9a" }}
                  />
                  <Area
                    type="monotone"
                    dataKey="price"
                    stroke="#00d4aa"
                    strokeWidth={2}
                    fill="url(#priceGradient)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        <div className={styles.sideSection}>
          <div className={styles.card}>
            <div className={styles.cardHeader}>
              <h2>实时信号</h2>
              <span className={styles.cardBadge}>{signals.length} 新</span>
            </div>
            <div className={styles.signalList}>
              {signals.map((signal, i) => (
                <div key={i} className={styles.signalItem}>
                  <div className={styles.signalTime}>{signal.time}</div>
                  <div className={styles.signalInfo}>
                    <span className={styles.signalCode}>{signal.code}</span>
                    <span className={styles.signalName}>{signal.name}</span>
                  </div>
                  <div
                    className={
                      signal.type === "buy"
                        ? styles.signalBuy
                        : styles.signalSell
                    }
                  >
                    {signal.type === "buy" ? "买入" : "卖出"}
                  </div>
                  <div className={styles.signalPrice}>
                    ¥{signal.price.toFixed(2)}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className={styles.tableSection}>
        <div className={styles.card}>
          <div className={styles.cardHeader}>
            <h2>关注列表</h2>
          </div>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>代码</th>
                <th>名称</th>
                <th>价格</th>
                <th>涨跌幅</th>
                <th>成交量</th>
              </tr>
            </thead>
            <tbody>
              {stocks.map((stock) => (
                <tr key={stock.code}>
                  <td className="mono">{stock.code}</td>
                  <td>{stock.name}</td>
                  <td className="mono">¥{stock.price.toFixed(2)}</td>
                  <td
                    className={
                      stock.change >= 0 ? styles.tableUp : styles.tableDown
                    }
                  >
                    {stock.change >= 0 ? "+" : ""}
                    {stock.change}%
                  </td>
                  <td className="mono">
                    {(stock.volume / 10000).toFixed(0)}万
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
