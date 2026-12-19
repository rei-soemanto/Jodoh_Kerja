"use client";

import { Menu as MenuIcon } from "lucide-react";
import { type ReactNode, useRef } from "react";

export function Menu({ children }: { children: ReactNode }) {
  const details = useRef<HTMLDetailsElement>(null);
  return (
    <details className="menu" ref={details}>
      <summary>
        <MenuIcon className="icon" aria-hidden />
        Menu
      </summary>
      <div
        className="menu__panel"
        onClick={() => details.current?.removeAttribute("open")}
      >
        {children}
      </div>
    </details>
  );
}
