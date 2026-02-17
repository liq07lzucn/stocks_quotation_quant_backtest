import { useState, useEffect } from "react";
import { Play, Pause, Settings, Trash2, Plus, RefreshCw } from "lucide-react";
import styles from "./Strategies.module.css";

interface Strategy {
  id: string;
  name: string;
  type: string;
  status: "running" | "stopped";
  signals: number;
  lastRun: string;
  params: Record<string, number>;
}

export function Strategies() {
  const [strategies, setStrategies] = useState<Strategy[]>([]);
  const [showAdd, setShowAdd] = useState(false);
  const [loading, setLoading] = useState(true);

  if (loading) {
    return (
      <div
        className={styles.page}
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          height: "50vh",
        }}
      >
        <div style={{ color: "#00d4aa" }}>加载中...</div>
      </div>
    );
  }

  useEffect(() => {
    fetchStrategies();
  }, []);

  const fetchStrategies = async () => {
    try {
      setLoading(true);
      const res = await fetch("/api/strategies");
      const data = await res.json();

      // Transform API data to component format
      setStrategies(
        data.map((s: any) => ({
          id: s.id,
          name: s.name,
          type: s.type,
          status: s.status || "stopped",
          signals: s.signalCount || 0,
          lastRun: s.last_run
            ? new Date(s.last_run).toLocaleString("zh-CN")
            : "未运行",
          params: s.params || {},
        }))
      );
    } catch (error) {
      console.error("Failed to fetch strategies:", error);
      // Use default strategies on error
      setStrategies([
        {
          id: "td_sequential",
          name: "TD Sequential",
          type: "神奇九转",
          status: "stopped",
          signals: 0,
          lastRun: "未运行",
          params: { setupPeriod: 9, comparisonPeriod: 4 },
        },
        {
          id: "rsi_expert",
          name: "RSI Expert",
          type: "RSI专家",
          status: "stopped",
          signals: 0,
          lastRun: "未运行",
          params: { rsiPeriod: 14, overbought: 70, oversold: 30 },
        },
        {
          id: "magic_five_lines",
          name: "Magic Five Lines",
          type: "五线谱",
          status: "stopped",
          signals: 0,
          lastRun: "未运行",
          params: { ma5: 5, ma10: 10, ma20: 20 },
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const toggleStatus = async (id: string) => {
    const strategy = strategies.find((s) => s.id === id);
    if (!strategy) return;

    const newStatus = strategy.status === "running" ? "stopped" : "running";

    try {
      const res = await fetch(`/api/strategies/${id}/status`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: newStatus }),
      });

      if (res.ok) {
        setStrategies(
          strategies.map((s) => (s.id === id ? { ...s, status: newStatus } : s))
        );
      }
    } catch (error) {
      console.error("Failed to update strategy status:", error);
    }
  };

  const runStrategy = async (id: string) => {
    try {
      const res = await fetch(`/api/strategies/${id}/run`, {
        method: "POST",
      });

      if (res.ok) {
        const data = await res.json();
        alert(`策略已执行: ${data.message}`);
        fetchStrategies();
      }
    } catch (error) {
      console.error("Failed to run strategy:", error);
    }
  };

  const runAllStrategies = async () => {
    for (const strategy of strategies) {
      if (strategy.status === "running") {
        await runStrategy(strategy.id);
      }
    }
  };

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <div>
          <h1 className={styles.title}>策略管理</h1>
          <p className={styles.subtitle}>配置和运行量化交易策略</p>
        </div>
        <div className={styles.actions}>
          <button className={styles.btnSecondary} onClick={runAllStrategies}>
            <RefreshCw size={16} />
            批量运行
          </button>
          <button
            className={styles.btnPrimary}
            onClick={() => setShowAdd(true)}
          >
            <Plus size={16} />
            新增策略
          </button>
        </div>
      </header>

      <div className={styles.strategyList}>
        {strategies.map((strategy) => (
          <div key={strategy.id} className={styles.strategyCard}>
            <div className={styles.strategyHeader}>
              <div className={styles.strategyInfo}>
                <h3 className={styles.strategyName}>{strategy.name}</h3>
                <span className={styles.strategyType}>{strategy.type}</span>
              </div>
              <div
                className={`${styles.status} ${
                  strategy.status === "running"
                    ? styles.statusRunning
                    : styles.statusStopped
                }`}
              >
                {strategy.status === "running" ? "运行中" : "已停止"}
              </div>
            </div>

            <div className={styles.strategyStats}>
              <div className={styles.strategyStat}>
                <span className={styles.statLabel}>信号数</span>
                <span className={styles.statValue}>{strategy.signals}</span>
              </div>
              <div className={styles.strategyStat}>
                <span className={styles.statLabel}>最后运行</span>
                <span className={styles.statValue}>{strategy.lastRun}</span>
              </div>
            </div>

            <div className={styles.params}>
              <span className={styles.paramsLabel}>参数</span>
              <div className={styles.paramsList}>
                {Object.entries(strategy.params).map(([key, value]) => (
                  <span key={key} className={styles.param}>
                    {key}: {value}
                  </span>
                ))}
              </div>
            </div>

            <div className={styles.strategyActions}>
              <button
                className={`${styles.actionBtn} ${styles.actionPlay}`}
                onClick={() => toggleStatus(strategy.id)}
              >
                {strategy.status === "running" ? (
                  <Pause size={16} />
                ) : (
                  <Play size={16} />
                )}
                {strategy.status === "running" ? "暂停" : "启动"}
              </button>
              <button className={styles.actionBtn}>
                <Settings size={16} />
                配置
              </button>
              <button className={`${styles.actionBtn} ${styles.actionDanger}`}>
                <Trash2 size={16} />
                删除
              </button>
            </div>
          </div>
        ))}
      </div>

      {showAdd && (
        <div className={styles.modal}>
          <div className={styles.modalContent}>
            <h2>新增策略</h2>
            <p className={styles.modalSubtitle}>选择要添加的策略类型</p>
            <div className={styles.strategyTypes}>
              <button className={styles.strategyTypeCard}>
                <span className={styles.typeName}>TD Sequential</span>
                <span className={styles.typeDesc}>神奇九转策略</span>
              </button>
              <button className={styles.strategyTypeCard}>
                <span className={styles.typeName}>RSI Expert</span>
                <span className={styles.typeDesc}>RSI专家系统</span>
              </button>
              <button className={styles.strategyTypeCard}>
                <span className={styles.typeName}>Magic Five Lines</span>
                <span className={styles.typeDesc}>神奇五线谱</span>
              </button>
            </div>
            <div className={styles.modalActions}>
              <button
                className={styles.btnSecondary}
                onClick={() => setShowAdd(false)}
              >
                取消
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
