"use client";

import { useEffect, useRef, useState, type RefObject } from "react";

/**
 * `near` flips to true once, a screen early, and means "start loading".
 * `visible` follows the viewport, and means "spend frames".
 */
export function useNear<T extends HTMLElement>(): [
  RefObject<T | null>,
  boolean,
  boolean,
] {
  const ref = useRef<T>(null);
  const [near, setNear] = useState(false);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const load = new IntersectionObserver(
      ([e]) => {
        if (e.isIntersecting) {
          setNear(true);
          load.disconnect();
        }
      },
      { rootMargin: "100% 0px" },
    );
    const show = new IntersectionObserver(([e]) => setVisible(e.isIntersecting));
    load.observe(el);
    show.observe(el);
    return () => {
      load.disconnect();
      show.disconnect();
    };
  }, []);

  return [ref, near, visible];
}
