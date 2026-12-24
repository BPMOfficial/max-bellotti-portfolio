"use client";

import { useSyncExternalStore } from "react";
import { PROFILE } from "@/lib/content";

const never = () => () => {};

/** Addresses are joined in the browser, so scrapers don't get them for free. */
export function MailLinks({ only, className, label }: { only?: number; className: string; label?: string }) {
  const live = useSyncExternalStore(never, () => true, () => false);
  const list = only === undefined ? PROFILE.emails : [PROFILE.emails[only]];
  return list.map(([user, host]) => (
    <a key={user} href={live ? `mailto:${user}@${host}` : "#contact"} className={className}>
      {label ?? (live ? `${user}@${host}` : "Email")}
    </a>
  ));
}
