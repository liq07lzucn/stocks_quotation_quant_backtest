import { useState, useEffect } from "react";
import { Save, Database, Bell, Key } from "lucide-react";
import styles from "./Settings.module.css";

interface Settings {
  database: {
    type: string;
    path: string;
  };
  api_keys: {
    tushare_token: string;
  };
  notifications: {
    email_enabled: boolean;
    webhook_enabled: boolean;
    webhook_url: string;
  };
}

export function Settings() {
  const [settings, setSettings] = useState<Settings>({
    database: {
      type: "tinydb",
      path: "",
    },
    api_keys: {
      tushare_token: "",
    },
    notifications: {
      email_enabled: true,
      webhook_enabled: false,
      webhook_url: "",
    },
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fetchSettings();
  }, []);

  const fetchSettings = async () => {
    try {
      setLoading(true);
      const res = await fetch("/api/settings");
      if (res.ok) {
        const data = await res.json();
        setSettings({
          database: data.database || { type: "tinydb", path: "" },
          api_keys: data.api_keys || { tushare_token: "" },
          notifications: data.notifications || {
            email_enabled: true,
            webhook_enabled: false,
            webhook_url: "",
          },
        });
      }
    } catch (error) {
      console.error("Failed to fetch settings:", error);
    } finally {
      setLoading(false);
    }
  };

  const saveSettings = async () => {
    try {
      setSaving(true);
      const res = await fetch("/api/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(settings),
      });

      if (res.ok) {
        alert("设置已保存");
      }
    } catch (error) {
      console.error("Failed to save settings:", error);
      alert("保存失败");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className={styles.page}>
        <div className={styles.header}>
          <h1 className={styles.title}>设置</h1>
          <p className={styles.subtitle}>系统配置和管理</p>
        </div>
        <div style={{ textAlign: "center", padding: "40px" }}>加载中...</div>
      </div>
    );
  }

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
            <label>数据库类型</label>
            <input
              type="text"
              value={settings.database.type}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  database: { ...settings.database, type: e.target.value },
                })
              }
            />
          </div>
          <div className={styles.field}>
            <label>数据文件路径</label>
            <input
              type="text"
              value={settings.database.path}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  database: { ...settings.database, path: e.target.value },
                })
              }
            />
          </div>
        </section>

        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <Key size={20} />
            <h2>API 密钥</h2>
          </div>
          <div className={styles.field}>
            <label>Tushare Token</label>
            <input
              type="password"
              value={settings.api_keys.tushare_token}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  api_keys: {
                    ...settings.api_keys,
                    tushare_token: e.target.value,
                  },
                })
              }
              placeholder="请输入Tushare Token"
            />
          </div>
        </section>

        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <Bell size={20} />
            <h2>通知设置</h2>
          </div>
          <div className={styles.checkbox}>
            <input
              type="checkbox"
              id="emailNotify"
              checked={settings.notifications.email_enabled}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  notifications: {
                    ...settings.notifications,
                    email_enabled: e.target.checked,
                  },
                })
              }
            />
            <label htmlFor="emailNotify">邮件通知策略信号</label>
          </div>
          <div className={styles.checkbox}>
            <input
              type="checkbox"
              id="webhookNotify"
              checked={settings.notifications.webhook_enabled}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  notifications: {
                    ...settings.notifications,
                    webhook_enabled: e.target.checked,
                  },
                })
              }
            />
            <label htmlFor="webhookNotify">启用 Webhook 推送</label>
          </div>
          {settings.notifications.webhook_enabled && (
            <div className={styles.field}>
              <label>Webhook URL</label>
              <input
                type="text"
                value={settings.notifications.webhook_url}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    notifications: {
                      ...settings.notifications,
                      webhook_url: e.target.value,
                    },
                  })
                }
                placeholder="https://example.com/webhook"
              />
            </div>
          )}
        </section>

        <div className={styles.actions}>
          <button
            className={styles.saveBtn}
            onClick={saveSettings}
            disabled={saving}
          >
            <Save size={16} />
            {saving ? "保存中..." : "保存配置"}
          </button>
        </div>
      </div>
    </div>
  );
}
