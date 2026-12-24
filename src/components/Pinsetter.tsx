"use client";

import Image from "next/image";
import { useState } from "react";
import type { StageOptions } from "@/lib/stage";
import { useStage } from "./useStage";

const OPTS: StageOptions = {
  url: "/models/pinsetter.glb",
  clip: "cycle",
  span: 2.6,
  swing: 0.45,
  exposure: 1.05,
  wide: { position: [2.75, 1.6, 4.3], target: [-0.05, 0.84, 0.12], fov: 28.5 },
  tall: { position: [2.6, 1.9, 6.1], target: [0.16, 0.82, -0.25], fov: 31 },
};

/** Stage starts in seconds; they match blender/pinsetter/common.py. */
const STAGES = [
  { at: 0, label: "First ball" },
  { at: 1.65, label: "Sweep comes down" },
  { at: 2.3, label: "Table lifts what stands" },
  { at: 4.15, label: "Sweep clears the rest" },
  { at: 5.7, label: "Pins go back down" },
  { at: 7.8, label: "Distributor fills the cups" },
  { at: 11.9, label: "New rack goes down" },
  { at: 14.2, label: "Ready" },
];

export function Pinsetter() {
  const { host, stage, ready } = useStage(OPTS);
  const [running, setRunning] = useState(false);
  const [now, setNow] = useState(0);
  const [frames, setFrames] = useState(0);

  const bowl = () => {
    setRunning(true);
    stage.current?.play(
      (t) => setNow(STAGES.findLastIndex((s) => t >= s.at)),
      () => {
        setRunning(false);
        setFrames((f) => f + 1);
      },
    );
  };

  return (
    <div className="relative">
      <div ref={host} className="relative h-[72svh] min-h-[420px] md:h-[clamp(480px,80svh,860px)] w-full cursor-grab active:cursor-grabbing">
        <Image
          src="/models/pinsetter-poster.webp"
          alt="Cutaway 3D model of a bowling pinsetter: ten pins on the deck, the spotting table and amber distributor arm above, the pin elevator behind."
          fill
          sizes="100vw"
          className={`object-contain transition-opacity duration-500 ${ready ? "opacity-0" : ""}`}
        />
      </div>
      <div className="gutter pointer-events-none absolute right-0 bottom-6 flex flex-col items-end gap-3 text-right">
        <p aria-live="polite" className="h-7 text-[19px] text-chalk">
          {running ? STAGES[now]?.label : frames ? `Frames bowled: ${frames}` : ""}
        </p>
        <button type="button" onClick={bowl} disabled={!ready || running} className="btn btn-hot pointer-events-auto">
          {frames ? "Bowl again" : "Bowl"}
        </button>
      </div>
    </div>
  );
}
