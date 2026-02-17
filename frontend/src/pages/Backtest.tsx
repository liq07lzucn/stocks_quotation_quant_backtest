import { useState } from "react";
import { Play, Download } from "lucide-react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import styles from "./Backtest.module.css";

interface BacktestResult {
  id: number;
  strategy_id: string;
  metrics: {
    total_return: number;
    annual_return: number;
    sharpe_ratio: number;
    max_drawdown: number;
    win_rate: number;
    trade_count: number;
  };
  equity_curve: { date: string; value: number }[];
  trades: {
    date: string;
    code: string;
    direction: string;
    price: number;
    quantity: number;
    profit: number;
  }[];
}

const defaultResults = [
  { date: "2024-01", value: 100000 },
  { date: "2024-02", value: 105200 },
  { date: "2024-03", value: 103800 },
  { date: "2024-04", value: 108500 },
  { date: "2024-05", value: 112300 },
  { date: "2024-06", value: 118900 },
  { date: "2024-07", value: 115600 },
  { date: "2024-08", value: 121200 },
];

const defaultTrades = [
  {
    date: "2024-03-15",
    code: "000001",
    direction: "buy",
    price: 12.45,
    quantity: 1000,
    profit: 2.3,
  },
  {
    date: "2024-04-22",
    code: "600036",
    direction: "sell",
    price: 38.92,
    quantity: 500,
    profit: -1.2,
  },
  {
    date: "2024-05-10",
    code: "000858",
    direction: "buy",
    price: 142.3,
    quantity: 200,
    profit: 4.5,
  },
];

export function Backtest() {
  const [selectedStrategy, setSelectedStrategy] = useState("");
  const [dateRange, setDateRange] = useState({
    start: "2024-01-01",
    end: "2024-08-01",
  });
  const [initialCapital, setInitialCapital] = useState(100000);
  const [result, setResult] = useState<BacktestResult | null>(null);
  const [loading, setLoading] = useState(false);

  const runBacktest = async () => {
    if (!selectedStrategy) {
      alert("请选择策略");
      return;
    }

    try {
      setLoading(true);
      const res = await fetch("/api/backtest", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          strategy_id: selectedStrategy,
          start_date: dateRange.start,
          end_date: dateRange.end,
          initial_capital: initialCapital,
        }),
      });

      if (res.ok) {
        const data = await res.json();
        // Fetch the result
        const resultRes = await fetch(`/api/backtest/results/${data.id}`);
        if (resultRes.ok) {
          const resultData = await resultRes.json();
          setResult(resultData);
        }
      }
    } catch (error) {
      console.error("Failed to run backtest:", error);
    } finally {
      setLoading(false);
    }
  };

  const metrics = result?.metrics || {
    total_return: 21.2,
    annual_return: 31.8,
    sharpe_ratio: 1.85,
    max_drawdown: -8.3,
    win_rate: 58.6,
    trade_count: 42,
  };

  const equityCurve = result?.equity_curve || defaultResults;
  const trades = result?.trades || defaultTrades;

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <h1 className={styles.title}>回测</h1>
        <p className={styles.subtitle}>历史数据回测策略表现</p>
      </header>

      <div className={styles.config}>
        <div className={styles.configCard}>
          <h3>策略选择</h3>
          <select
            value={selectedStrategy}
            onChange={(e) => setSelectedStrategy(e.target.value)}
            className={styles.select}
          >
            <option value="">请选择策略</option>
            <option value="td_sequential">TD Sequential</option>
            <option value="rsi_expert">RSI Expert</option>
            <option value="magic_five_lines">Magic Five Lines</option>
          </select>
        </div>

        <div className={styles.configCard}>
          <h3>回测时间</h3>
          <div className={styles.dateRange}>
            <input
              type="date"
              value={dateRange.start}
              onChange={(e) =>
                setDateRange({ ...dateRange, start: e.target.value })
              }
              className={styles.dateInput}
            />
            <span>至</span>
            <input
              type="date"
              value={dateRange.end}
              onChange={(e) =>
                setDateRange({ ...dateRange, end: e.target.value })
              }
              className={styles.dateInput}
            />
          </div>
        </div>

        <div className={styles.configCard}>
          <h3>初始资金</h3>
          <input
            type="number"
            value={initialCapital}
            onChange={(e) => setInitialCapital(Number(e.target.value))}
            className={styles.numberInput}
          />
        </div>

        <button
          className={styles.runBtn}
          onClick={runBacktest}
          disabled={loading}
        >
          <Play size={16} />
          {loading ? "运行中..." : "开始回测"}
        </button>
      </div>

      <div className={styles.results}>
        <div className={styles.metrics}>
          <div className={styles.metricCard}>
            <span className={styles.metricLabel}>总收益率</span>
            <span className={`${styles.metricValue} ${styles.metricUp}`}>
              {metrics.total_return > 0 ? "+" : ""}
              {metrics.total_return}%
            </span>
          </div>
          <div className={styles.metricCard}>
            <span className={styles.metricLabel}>年化收益率</span>
            <span className={`${styles.metricValue} ${styles.metricUp}`}>
              {metrics.annual_return > 0 ? "+" : ""}
              {metrics.annual_return}%
            </span>
          </div>
          <div className={styles.metricCard}>
            <span className={styles.metricLabel}>夏普比率</span>
            <span className={styles.metricValue}>{metrics.sharpe_ratio}</span>
          </div>
          <div className={styles.metricCard}>
            <span className={styles.metricLabel}>最大回撤</span>
            <span className={`${styles.metricValue} ${styles.metricDown}`}>
              {metrics.max_drawdown}%
            </span>
          </div>
          <div className={styles.metricCard}>
            <span className={styles.metricLabel}>胜率</span>
            <span className={styles.metricValue}>{metrics.win_rate}%</span>
          </div>
          <div className={styles.metricCard}>
            <span className={styles.metricLabel}>交易次数</span>
            <span className={styles.metricValue}>{metrics.trade_count}</span>
          </div>
        </div>

        <div className={styles.chartCard}>
          <div className={styles.chartHeader}>
            <h3>收益曲线</h3>
            <button className={styles.downloadBtn}>
              <Download size={16} />
              导出报告
            </button>
          </div>
          <div className={styles.chart}>
            <ResponsiveContainer width="100%" height={350}>
              <LineChart data={equityCurve}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2a2a38" />
                <XAxis dataKey="date" stroke="#5a5a6a" fontSize={12} />
                <YAxis
                  stroke="#5a5a6a"
                  fontSize={12}
                  domain={["dataMin - 5000", "dataMax + 5000"]}
                />
                <Tooltip
                  contentStyle={{
                    background: "#1a1a24",
                    border: "1px solid #2a2a38",
                    borderRadius: "8px",
                  }}
                  formatter={(value: number) => [
                    `¥${value.toLocaleString()}`,
                    "资产",
                  ]}
                />
                <Line
                  type="monotone"
                  dataKey="value"
                  stroke="#00d4aa"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className={styles.tradesCard}>
          <div className={styles.chartHeader}>
            <h3>交易记录</h3>
          </div>
          <table className={styles.tradesTable}>
            <thead>
              <tr>
                <th>日期</th>
                <th>股票</th>
                <th>方向</th>
                <th>价格</th>
                <th>数量</th>
                <th>收益</th>
              </tr>
            </thead>
            <tbody>
              {trades.map((trade, i) => (
                <tr key={i}>
                  <td>{trade.date}</td>
                  <td>{trade.code}</td>
                  <td
                    className={
                      trade.direction === "buy"
                        ? styles.tradeBuy
                        : styles.tradeSell
                    }
                  >
                    {trade.direction === "buy" ? "买入" : "卖出"}
                  </td>
                  <td>{trade.price}</td>
                  <td>{trade.quantity}</td>
                  <td
                    className={
                      trade.profit > 0 ? styles.tradeProfit : styles.tradeLoss
                    }
                  >
                    {trade.profit > 0 ? "+" : ""}
                    {trade.profit}%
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
