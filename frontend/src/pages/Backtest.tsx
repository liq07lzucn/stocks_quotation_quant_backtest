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

const backtestResults = [
  { date: "2024-01", value: 100000 },
  { date: "2024-02", value: 105200 },
  { date: "2024-03", value: 103800 },
  { date: "2024-04", value: 108500 },
  { date: "2024-05", value: 112300 },
  { date: "2024-06", value: 118900 },
  { date: "2024-07", value: 115600 },
  { date: "2024-08", value: 121200 },
];

export function Backtest() {
  const [selectedStrategy, setSelectedStrategy] = useState("");
  const [dateRange, setDateRange] = useState({
    start: "2024-01-01",
    end: "2024-08-01",
  });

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
            <option value="td">TD Sequential</option>
            <option value="rsi">RSI Expert</option>
            <option value="five">Magic Five Lines</option>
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
            defaultValue={100000}
            className={styles.numberInput}
          />
        </div>

        <button className={styles.runBtn}>
          <Play size={16} />
          开始回测
        </button>
      </div>

      <div className={styles.results}>
        <div className={styles.metrics}>
          <div className={styles.metricCard}>
            <span className={styles.metricLabel}>总收益率</span>
            <span className={`${styles.metricValue} ${styles.metricUp}`}>
              +21.2%
            </span>
          </div>
          <div className={styles.metricCard}>
            <span className={styles.metricLabel}>年化收益率</span>
            <span className={`${styles.metricValue} ${styles.metricUp}`}>
              +31.8%
            </span>
          </div>
          <div className={styles.metricCard}>
            <span className={styles.metricLabel}>夏普比率</span>
            <span className={styles.metricValue}>1.85</span>
          </div>
          <div className={styles.metricCard}>
            <span className={styles.metricLabel}>最大回撤</span>
            <span className={`${styles.metricValue} ${styles.metricDown}`}>
              -8.3%
            </span>
          </div>
          <div className={styles.metricCard}>
            <span className={styles.metricLabel}>胜率</span>
            <span className={styles.metricValue}>58.6%</span>
          </div>
          <div className={styles.metricCard}>
            <span className={styles.metricLabel}>交易次数</span>
            <span className={styles.metricValue}>42</span>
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
              <LineChart data={backtestResults}>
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
              <tr>
                <td>2024-03-15</td>
                <td>000001</td>
                <td className={styles.tradeBuy}>买入</td>
                <td>12.45</td>
                <td>1000</td>
                <td className={styles.tradeProfit}>+2.3%</td>
              </tr>
              <tr>
                <td>2024-04-22</td>
                <td>600036</td>
                <td className={styles.tradeSell}>卖出</td>
                <td>38.92</td>
                <td>500</td>
                <td className={styles.tradeLoss}>-1.2%</td>
              </tr>
              <tr>
                <td>2024-05-10</td>
                <td>000858</td>
                <td className={styles.tradeBuy}>买入</td>
                <td>142.30</td>
                <td>200</td>
                <td className={styles.tradeProfit}>+4.5%</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
