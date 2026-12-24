"use client";

import Image from "next/image";
import { useRef, useState } from "react";
import type { Photo } from "@/lib/content";

type Card = Omit<Photo, "caption">;

/** Drawings as a stack of sheets: flick the top one away to see the next. */
export function Deck({ cards }: { cards: Card[] }) {
  const [top, setTop] = useState(0);
  const [dx, setDx] = useState(0);
  const [leaving, setLeaving] = useState(0);
  const [held, setHeld] = useState(false);
  const start = useRef<number | null>(null);
  const n = cards.length;

  const throwCard = (dir: number) => {
    if (leaving) return;
    setLeaving(dir);
    setTimeout(() => {
      setTop((t) => (t + 1) % n);
      setLeaving(0);
      setDx(0);
    }, 280);
  };
  const back = () => {
    if (!leaving) setTop((t) => (t - 1 + n) % n);
  };
  const release = () => {
    if (start.current === null) return;
    start.current = null;
    setHeld(false);
    if (Math.abs(dx) > 90) throwCard(Math.sign(dx));
    else setDx(0);
  };

  return (
    <div>
      <div
        role="group"
        aria-roledescription="card stack"
        aria-label={`Drawing ${top + 1} of ${n}`}
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "ArrowRight") throwCard(1);
          if (e.key === "ArrowLeft") back();
        }}
        onPointerDown={(e) => {
          if (leaving) return;
          start.current = e.clientX;
          setHeld(true);
          e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerMove={(e) => start.current !== null && setDx(e.clientX - start.current)}
        onPointerUp={release}
        onPointerCancel={release}
        className="relative aspect-[1.36] w-full cursor-grab touch-pan-y select-none active:cursor-grabbing"
      >
        {cards.map((c, i) => {
          const depth = (i - top + n) % n;
          const isTop = depth === 0;
          const shift = isTop ? (leaving ? leaving * 130 : 0) : 0;
          const d = Math.max(0, depth - (leaving ? 1 : 0));
          return (
            <div
              key={c.src}
              aria-hidden={!isTop}
              className="absolute inset-0 overflow-hidden rounded-md bg-white shadow-[0_18px_50px_rgba(0,0,0,.55)]"
              style={{
                zIndex: n - depth,
                opacity: d > 3 ? 0 : 1,
                transform: isTop
                  ? `translateX(calc(${shift}% + ${dx}px)) rotate(${(dx / 40 + leaving * 8).toFixed(2)}deg)`
                  : `translateY(${d * 14}px) scale(${1 - d * 0.035}) rotate(${d % 2 ? 1.2 * d : -0.9 * d}deg)`,
                transition:
                  held && isTop ? "none" : "transform 280ms ease-out, opacity 280ms",
              }}
            >
              <Image
                src={c.src}
                alt={c.alt}
                fill
                sizes="(max-width: 1024px) 95vw, 900px"
                draggable={false}
                className="object-contain p-3"
              />
            </div>
          );
        })}
      </div>
      <div className="mt-14 flex items-center gap-3">
        <button type="button" onClick={back} aria-label="Previous drawing" className="round">←</button>
        <button type="button" onClick={() => throwCard(1)} aria-label="Next drawing" className="round">→</button>
        <p className="ml-2 tabular-nums text-steel" aria-live="polite">
          {top + 1} / {n}
        </p>
      </div>
    </div>
  );
}
