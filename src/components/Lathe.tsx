"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { useReducedMotion } from "@/hooks/useReducedMotion";
import { FILM_END } from "@/lib/lathe";
import { currentCut, followPlayhead } from "@/lib/playhead";

const url = (dir: string, i: number) =>
  `${dir}/${String(i + 1).padStart(4, "0")}.webp`;

/** Frames kept decoded on each side of the playhead, and all along the film. */
const NEAR = 20;
const ANCHOR = 24;

/**
 * The Blender lathe, cut by scrolling. Frames load coarse to fine, so an early
 * scroll shows a rougher version instead of a blank one. Only the frames around
 * the playhead stay decoded; the rest wait as small files.
 */
export function Lathe({ children }: { children: ReactNode }) {
  const section = useRef<HTMLElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const reduced = useReducedMotion();

  useEffect(() => {
    const sec = section.current!;
    const cv = canvas.current!;
    const ctx = cv.getContext("2d", { alpha: false })!;
    const set = currentCut();
    const last = set.count - 1;
    const files: (Blob | undefined)[] = new Array(set.count);
    const ready = new Map<number, ImageBitmap>();
    const busy = new Set<number>();
    let dead = false;
    let pos = 0; // the playhead, in frames
    let drawn = "";

    const paint = (im: ImageBitmap, alpha: number) => {
      const k = Math.max(cv.width / im.width, cv.height / im.height);
      ctx.globalAlpha = alpha;
      ctx.drawImage(im, (cv.width - im.width * k) / 2, (cv.height - im.height * k) / 2, im.width * k, im.height * k);
    };
    const draw = () => {
      const lo = Math.floor(pos);
      const f = pos - lo;
      const mix = f * f * (3 - 2 * f);
      // between two frames, show some of each; the last one is empty and never mixes
      if (mix > 0.02 && mix < 0.98 && lo + 1 < last && ready.has(lo) && ready.has(lo + 1)) {
        const key = `${lo}+${mix.toFixed(2)}`;
        if (key === drawn) return;
        drawn = key;
        paint(ready.get(lo)!, 1);
        paint(ready.get(lo + 1)!, mix);
        return;
      }
      const want = Math.round(pos);
      let best = -1;
      for (const i of ready.keys())
        if (best < 0 || Math.abs(i - want) < Math.abs(best - want)) best = i;
      if (best < 0 || String(best) === drawn) return;
      drawn = String(best);
      paint(ready.get(best)!, 1);
    };

    const keep = (i: number) => i % ANCHOR === 0 || i === last || Math.abs(i - pos) <= NEAR;
    const decode = () => {
      if (dead) return;
      for (const [i, im] of ready)
        if (!keep(i)) {
          im.close();
          ready.delete(i);
        }
      while (busy.size < 4) {
        let next = -1;
        for (let i = 0; i <= last; i++)
          if (files[i] && !ready.has(i) && !busy.has(i) && keep(i) && (next < 0 || Math.abs(i - pos) < Math.abs(next - pos)))
            next = i;
        if (next < 0) return;
        const i = next;
        busy.add(i);
        createImageBitmap(files[i]!)
          .then(
            (im) => {
              if (dead) return im.close();
              ready.set(i, im);
              draw();
            },
            () => {
              files[i] = undefined;
            },
          )
          .finally(() => {
            busy.delete(i);
            decode();
          });
      }
    };
    const load = async (i: number) => {
      try {
        const r = await fetch(url(set.dir, i));
        if (!r.ok || dead) return;
        files[i] = await r.blob();
        decode();
      } catch {
        // a missing frame is covered by its neighbours
      }
    };

    (async () => {
      await load(0);
      if (reduced) return;
      // the empty last frame comes early: the page draws its own rod over it
      const order = [last];
      const seen = new Set([0, last]);
      for (const step of [24, 12, 6, 3, 1])
        for (let i = 0; i < set.count; i += step)
          if (!seen.has(i)) {
            seen.add(i);
            order.push(i);
          }
      const worker = async () => {
        while (order.length && !dead) await load(order.shift()!);
      };
      await Promise.all(Array.from({ length: 8 }, worker));
    })();

    const size = () => {
      const r = Math.min(devicePixelRatio || 1, 2);
      cv.width = cv.clientWidth * r;
      cv.height = cv.clientHeight * r;
      drawn = "";
      draw();
    };
    size();
    addEventListener("resize", size);
    const stop = followPlayhead((p) => {
      if (reduced) p = 0;
      sec.style.setProperty("--p", p.toFixed(4));
      pos = Math.min(1, p / FILM_END) * last;
      decode();
      draw();
    });
    return () => {
      dead = true;
      stop();
      removeEventListener("resize", size);
      ready.forEach((im) => im.close());
    };
  }, [reduced]);

  return (
    <section
      ref={section}
      id="top"
      className={reduced ? "relative h-[100svh]" : "relative h-[290svh]"}
    >
      <div className="sticky top-0 h-[100svh] overflow-hidden">
        <canvas
          ref={canvas}
          role="img"
          aria-label="A manual lathe turning and threading the end of a steel rod."
          className="absolute inset-0 h-full w-full"
        />
        {children}
      </div>
    </section>
  );
}
