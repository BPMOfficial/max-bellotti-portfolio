"use client";

import Image from "next/image";
import { useEffect, useRef, useState } from "react";
import type { StageOptions } from "@/lib/stage";
import { useReducedMotion } from "@/hooks/useReducedMotion";
import { useStage } from "./useStage";

const OPTS: StageOptions = {
  url: "/models/bayonet.glb",
  clip: "run",
  span: 1.2,
  swing: 1.1,
  exposure: 1.1,
  metal: true,
  wide: { position: [0.6, 0.42, 2.3], target: [0, -0.04, 0], fov: 28 },
  tall: { position: [0.6, 0.47, 3.1], target: [0, -0.04, 0], fov: 28 },
};

const STEPS = [
  { from: 0, label: "Cap off" },
  { from: 0.15, label: "Lift" },
  { from: 0.6, label: "Turn" },
  { from: 0.85, label: "Lock" },
];

export function CaseModel() {
  const { host, stage, ready, visible } = useStage(OPTS);
  const reduced = useReducedMotion();
  const [p, setP] = useState(0);
  const touched = useRef(false);

  // runs itself once when it first comes into view, then hands over
  useEffect(() => {
    if (!ready || !visible || touched.current || reduced) return;
    let raf = 0;
    const t0 = performance.now();
    const tick = (now: number) => {
      if (touched.current) return;
      const k = Math.min(1, (now - t0) / 5200);
      const e = k < 0.5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
      setP(e);
      if (k < 1) raf = requestAnimationFrame(tick);
      else touched.current = true;
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [ready, visible, reduced]);

  useEffect(() => {
    if (ready) stage.current?.seek(p);
  }, [p, ready, stage]);

  const step = STEPS.findLastIndex((s) => p >= s.from);

  return (
    <div>
      <div ref={host} className="relative h-[clamp(380px,66svh,720px)] w-full cursor-grab active:cursor-grabbing">
        <Image
          src="/models/bayonet-poster.webp"
          alt="The decant case in 3D: a hex aluminum body, a slotted sleeve with a red guide pin, and a glass vial."
          fill
          sizes="(max-width: 1024px) 100vw, 60vw"
          className={`object-contain transition-opacity duration-500 ${ready ? "opacity-0" : ""}`}
        />
      </div>
      <div className="mx-auto max-w-xl px-5">
        <input
          type="range"
          min={0}
          max={1000}
          value={Math.round(p * 1000)}
          disabled={!ready}
          onChange={(e) => {
            touched.current = true;
            setP(Number(e.target.value) / 1000);
          }}
          aria-label="Open the case"
          aria-valuetext={STEPS[step].label}
          className="slider w-full"
          style={{ "--v": `${p * 100}%` } as React.CSSProperties}
        />
        <ol className="relative mt-2 h-6 text-[15px]">
          {STEPS.map((s, i) => (
            <li
              key={s.label}
              className={`absolute transition-colors ${i === step ? "text-chalk" : "text-steel-dim"}`}
              style={{ left: `${s.from * 100}%` }}
            >
              {s.label}
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}
