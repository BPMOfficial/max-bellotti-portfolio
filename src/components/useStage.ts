"use client";

import { useEffect, useRef, useState } from "react";
import type { Stage, StageOptions } from "@/lib/stage";
import { useNear } from "@/hooks/useNear";

/** Loads three.js and the model only when the section is close. */
export function useStage(opts: StageOptions) {
  const [host, near, visible] = useNear<HTMLDivElement>();
  const stage = useRef<Stage | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!near || !host.current) return;
    const el = host.current;
    let dead = false;
    (async () => {
      try {
        const { Stage } = await import("@/lib/stage");
        if (dead) return;
        const s = new Stage(el, opts);
        stage.current = s;
        await s.load();
        if (!dead) setReady(true);
      } catch {
        // no WebGL, or the model failed: the poster stays up
        stage.current?.dispose();
        stage.current = null;
      }
    })();
    return () => {
      dead = true;
      stage.current?.dispose();
      stage.current = null;
      setReady(false);
    };
  }, [near, host, opts]);

  useEffect(() => {
    stage.current?.setActive(ready && visible);
  }, [ready, visible]);

  return { host, stage, ready, visible };
}
