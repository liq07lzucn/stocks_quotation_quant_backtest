import { useState, useEffect, useCallback } from "react";
import { useParams, useNavigate, useSearchParams } from "react-router-dom";
import { Search, ArrowLeft, RefreshCw, Activity } from "lucide-react";
import {
  ComposedChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Line,
  Scatter,
} from "recharts";
import styles from "./StockDetail.module.css";

// 计算简单移动平均线
function calculateMA(values: number[], period: number): (number | null)[] {
  const result: (number | null)[] = [];
  for (let i = 0; i < values.length; i++) {
    if (i < period - 1) {
      result.push(null);
    } else {
      const sum = values
        .slice(i - period + 1, i + 1)
        .reduce((a, b) => a + b, 0);
      result.push(sum / period);
    }
  }
  return result;
}

// K 线数据转换为 Recharts 格式，包含均线数据
function convertKlineToChartData(klines: KlineData[]) {
  const closePrices = klines.map((k) => k.close_price);

  // 计算各周期均线
  const ma5 = calculateMA(closePrices, 5);
  const ma10 = calculateMA(closePrices, 10);
  const ma20 = calculateMA(closePrices, 20);
  const ma30 = calculateMA(closePrices, 30);
  const ma60 = calculateMA(closePrices, 60);

  return klines.map((item, index) => {
    const isUp = item.close_price >= item.open_price;
    return {
      date: item.date,
      open: item.open_price,
      close: item.close_price,
      high: item.high_price,
      low: item.low_price,
      volume: item.volume,
      amount: item.amount,
      isUp,
      ma5: ma5[index],
      ma10: ma10[index],
      ma20: ma20[index],
      ma30: ma30[index],
      ma60: ma60[index],
    };
  });
}

interface KlineData {
  date: string;
  open_price: number;
  close_price: number;
  high_price: number;
  low_price: number;
  volume: number;
  amount: number;
  amplitude: number;
  pct_change: number;
  price_change: number;
  turnover: number;
}

interface StockInfo {
  code: string;
  code_location: string;
  name: string;
  latest_price: number;
  change: number;
  change_amount: number;
  volume: number;
  amount: number;
  open: number;
  high: number;
  low: number;
  pre_close: number;
  turnover: number;
  pe: number;
  pb: number;
  market_cap: number;
  update_time: string;
}

// 自定义蜡烛图形状 - 包含实体和上下影线
interface CandlestickProps {
  x: number;
  y: number;
  width: number;
  height: number;
  payload: any;
  minPrice: number;
  maxPrice: number;
  priceRange: number;
}

function Candlestick(props: CandlestickProps) {
  const { x, y, width, height, payload, minPrice, maxPrice } = props;
  if (!payload || height <= 0) {
    return <g />;
  }

  const { open, close, high, low, isUp } = payload;
  if (open == null || close == null || high == null || low == null) {
    return <g />;
  }

  const barWidth = Math.max(width - 2, 4);
  const centerX = x + width / 2;
  const color = isUp ? "#ff4d4d" : "#00d4aa";

  // Bar 组件的 y 和 height 含义：
  // - y: close 价格对应的 Y 坐标（Recharts 已经计算好）
  // - height: 从 baseline（Y 轴最小值）到 close 的距离
  // - baseline = y + height（对应 Y 轴最小值，即 minPrice）

  // 关键：使用 Bar 传递的 y 和 height 来计算其他价格的位置
  const priceRange = maxPrice - minPrice || 1;

  // 计算每个价格相对于 close 的像素偏移
  // 价格变化 1 对应的像素变化 = height / priceRange
  const pixelPerPrice = height / priceRange;

  // 计算 open/high/low 的 Y 坐标
  // 价格越高，Y 值越小（Recharts Y 轴从上到下递增）
  const openY = y - (open - close) * pixelPerPrice;
  const highY = y - (high - close) * pixelPerPrice;
  const lowY = y - (low - close) * pixelPerPrice;

  // 实体部分：开盘价和收盘价之间
  const bodyTop = Math.min(y, openY);
  const bodyBottom = Math.max(y, openY);
  const bodyHeight = Math.max(bodyBottom - bodyTop, 1);

  return (
    <g>
      {/* 上影线：从实体顶部到最高价 */}
      <line
        x1={centerX}
        y1={Math.min(highY, bodyTop)}
        x2={centerX}
        y2={bodyTop}
        stroke={color}
        strokeWidth={1}
      />
      {/* 下影线：从实体底部到最低价 */}
      <line
        x1={centerX}
        y1={Math.max(lowY, bodyBottom)}
        x2={centerX}
        y2={bodyBottom}
        stroke={color}
        strokeWidth={1}
      />
      {/* 实体：开盘价和收盘价之间 */}
      <rect
        x={x + 1}
        y={bodyTop}
        width={barWidth}
        height={bodyHeight}
        fill={color}
      />
    </g>
  );
}

interface SearchResult {
  code: string;
  code_location: string;
  name: string;
  price: number;
  change: number;
}

export function StockDetail() {
  const { symbol } = useParams<{ symbol: string }>();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const [stockInfo, setStockInfo] = useState<StockInfo | null>(null);
  const [klineData, setKlineData] = useState<KlineData[]>([]);
  const [chartData, setChartData] = useState<any[]>([]);
  const [magicFiveSignals, setMagicFiveSignals] = useState<any[]>([]);
  const [tdSignals, setTdSignals] = useState<any[]>([]);
  const [searchKeyword, setSearchKeyword] = useState("");
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [showSearch, setShowSearch] = useState(false);
  const [loading, setLoading] = useState(false);
  const [period, setPeriod] = useState(searchParams.get("period") || "daily");
  const [dataRange, setDataRange] = useState(20); // 默认显示 20 天
  const [showSignals, setShowSignals] = useState(false); // 信号显示开关（默认关闭）
  const [error, setError] = useState("");

  const currentSymbol = symbol || "000001";

  // 计算 Y 轴的价格范围（用于 K 线图绘制）
  // 只在有数据时计算，否则使用默认值
  const prices =
    klineData.length > 0
      ? klineData.flatMap((k) => [k.high_price, k.low_price])
      : [0, 1];
  const minPrice = Math.min(...prices);
  const maxPrice = Math.max(...prices);
  const priceRange = maxPrice - minPrice || 1;

  // 加载股票数据
  const loadStockData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      // 并行获取股票行情、K 线数据和信号
      const [quoteRes, klineRes, magicFiveRes, tdRes] = await Promise.all([
        fetch(`/api/stocks/${currentSymbol}/quote`),
        fetch(`/api/stocks/${currentSymbol}/kline?period=${period}`),
        fetch(`/api/stocks/${currentSymbol}/signals/magic-five`),
        fetch(`/api/stocks/${currentSymbol}/signals/td-sequential`),
      ]);

      if (quoteRes.ok) {
        const quoteData = await quoteRes.json();
        if (!quoteData.error) {
          // 字段映射：API 返回 close_price/open_price/high_price/low_price
          const mappedData = {
            ...quoteData,
            latest_price: quoteData.close_price || quoteData.latest_price,
            open: quoteData.open_price || quoteData.open,
            high: quoteData.high_price || quoteData.high,
            low: quoteData.low_price || quoteData.low,
            change: quoteData.change || 0,
            change_amount: quoteData.change_amount || 0,
          };
          setStockInfo(mappedData);
        }
      }

      if (klineRes.ok) {
        const klineResult = await klineRes.json();
        if (klineResult.data && klineResult.data.length > 0) {
          setKlineData(klineResult.data);
          setChartData(convertKlineToChartData(klineResult.data));
        } else {
          setError("暂无该股票的 K 线数据");
        }
      } else {
        setError("获取 K 线数据失败");
      }

      // 获取神奇五线信号
      if (magicFiveRes.ok) {
        const magicFiveData = await magicFiveRes.json();
        setMagicFiveSignals(magicFiveData.signals || []);
      }

      // 获取神奇九转信号
      if (tdRes.ok) {
        const tdData = await tdRes.json();
        setTdSignals(tdData.signals || []);
      }
    } catch (err) {
      console.error("Error loading stock data:", err);
      setError("加载数据失败，请检查网络连接");
    } finally {
      setLoading(false);
    }
  }, [currentSymbol, period]);

  // 当股票代码或周期变化时加载数据
  useEffect(() => {
    loadStockData();
  }, [loadStockData]);

  // 搜索股票
  const handleSearch = async (keyword: string) => {
    setSearchKeyword(keyword);
    if (keyword.length < 2) {
      setSearchResults([]);
      return;
    }

    try {
      const res = await fetch(
        `/api/stocks/search?q=${encodeURIComponent(keyword)}`
      );
      if (res.ok) {
        const data = await res.json();
        setSearchResults(data.results || []);
        setShowSearch(true);
      } else {
        console.warn("搜索失败:", res.status);
      }
    } catch (err) {
      console.error("搜索错误:", err);
      // 搜索失败不影响主功能，不显示错误提示
    }
  };

  // 选择股票
  const selectStock = (code: string) => {
    setShowSearch(false);
    setSearchKeyword("");
    navigate(`/stock/${code}?period=${period}`);
  };

  // 切换周期
  const changePeriod = (newPeriod: string) => {
    setPeriod(newPeriod);
    setSearchParams({ period: newPeriod });
  };

  // 格式化数字
  const formatNumber = (num: number, decimals = 2) => {
    if (num === undefined || num === null) return "--";
    return num.toFixed(decimals);
  };

  // 格式化成交量
  const formatVolume = (num: number) => {
    if (num === undefined || num === null) return "--";
    if (num >= 100000000) {
      return (num / 100000000).toFixed(2) + "亿";
    } else if (num >= 10000) {
      return (num / 10000).toFixed(2) + "万";
    }
    return num.toString();
  };

  // 格式化市值
  const formatMarketCap = (num: number) => {
    if (num === undefined || num === null) return "--";
    if (num >= 100000000) {
      return (num / 100000000).toFixed(2) + "亿";
    }
    return num.toString();
  };

  // 自定义 K 线 Tooltip
  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length > 0) {
      const data = payload[0].payload;
      return (
        <div className={styles.tooltip}>
          <div className={styles.tooltipDate}>{data.date}</div>
          <div className={styles.tooltipRow}>
            <span>开盘:</span>
            <span>{formatNumber(data.open)}</span>
          </div>
          <div className={styles.tooltipRow}>
            <span>收盘:</span>
            <span className={data.isUp ? styles.up : styles.down}>
              {formatNumber(data.close)}
            </span>
          </div>
          <div className={styles.tooltipRow}>
            <span>最高:</span>
            <span>{formatNumber(data.high)}</span>
          </div>
          <div className={styles.tooltipRow}>
            <span>最低:</span>
            <span>{formatNumber(data.low)}</span>
          </div>
          <div className={styles.tooltipRow}>
            <span>成交量:</span>
            <span>{formatVolume(data.volume)}</span>
          </div>
          <div className={styles.tooltipDivider} />
          <div className={styles.tooltipRow}>
            <span style={{ color: "#ff6b6b" }}>MA5:</span>
            <span>{formatNumber(data.ma5)}</span>
          </div>
          <div className={styles.tooltipRow}>
            <span style={{ color: "#ffa94d" }}>MA10:</span>
            <span>{formatNumber(data.ma10)}</span>
          </div>
          <div className={styles.tooltipRow}>
            <span style={{ color: "#69db7c" }}>MA20:</span>
            <span>{formatNumber(data.ma20)}</span>
          </div>
          <div className={styles.tooltipRow}>
            <span style={{ color: "#74c0fc" }}>MA30:</span>
            <span>{formatNumber(data.ma30)}</span>
          </div>
          <div className={styles.tooltipRow}>
            <span style={{ color: "#da77f2" }}>MA60:</span>
            <span>{formatNumber(data.ma60)}</span>
          </div>
        </div>
      );
    }
    return null;
  };

  return (
    <div className={styles.container}>
      <header className={styles.header}>
        <div className={styles.headerLeft}>
          <button
            className={styles.backButton}
            onClick={() => navigate("/dashboard")}
          >
            <ArrowLeft size={20} />
          </button>
          <div className={styles.stockInfo}>
            <h1 className={styles.stockName}>
              {stockInfo?.name || currentSymbol}
            </h1>
            <span className={styles.stockCode}>
              {stockInfo?.code_location === "sh" ? "SH" : "SZ"}
              {currentSymbol}
            </span>
          </div>
        </div>

        <div className={styles.searchContainer}>
          <div className={styles.searchBox}>
            <Search size={18} className={styles.searchIcon} />
            <input
              type="text"
              placeholder="搜索股票代码或名称..."
              value={searchKeyword}
              onChange={(e) => handleSearch(e.target.value)}
              onFocus={() => searchResults.length > 0 && setShowSearch(true)}
              className={styles.searchInput}
            />
          </div>

          {showSearch && searchResults.length > 0 && (
            <div className={styles.searchResults}>
              {searchResults.map((result) => (
                <div
                  key={result.code}
                  className={styles.searchResultItem}
                  onClick={() => selectStock(result.code)}
                >
                  <span className={styles.resultCode}>{result.code}</span>
                  <span className={styles.resultName}>{result.name}</span>
                  <span
                    className={
                      result.change >= 0 ? styles.resultUp : styles.resultDown
                    }
                  >
                    {result.change >= 0 ? "+" : ""}
                    {formatNumber(result.change)}%
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <button
          className={styles.refreshButton}
          onClick={loadStockData}
          disabled={loading}
        >
          <RefreshCw size={18} className={loading ? styles.spinning : ""} />
        </button>
      </header>

      {stockInfo && (
        <div className={styles.infoCard}>
          <div className={styles.priceSection}>
            <span
              className={
                stockInfo.change >= 0 ? styles.priceUp : styles.priceDown
              }
            >
              {formatNumber(stockInfo.latest_price)}
            </span>
            <div className={styles.changeSection}>
              <span
                className={
                  stockInfo.change >= 0 ? styles.changeUp : styles.changeDown
                }
              >
                {stockInfo.change >= 0 ? "+" : ""}
                {formatNumber(stockInfo.change_amount)}
              </span>
              <span
                className={
                  stockInfo.change >= 0 ? styles.changeUp : styles.changeDown
                }
              >
                {stockInfo.change >= 0 ? "+" : ""}
                {formatNumber(stockInfo.change)}%
              </span>
            </div>
          </div>

          <div className={styles.statsGrid}>
            <div className={styles.statItem}>
              <span className={styles.statLabel}>今开</span>
              <span className={styles.statValue}>
                {formatNumber(stockInfo.open)}
              </span>
            </div>
            <div className={styles.statItem}>
              <span className={styles.statLabel}>最高</span>
              <span className={styles.statValue}>
                {formatNumber(stockInfo.high)}
              </span>
            </div>
            <div className={styles.statItem}>
              <span className={styles.statLabel}>最低</span>
              <span className={styles.statValue}>
                {formatNumber(stockInfo.low)}
              </span>
            </div>
            <div className={styles.statItem}>
              <span className={styles.statLabel}>昨收</span>
              <span className={styles.statValue}>
                {formatNumber(stockInfo.pre_close)}
              </span>
            </div>
            <div className={styles.statItem}>
              <span className={styles.statLabel}>成交量</span>
              <span className={styles.statValue}>
                {formatVolume(stockInfo.volume)}
              </span>
            </div>
            <div className={styles.statItem}>
              <span className={styles.statLabel}>成交额</span>
              <span className={styles.statValue}>
                {formatVolume(stockInfo.amount)}
              </span>
            </div>
            <div className={styles.statItem}>
              <span className={styles.statLabel}>换手率</span>
              <span className={styles.statValue}>
                {formatNumber(stockInfo.turnover)}%
              </span>
            </div>
            <div className={styles.statItem}>
              <span className={styles.statLabel}>市值</span>
              <span className={styles.statValue}>
                {formatMarketCap(stockInfo.market_cap)}
              </span>
            </div>
          </div>
        </div>
      )}

      <div className={styles.periodSelector}>
        {[
          { key: "daily", label: "日线" },
          { key: "weekly", label: "周线" },
          { key: "monthly", label: "月线" },
        ].map((p) => (
          <button
            key={p.key}
            className={period === p.key ? styles.periodActive : ""}
            onClick={() => changePeriod(p.key)}
          >
            {p.label}
          </button>
        ))}

        {/* 数据范围选择 */}
        <div style={{ display: "flex", gap: "8px", marginLeft: "auto" }}>
          {[20, 60, 180, chartData.length].map((days) => (
            <button
              key={days}
              className={dataRange === days ? styles.periodActive : ""}
              onClick={() => setDataRange(days)}
            >
              {days === chartData.length ? "全部" : `${days}天`}
            </button>
          ))}
        </div>

        {/* 信号显示开关 */}
        <button
          className={showSignals ? styles.periodActive : ""}
          onClick={() => setShowSignals(!showSignals)}
          style={{ marginLeft: "8px" }}
        >
          {showSignals ? "📊 信号：开" : "📊 信号：关"}
        </button>
      </div>

      {error && (
        <div className={styles.errorMessage}>
          <Activity size={16} />
          <span>{error}</span>
        </div>
      )}

      <div className={styles.chartContainer}>
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart
            data={chartData.slice(-dataRange)}
            margin={{ top: 20, right: 30, left: 20, bottom: 20 }}
          >
            <XAxis
              dataKey="date"
              stroke="#8b8b9a"
              tick={{ fontSize: 12 }}
              tickLine={false}
              type="category"
              allowDuplicatedCategory={false}
            />
            <YAxis
              yAxisId="price"
              orientation="right"
              stroke="#8b8b9a"
              tick={{ fontSize: 12 }}
              tickLine={false}
              domain={[minPrice, maxPrice]}
            />
            <Tooltip content={<CustomTooltip />} />

            {showSignals && (
              <>
                {/* 神奇五线信号 - 多头排列（绿色 B） */}
                <Scatter
                  yAxisId="price"
                  data={chartData.filter((_: any, i: number) =>
                    magicFiveSignals.some(
                      (s) =>
                        s.date === chartData[i]?.date && s.type === "bullish"
                    )
                  )}
                  fill="#00d4aa"
                  shape={() => (
                    <text
                      fontSize="12"
                      fill="#00d4aa"
                      textAnchor="middle"
                      alignmentBaseline="middle"
                    >
                      B
                    </text>
                  )}
                />

                {/* 神奇五线信号 - 空头排列（红色 S） */}
                <Scatter
                  yAxisId="price"
                  data={chartData.filter((_: any, i: number) =>
                    magicFiveSignals.some(
                      (s) =>
                        s.date === chartData[i]?.date && s.type === "bearish"
                    )
                  )}
                  fill="#ff4d4d"
                  shape={() => (
                    <text
                      fontSize="12"
                      fill="#ff4d4d"
                      textAnchor="middle"
                      alignmentBaseline="middle"
                    >
                      S
                    </text>
                  )}
                />

                {/* 神奇九转信号 - 买入（绿色数字） */}
                <Scatter
                  yAxisId="price"
                  data={chartData.filter((_: any, i: number) =>
                    tdSignals.some(
                      (s) => s.date === chartData[i]?.date && s.type === "buy"
                    )
                  )}
                  fill="#00d4aa"
                  shape={(props: any) => {
                    const signal = tdSignals.find(
                      (s) => s.date === props.payload?.date
                    );
                    return (
                      <text
                        fontSize="10"
                        fill="#00d4aa"
                        textAnchor="middle"
                        alignmentBaseline="middle"
                        dy={signal?.count === 9 ? -15 : -10}
                      >
                        {signal?.count || ""}
                      </text>
                    );
                  }}
                />

                {/* 神奇九转信号 - 卖出（红色数字） */}
                <Scatter
                  yAxisId="price"
                  data={chartData.filter((_: any, i: number) =>
                    tdSignals.some(
                      (s) => s.date === chartData[i]?.date && s.type === "sell"
                    )
                  )}
                  fill="#ff4d4d"
                  shape={(props: any) => {
                    const signal = tdSignals.find(
                      (s) => s.date === props.payload?.date
                    );
                    return (
                      <text
                        fontSize="10"
                        fill="#ff4d4d"
                        textAnchor="middle"
                        alignmentBaseline="middle"
                        dy={signal?.count === 9 ? 15 : 10}
                      >
                        {signal?.count || ""}
                      </text>
                    );
                  }}
                />
              </>
            )}

            <Bar
              yAxisId="price"
              dataKey="close"
              barSize={8}
              shape={(props: any) => (
                <Candlestick
                  {...props}
                  minPrice={minPrice}
                  maxPrice={maxPrice}
                  priceRange={priceRange}
                />
              )}
            />
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="ma5"
              stroke="#ff6b6b"
              strokeWidth={1}
              dot={false}
              name="MA5"
            />
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="ma10"
              stroke="#ffa94d"
              strokeWidth={1}
              dot={false}
              name="MA10"
            />
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="ma20"
              stroke="#69db7c"
              strokeWidth={1}
              dot={false}
              name="MA20"
            />
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="ma30"
              stroke="#74c0fc"
              strokeWidth={1}
              dot={false}
              name="MA30"
            />
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="ma60"
              stroke="#da77f2"
              strokeWidth={1}
              dot={false}
              name="MA60"
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      <div className={styles.dataInfo}>
        <span>
          数据更新时间:{" "}
          {stockInfo?.update_time
            ? new Date(stockInfo.update_time).toLocaleString()
            : "--"}
        </span>
        <span>共 {klineData.length} 条 K 线数据</span>
        <span>数据来源: AkShare</span>
      </div>
    </div>
  );
}
