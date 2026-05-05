import { Link, useLocation } from "@tanstack/react-router";
import { Home, BookOpen, Target, Star, User } from "lucide-react";

const TABS = [
  { to: "/home", label: "首页", icon: Home },
  { to: "/study", label: "学习", icon: BookOpen },
  { to: "/challenge", label: "挑战", icon: Target },
  { to: "/growth", label: "成长", icon: Star },
  { to: "/profile", label: "我的", icon: User },
] as const;

export function TabBar() {
  const { pathname } = useLocation();
  return (
    <nav className="fixed bottom-0 left-1/2 z-40 w-full max-w-[480px] -translate-x-1/2 border-t border-brand-soft bg-background/95 backdrop-blur">
      <ul className="grid grid-cols-5 px-2 pt-2 pb-[max(0.5rem,env(safe-area-inset-bottom))]">
        {TABS.map(({ to, label, icon: Icon }, index) => {
          const active = pathname === to || (to === "/home" && pathname === "/");
          const isMiddle = index === 2; // 挑战是中间项（第3个，index=2）
          return (
            <li key={to}>
              <Link
                to={to}
                className={`flex flex-col items-center gap-1 rounded-xl py-1.5 text-xs transition ${
                  active ? "text-brand" : "text-muted-foreground"
                } ${isMiddle ? "relative" : ""}`}
              >
                {isMiddle && (
                  <span className="absolute -top-1 left-1/2 -translate-x-1/2 size-1.5 rounded-full bg-gold" />
                )}
                <Icon
                  className={`size-5 ${active ? "stroke-[2.5]" : ""} ${isMiddle && !active ? "text-gold" : ""}`}
                />
                <span
                  className={`${active ? "font-semibold" : ""} ${isMiddle && !active ? "font-medium text-gold" : ""}`}
                >
                  {label}
                </span>
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
