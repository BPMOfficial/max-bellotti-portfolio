"use client";

import { useEffect, useRef, useState } from "react";
import { useNear } from "@/hooks/useNear";
import { useReducedMotion } from "@/hooks/useReducedMotion";

/** Silent gameplay loop. Loads when close, plays only on screen. */
export function Clip({ alt }: { alt: string }) {
  const [box, near, visible] = useNear<HTMLDivElement>();
  const video = useRef<HTMLVideoElement>(null);
  const reduced = useReducedMotion();
  const [wants, setWants] = useState<boolean | null>(null);
  const play = visible && (wants ?? !reduced);

  useEffect(() => {
    const v = video.current;
    if (!v) return;
    if (play) v.play().catch(() => {});
    else v.pause();
  }, [play, near]);

  return (
    <div ref={box} className="absolute inset-0">
      <video
        ref={video}
        muted
        loop
        playsInline
        preload="none"
        poster="/video/forsaken.jpg"
        aria-label={alt}
        className="h-full w-full object-cover"
      >
        {near && (
          <>
            <source src="/video/forsaken-720.mp4" type="video/mp4" media="(max-width: 768px)" />
            <source src="/video/forsaken-1280.mp4" type="video/mp4" />
          </>
        )}
      </video>
      <button
        type="button"
        onClick={() => setWants(!(wants ?? !reduced))}
        aria-label={(wants ?? !reduced) ? "Pause gameplay" : "Play gameplay"}
        className="round absolute right-[clamp(2rem,3.2vw,3.5rem)] top-4 z-10 bg-ground/50"
      >
        {(wants ?? !reduced) ? "❚❚" : "▶"}
      </button>
    </div>
  );
}
