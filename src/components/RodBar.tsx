"use client";

import { useEffect, useRef } from "react";
import { FILM_END, ROD } from "@/lib/lathe";
import { currentCut, followPlayhead } from "@/lib/playhead";

const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const ease = (t: number) => t * t * (3 - 2 * t);

/**
 * The rod cut in the opening scene leaves the lathe and becomes the page's
 * scroll bar. A nut runs down its thread as you scroll and seats against the
 * shoulder at the foot of the page; click it there and it spins back to the top.
 */
export function RodBar() {
  const rod = useRef<HTMLDivElement>(null);
  const thread = useRef<HTMLDivElement>(null);
  const shank = useRef<HTMLDivElement>(null);
  const nut = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const root = document.documentElement;
    const hero = document.getElementById("top")!;
    const el = rod.current!;
    const nt = nut.current!;
    let raf = 0;
    let p = 0;
    let run = { from: 0, length: 1, heroEnd: 0, max: 1 };
    let grab: number | null = null;
    let moved = false;

    const draw = () => {
      raf = 0;
      const vw = innerWidth;
      const vh = innerHeight;
      const travel = hero.offsetHeight - vh;
      const max = root.scrollHeight - vh;
      const cut = currentCut();
      // same rounding as the film, so one takes over exactly as the other stops
      const shown = Math.round(Math.min(1, p / FILM_END) * (cut.count - 1)) === cut.count - 1;
      el.style.visibility = shown ? "visible" : "hidden";
      if (!shown) {
        root.classList.remove("seated");
        return;
      }
      const t = ease(Math.min(1, Math.max(0, (p - FILM_END) / (1 - FILM_END))));

      // where the rod stands in the last film frame, as the page crops it
      const k = Math.max(vw / cut.w, vh / cut.h);
      const fw = cut.shank * cut.w * k;
      const fx = (vw - cut.w * k) / 2 + cut.x * cut.w * k;
      const fy = (vh - cut.h * k) / 2 + cut.top * cut.h * k;
      const fh = (cut.bottom - cut.top) * cut.h * k;

      // where it stands as a scroll bar
      const small = vw < 768;
      const dw = small ? 11 : 20;
      const dx = vw - (small ? 9 : 20);
      const dy = 80;
      const dh = vh - dy - 20;

      const w = mix(fw, dw, t);
      const h = mix(fh, dh, t);
      const y = mix(fy, dy, t);
      el.style.width = `${w}px`;
      el.style.height = `${h}px`;
      el.style.transform = `translate(${mix(fx, dx, t) - w / 2}px, ${y}px)`;
      shank.current!.style.height = `${mix(fw * ROD.shank, dw * 2.6, t)}px`;
      thread.current!.style.backgroundSize = `100% ${mix(fw * ROD.pitch, small ? 3 : 4, t) * ROD.pitches}px`;

      const nh = w * ROD.nut;
      const length = h - shank.current!.offsetHeight - nh;
      const g = Math.min(1, Math.max(0, (scrollY - Math.max(travel, 0)) / Math.max(1, max - travel)));
      run = { from: y, length, heroEnd: Math.max(travel, 0), max };
      const on = Math.min(1, Math.max(0, (t - 0.55) / 0.45));
      const ny = g * length - (1 - on) * 60;
      const seated = g > 0.997;
      nt.style.opacity = String(on);
      nt.style.transform = `translateY(${ny}px)`;
      nt.style.backgroundPositionX = `${(((Math.round(ny * 1.1) % 12) + 12) % 12) * (100 / 11)}%`;
      root.classList.toggle("seated", seated);
      nt.tabIndex = seated ? 0 : -1;
      nt.setAttribute("aria-hidden", String(!seated));
    };
    const queue = () => {
      if (!raf) raf = requestAnimationFrame(draw);
    };

    const go = (clientY: number) => {
      const g = Math.min(1, Math.max(0, (clientY - run.from) / run.length));
      scrollTo({ top: run.heroEnd + g * (run.max - run.heroEnd), behavior: "instant" });
    };
    const down = (e: PointerEvent) => {
      if (e.pointerType !== "mouse" || e.button) return;
      const r = nt.getBoundingClientRect();
      const onNut = nt.contains(e.target as Node);
      grab = onNut ? e.clientY - r.top : r.height / 2;
      moved = !onNut;
      el.setPointerCapture(e.pointerId);
      e.preventDefault();
      if (!onNut) go(e.clientY - grab);
    };
    const move = (e: PointerEvent) => {
      if (grab === null) return;
      moved = true;
      go(e.clientY - grab);
    };
    const up = (e: PointerEvent) => {
      // the captured pointer never sends the nut a click of its own
      if (grab !== null && !moved && e.type === "pointerup" && root.classList.contains("seated")) back();
      grab = null;
    };
    const back = () => scrollTo({ top: 0 });
    const click = (e: MouseEvent) => {
      if (e.detail === 0 || matchMedia("(pointer: coarse)").matches) back();
    };

    root.classList.add("has-rod");
    const stop = followPlayhead((at) => {
      p = at;
      draw();
    });
    addEventListener("scroll", queue, { passive: true });
    const size = new ResizeObserver(queue);
    size.observe(root);
    size.observe(document.body);
    addEventListener("resize", queue);
    el.addEventListener("pointerdown", down);
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerup", up);
    el.addEventListener("pointercancel", up);
    nt.addEventListener("click", click);
    return () => {
      stop();
      cancelAnimationFrame(raf);
      root.classList.remove("has-rod", "seated");
      size.disconnect();
      removeEventListener("scroll", queue);
      removeEventListener("resize", queue);
      el.removeEventListener("pointerdown", down);
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerup", up);
      el.removeEventListener("pointercancel", up);
      nt.removeEventListener("click", click);
    };
  }, []);

  return (
    <div ref={rod} className="rod" style={{ visibility: "hidden" }}>
      <div className="rod-cap" style={{ aspectRatio: ROD.cap }} />
      <div ref={thread} className="rod-thread" />
      <div className="rod-neck" style={{ aspectRatio: ROD.neck }} />
      <div ref={shank} className="rod-shank" />
      <button ref={nut} type="button" aria-label="Back to top" tabIndex={-1} aria-hidden className="rod-nut" />
    </div>
  );
}
