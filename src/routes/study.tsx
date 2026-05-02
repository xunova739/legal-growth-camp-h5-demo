import { createFileRoute, Link } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { TabBar } from "@/components/TabBar";
import { COURSES } from "@/lib/mock-data";
import { Search } from "lucide-react";

export const Route = createFileRoute("/study")({
  component: StudyPage,
});

const TABS = ["全部", "校园", "网络", "出行", "权益"];

function StudyPage() {
  return (
    <PhoneFrame>
      <header className="bg-brand-gradient px-4 pt-5 pb-6 text-brand-foreground">
        <h1 className="text-xl font-extrabold">普法学习</h1>
        <p className="mt-1 text-xs text-white/85">分龄精选课程，跟着小秦小漫一起学</p>
        <div className="mt-3 flex items-center gap-2 rounded-full bg-white/95 px-4 py-2.5 text-sm text-muted-foreground">
          <Search className="size-4" />
          <span>搜索课程，例如 校园安全</span>
        </div>
      </header>

      <div className="sticky top-0 z-20 -mt-3 bg-background pt-3">
        <div className="no-scrollbar flex gap-2 overflow-x-auto px-4 pb-2">
          {TABS.map((t, i) => (
            <button
              key={t}
              className={`shrink-0 rounded-full px-4 py-1.5 text-xs font-medium ${
                i === 0 ? "bg-brand text-brand-foreground shadow-soft" : "bg-brand-soft text-brand"
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      <section className="space-y-3 px-4 pt-2">
        {COURSES.map((c) => (
          <Link
            key={c.id}
            to="/study/$courseId"
            params={{ courseId: c.id }}
            className="block overflow-hidden rounded-2xl border border-brand-soft bg-card shadow-card active:scale-[0.99]"
          >
            <div className="flex">
              <div
                className={`flex w-24 shrink-0 items-center justify-center text-5xl ${colorBg(c.color)}`}
              >
                {c.emoji}
              </div>
              <div className="flex-1 p-3">
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-bold text-foreground">{c.title}</h3>
                  {c.tag && (
                    <span className="rounded-full bg-pink-soft px-1.5 py-0.5 text-[10px] text-pink-foreground">{c.tag}</span>
                  )}
                </div>
                <p className="mt-0.5 text-xs text-muted-foreground">{c.subtitle}</p>
                <div className="mt-2 flex items-center justify-between">
                  <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
                    <span>📚 {c.lessons} 课</span>
                    <span>⏱ {c.duration}</span>
                  </div>
                  <span className="rounded-full bg-brand-soft px-2 py-0.5 text-[10px] font-medium text-brand">
                    {c.difficulty}
                  </span>
                </div>
              </div>
            </div>
          </Link>
        ))}
      </section>

      <TabBar />
    </PhoneFrame>
  );
}

function colorBg(c: string) {
  return {
    blue: "bg-brand-soft",
    pink: "bg-pink-soft",
    gold: "bg-gold-soft",
    green: "bg-success-soft",
  }[c] ?? "bg-brand-soft";
}
