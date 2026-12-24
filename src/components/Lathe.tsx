"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { useReducedMotion } from "@/hooks/useReducedMotion";
import { CUTS, FILM_END } from "@/lib/lathe";

const url = (dir: string, i: number) =>
  `${dir}/${String(i + 1).padStart(4, "0")}.webp`;

/**
 * The Blender lathe, cut by scrolling. Frames load coarse to fine, so an early
 * scroll shows a rougher version instead of a blank one.
 */
export function Lathe({ children }: { children: ReactNode }) {
  const section = useRef<HTMLElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const reduced = useReducedMotion();

  useEffect(() => {
    const sec = section.current!;
    const cv = canvas.current!;
    const ctx = cv.getContext("2d")!;
    const set = matchMedia("(max-aspect-ratio: 1/1)").matches ? CUTS.tall : CUTS.wide;
    const frames: (HTMLImageElement | undefined)[] = new Array(set.count);
    let raf = 0;
    let dead = false;
    let drawn = -1;

    const progress = () => {
      const travel = sec.offsetHeight - innerHeight;
      return travel <= 0 ? 0 : Math.min(1, Math.max(0, -sec.getBoundingClientRect().top / travel));
    };
    const nearest = (i: number) => {
      for (let d = 0; d < set.count; d++) {
        if (frames[i - d]) return i - d;
        if (frames[i + d]) return i + d;
      }
      return -1;
    };
    const draw = () => {
      raf = 0;
      const p = reduced ? 0 : progress();
      sec.style.setProperty("--p", p.toFixed(4));
      const i = nearest(Math.round(Math.min(1, p / FILM_END) * (set.count - 1)));
      if (i < 0 || i === drawn) return;
      drawn = i;
      const im = frames[i]!;
      const k = Math.max(cv.width / im.naturalWidth, cv.height / im.naturalHeight);
      const w = im.naturalWidth * k;
      const h = im.naturalHeight * k;
      ctx.drawImage(im, (cv.width - w) / 2, (cv.height - h) / 2, w, h);
    };
    const queue = () => {
      if (!raf) raf = requestAnimationFrame(draw);
    };
    const size = () => {
      const r = Math.min(devicePixelRatio || 1, 2);
      cv.width = cv.clientWidth * r;
      cv.height = cv.clientHeight * r;
      drawn = -1;
      queue();
    };
    const load = (i: number) =>
      new Promise<void>((done) => {
        const im = new Image();
        im.src = url(set.dir, i);
        im.decode().then(
          () => {
            if (dead) return done();
            frames[i] = im;
            queue();
            done();
          },
          () => done(),
        );
      });

    (async () => {
      if (reduced) return load(0);
      await load(0);
      // the empty last frame comes early: the page draws its own rod over it
      const order = [set.count - 1];
      const seen = new Set([0, set.count - 1]);
      for (const step of [16, 8, 4, 2, 1])
        for (let i = 0; i < set.count; i += step)
          if (!seen.has(i)) {
            seen.add(i);
            order.push(i);
          }
      const worker = async () => {
        while (order.length && !dead) await load(order.shift()!);
      };
      await Promise.all(Array.from({ length: 6 }, worker));
    })();

    size();
    addEventListener("scroll", queue, { passive: true });
    addEventListener("resize", size);
    return () => {
      dead = true;
      cancelAnimationFrame(raf);
      removeEventListener("scroll", queue);
      removeEventListener("resize", size);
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
