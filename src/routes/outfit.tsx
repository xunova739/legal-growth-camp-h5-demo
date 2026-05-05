import { createFileRoute } from "@tanstack/react-router";
import { PhoneFrame } from "@/components/PhoneFrame";
import { getOutfits } from "@/lib/content-service";
import { getUnlockedOutfits, getCurrentProgress } from "@/lib/progress-service";
import blueIp from "@/assets/ip/blue-xiaoqin.png";
import pinkIp from "@/assets/ip/pink-xiaoman.png";
import { ArrowLeft, Lock } from "lucide-react";
import { Link } from "@tanstack/react-router";

export const Route = createFileRoute("/outfit")({
  component: OutfitPage,
});

function OutfitPage() {
  const allOutfits = getOutfits();
  const unlockedIds = getUnlockedOutfits();
  const progress = getCurrentProgress();

  // 按IP类型分组
  const blueOutfits = allOutfits.filter((o) => o.ipType === "blue");
  const pinkOutfits = allOutfits.filter((o) => o.ipType === "pink");

  // 计算解锁进度
  const unlockedCount = unlockedIds.length;
  const totalCount = allOutfits.length;

  return (
    <PhoneFrame withTabBar={false}>
      {/* 头部导航 */}
      <header className="sticky top-0 z-10 bg-background/95 backdrop-blur px-4 py-3 flex items-center gap-3 border-b border-border/40">
        <Link to="/growth" className="flex items-center gap-1 text-sm text-muted-foreground">
          <ArrowLeft className="size-4" />
          返回
        </Link>
        <h1 className="text-base font-bold text-foreground">我的装扮</h1>
      </header>

      {/* 进度概览 */}
      <section className="px-4 pt-4">
        <div className="rounded-2xl bg-brand-gradient p-4 text-brand-foreground">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-bold">装扮收集进度</p>
              <p className="mt-1 text-2xl font-extrabold">
                {unlockedCount}/{totalCount}
              </p>
              <p className="mt-0.5 text-[11px] text-white/80">完成课程解锁更多装扮</p>
            </div>
            <div className="flex -space-x-2">
              <img
                src={blueIp}
                alt="蓝小秦"
                width={1024}
                height={1024}
                className="size-16 object-contain drop-shadow"
              />
              <img
                src={pinkIp}
                alt="粉小漫"
                width={1024}
                height={1024}
                className="size-16 object-contain drop-shadow"
              />
            </div>
          </div>
        </div>
      </section>

      {/* 蓝小秦装扮 */}
      <section className="px-4 pt-6">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-foreground">
          <img src={blueIp} alt="" width={1024} height={1024} className="size-6 object-contain" />
          蓝小秦装扮
        </h2>
        <div className="grid grid-cols-2 gap-3">
          {blueOutfits.map((outfit) => {
            const isUnlocked = unlockedIds.includes(outfit.id) || (outfit.unlocked ?? false);
            return (
              <OutfitCard
                key={outfit.id}
                outfit={outfit}
                isUnlocked={isUnlocked}
                ipImage={blueIp}
              />
            );
          })}
        </div>
      </section>

      {/* 粉小漫装扮 */}
      <section className="px-4 pt-6 pb-6">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-foreground">
          <img src={pinkIp} alt="" width={1024} height={1024} className="size-6 object-contain" />
          粉小漫装扮
        </h2>
        <div className="grid grid-cols-2 gap-3">
          {pinkOutfits.map((outfit) => {
            const isUnlocked = unlockedIds.includes(outfit.id) || (outfit.unlocked ?? false);
            return (
              <OutfitCard
                key={outfit.id}
                outfit={outfit}
                isUnlocked={isUnlocked}
                ipImage={pinkIp}
              />
            );
          })}
        </div>
      </section>

      {/* 说明 */}
      <section className="px-4 pb-6">
        <div className="rounded-xl bg-secondary/50 p-3 text-center">
          <p className="text-[11px] text-muted-foreground">
            完成对应课程即可解锁装扮，装扮为占位展示，二期将支持角色换装功能
          </p>
        </div>
      </section>
    </PhoneFrame>
  );
}

function OutfitCard({
  outfit,
  isUnlocked,
  ipImage,
}: {
  outfit: {
    id: string;
    name: string;
    outfitName: string;
    unlockCondition: string;
    description?: string;
  };
  isUnlocked: boolean;
  ipImage: string;
}) {
  return (
    <div
      className={`rounded-2xl border p-3 ${
        isUnlocked
          ? "border-brand/40 bg-brand-soft/30"
          : "border-border/40 bg-secondary/50 opacity-70"
      }`}
    >
      {/* IP 图片 */}
      <div className="flex justify-center">
        <div
          className={`relative flex size-20 items-center justify-center rounded-xl ${
            isUnlocked ? "bg-white/80" : "bg-secondary/80"
          }`}
        >
          <img
            src={ipImage}
            alt=""
            width={1024}
            height={1024}
            className={`size-16 object-contain ${!isUnlocked && "opacity-40"}`}
          />
          {!isUnlocked && (
            <div className="absolute inset-0 flex items-center justify-center">
              <Lock className="size-6 text-muted-foreground" />
            </div>
          )}
        </div>
      </div>

      {/* 装扮名称 */}
      <p
        className={`mt-2 text-center text-sm font-medium ${isUnlocked ? "text-foreground" : "text-muted-foreground"}`}
      >
        {outfit.outfitName}
      </p>

      {/* 解锁状态 */}
      <div className="mt-1.5 text-center">
        {isUnlocked ? (
          <span className="inline-block rounded-full bg-success-soft px-2 py-0.5 text-[10px] font-medium text-success">
            已解锁
          </span>
        ) : (
          <span className="inline-block rounded-full bg-secondary px-2 py-0.5 text-[10px] text-muted-foreground">
            {outfit.unlockCondition}
          </span>
        )}
      </div>

      {/* 描述 */}
      {isUnlocked && outfit.description && (
        <p className="mt-1 text-center text-[10px] text-muted-foreground">{outfit.description}</p>
      )}
    </div>
  );
}
