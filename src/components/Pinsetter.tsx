"use client";

import Image from "next/image";
import { useState } from "react";
import type { StageOptions } from "@/lib/stage";
import { useStage } from "./useStage";

const OPTS: StageOptions = {
  url: "/models/pinsetter.glb",
  clip: "cycle",
  span: 2.6,
  swing: 0.7,
  wide: { position: [2.6, 1.9, 3.6], target: [0, 0.75, -0.4], fov: 34 },
  tall: { position: [2.4, 2.1, 4.6], target: [0, 0.8, -0.4], fov: 42 },
};

/** Stage starts in seconds; set from the exported clip. */
const STAGES = [
  { at: 0, label: "First ball" },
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
      <div ref={host} className="relative h-[clamp(420px,84svh,860px)] w-full cursor-grab active:cursor-grabbing">
        <Image
          src="/models/pinsetter-poster.webp"
          alt="Cutaway 3D model of a bowling pinsetter: ten pins on the deck, the spotting table above, the pin elevator behind."
          fill
          sizes="100vw"
          className={`object-contain transition-opacity duration-500 ${ready ? "opacity-0" : ""}`}
        />
      </div>
      <div className="pointer-events-none absolute inset-x-0 bottom-6 flex flex-col items-center gap-3">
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
