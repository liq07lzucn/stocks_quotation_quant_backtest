import { Save, Database, Bell, Key } from "lucide-react";
import styles from "./Settings.module.css";

export function Settings() {
  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <h1 className={styles.title}>设置</h1>
        <p className={styles.subtitle}>系统配置和管理</p>
      </header>

      <div className={styles.sections}>
        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <Database size={20} />
            <h2>数据库配置</h2>
          </div>
          <div className={styles.field}>
            <label>MongoDB 连接地址</label>
            <input
              type="text"
              defaultValue="mongodb://localhost:27017/stocks"
            />
          </div>
          <div className={styles.field}>
            <label>数据库名称</label>
            <input type="text" defaultValue="stocks" />
          </div>
        </section>

        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <Key size={20} />
            <h2>API 密钥</h2>
          </div>
          <div className={styles.field}>
            <label>Tushare Token</label>
            <input type="password" defaultValue="your_token_here" />
          </div>
        </section>

        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <Bell size={20} />
            <h2>通知设置</h2>
          </div>
          <div className={styles.checkbox}>
            <input type="checkbox" id="emailNotify" defaultChecked />
            <label htmlFor="emailNotify">邮件通知策略信号</label>
          </div>
          <div className={styles.checkbox}>
            <input type="checkbox" id="webhookNotify" />
            <label htmlFor="webhookNotify">启用 Webhook 推送</label>
          </div>
        </section>

        <div className={styles.actions}>
          <button className={styles.saveBtn}>
            <Save size={16} />
            保存配置
          </button>
        </div>
      </div>
    </div>
  );
}
