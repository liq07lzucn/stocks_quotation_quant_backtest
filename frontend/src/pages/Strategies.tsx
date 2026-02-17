import { useState } from "react";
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

const mockStrategies: Strategy[] = [
  {
    id: "1",
    name: "TD Sequential",
    type: "神奇九转",
    status: "running",
    signals: 156,
    lastRun: "2024-01-15 14:30",
    params: { setupPeriod: 9, comparisonPeriod: 4 },
  },
  {
    id: "2",
    name: "RSI Expert",
    type: "RSI专家",
    status: "running",
    signals: 89,
    lastRun: "2024-01-15 14:25",
    params: { rsiPeriod: 14, overbought: 70, oversold: 30 },
  },
  {
    id: "3",
    name: "Magic Five Lines",
    type: "五线谱",
    status: "stopped",
    signals: 0,
    lastRun: "2024-01-14 16:00",
    params: { ma5: 5, ma10: 10, ma20: 20 },
  },
];

export function Strategies() {
  const [strategies, setStrategies] = useState(mockStrategies);
  const [showAdd, setShowAdd] = useState(false);

  const toggleStatus = (id: string) => {
    setStrategies(
      strategies.map((s) =>
        s.id === id
          ? { ...s, status: s.status === "running" ? "stopped" : "running" }
          : s
      )
    );
  };

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <div>
          <h1 className={styles.title}>策略管理</h1>
          <p className={styles.subtitle}>配置和运行量化交易策略</p>
        </div>
        <div className={styles.actions}>
          <button className={styles.btnSecondary}>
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
