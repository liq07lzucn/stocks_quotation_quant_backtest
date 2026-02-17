import { NavLink, Outlet } from "react-router-dom";
import { clsx } from "clsx";
import {
  LayoutDashboard,
  LineChart,
  FlaskConical,
  Settings,
  TrendingUp,
} from "lucide-react";
import styles from "./Layout.module.css";

const navItems = [
  { to: "/dashboard", icon: LayoutDashboard, label: "数据看板" },
  { to: "/stock/000001", icon: TrendingUp, label: "股票行情" },
  { to: "/strategies", icon: LineChart, label: "策略管理" },
  { to: "/backtest", icon: FlaskConical, label: "回测" },
  { to: "/settings", icon: Settings, label: "设置" },
];

export function Layout() {
  return (
    <div className={styles.layout}>
      <aside className={styles.sidebar}>
        <div className={styles.logo}>
          <span className={styles.logoIcon}>📊</span>
          <span className={styles.logoText}>Quant</span>
        </div>
        <nav className={styles.nav}>
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                clsx(styles.navItem, isActive && styles.navItemActive)
              }
            >
              <item.icon size={20} />
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
        <div className={styles.sidebarFooter}>
          <div className={styles.status}>
            <span className={styles.statusDot} />
            <span>系统正常</span>
          </div>
        </div>
      </aside>
      <main className={styles.main}>
        <Outlet />
      </main>
    </div>
  );
}
