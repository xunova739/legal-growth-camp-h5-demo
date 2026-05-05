import type { ReactNode } from "react";

/** 手机仿小程序容器：居中、最大宽度 480、底部留出 Tab 高度 */
export function PhoneFrame({
  children,
  withTabBar = true,
}: {
  children: ReactNode;
  withTabBar?: boolean;
}) {
  return (
    <div className="min-h-screen bg-coast">
      <div className="mx-auto min-h-screen w-full max-w-[480px] bg-background shadow-2xl">
        <div className={withTabBar ? "pb-24" : ""}>{children}</div>
      </div>
    </div>
  );
}
