"use client";

import Image from "next/image";
import { useEffect, useState } from "react";
import { useNear } from "@/hooks/useNear";
import { useReducedMotion } from "@/hooks/useReducedMotion";

/** A few stills cross-fading in place. */
export function Shots({ shots }: { shots: { src: string; alt: string }[] }) {
  const [box, , visible] = useNear<HTMLDivElement>();
  const reduced = useReducedMotion();
  const [i, setI] = useState(0);

  useEffect(() => {
    if (!visible || reduced) return;
    const t = setInterval(() => setI((n) => (n + 1) % shots.length), 3200);
    return () => clearInterval(t);
  }, [visible, reduced, shots.length]);

  return (
    <div ref={box} className="absolute inset-0">
      {shots.map((s, n) => (
        <Image
          key={s.src}
          src={s.src}
          alt={n === 0 ? s.alt : ""}
          fill
          sizes="(max-width: 768px) 100vw, 66vw"
          className="object-cover transition-opacity duration-1000"
          style={{ opacity: n === i ? 1 : 0 }}
        />
      ))}
    </div>
  );
}
