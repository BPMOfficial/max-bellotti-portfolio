import { CUTS, FILM_END } from "@/lib/lathe";

/**
 * One eased position for the opening scroll, 0 to 1. Wheel notches arrive in
 * jumps; the film and the rod follow this instead, so they glide and stay in
 * step with each other.
 */
const GLIDE = 95; // ms to close about two thirds of the gap

type Follower = (p: number) => void;
const followers = new Set<Follower>();
let at = 0;
let raf = 0;
let last = 0;
let fresh = true;

export const currentCut = () =>
  matchMedia("(max-aspect-ratio: 1/1)").matches ? CUTS.tall : CUTS.wide;

function target() {
  const travel = document.getElementById("top")!.offsetHeight - innerHeight;
  if (travel <= 1) return 1;
  const p = Math.min(1, Math.max(0, scrollY / travel));
  if (p >= FILM_END) return p;
  // come to rest on a whole frame, never between two
  const n = currentCut().count - 1;
  return (Math.round((p / FILM_END) * n) / n) * FILM_END;
}

function tick(now: number) {
  raf = 0;
  const to = target();
  const away = scrollY > document.getElementById("top")!.offsetHeight;
  at += (to - at) * (1 - Math.exp(-Math.min(64, now - last) / GLIDE));
  if (fresh || away || Math.abs(to - at) < 0.0003) at = to;
  fresh = false;
  last = now;
  followers.forEach((f) => f(at));
  if (at !== to) raf = requestAnimationFrame(tick);
}

function wake() {
  if (raf) return;
  last = performance.now() - 16;
  raf = requestAnimationFrame(tick);
}

/** Calls back on every frame that needs drawing. Returns the way to stop. */
export function followPlayhead(f: Follower) {
  if (!followers.size) {
    fresh = true;
    addEventListener("scroll", wake, { passive: true });
    addEventListener("resize", wake);
  }
  followers.add(f);
  wake();
  return () => {
    followers.delete(f);
    if (followers.size) return;
    cancelAnimationFrame(raf);
    raf = 0;
    removeEventListener("scroll", wake);
    removeEventListener("resize", wake);
  };
}
