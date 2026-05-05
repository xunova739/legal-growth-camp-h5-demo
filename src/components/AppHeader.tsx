import { useNavigate } from "@tanstack/react-router";
import { ChevronLeft } from "lucide-react";
import type { ReactNode } from "react";

export function AppHeader({
  title,
  right,
  onBack,
  variant = "light",
}: {
  title: string;
  right?: ReactNode;
  onBack?: () => void;
  variant?: "light" | "brand";
}) {
  const navigate = useNavigate();
  const isBrand = variant === "brand";
  return (
    <header
      className={`sticky top-0 z-30 flex h-14 items-center justify-between px-4 ${
        isBrand ? "bg-brand-gradient text-brand-foreground" : "bg-background/90 backdrop-blur"
      }`}
    >
      <button
        onClick={() => (onBack ? onBack() : navigate({ to: "/home" }))}
        className={`flex size-9 items-center justify-center rounded-full ${
          isBrand ? "bg-white/20 text-white" : "bg-brand-soft text-brand"
        }`}
        aria-label="返回"
      >
        <ChevronLeft className="size-5" />
      </button>
      <h1 className={`text-base font-semibold ${isBrand ? "text-white" : "text-foreground"}`}>
        {title}
      </h1>
      <div className="flex min-w-9 items-center justify-end">{right}</div>
    </header>
  );
}
