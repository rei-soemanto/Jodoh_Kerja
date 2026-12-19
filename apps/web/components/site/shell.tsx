import Link from "next/link";
import type { ReactNode } from "react";
import { Menu } from "@/components/site/menu";
import { Wordmark } from "@/components/site/wordmark";

const PAGES = [
  { href: "/how-it-works", name: "How it works" },
  { href: "/privacy", name: "Privacy" },
] as const;

interface ShellProps {
  variant?: "page" | "app" | "field";
  current?: (typeof PAGES)[number]["href"];
  children: ReactNode;
}

const TOPBARS = {
  page: "topbar",
  app: "topbar topbar--app",
  field: "topbar topbar--field",
};

export function Shell({ variant = "page", current, children }: ShellProps) {
  const links = PAGES.map(({ href, name }) => (
    <Link
      key={href}
      className="navlink"
      href={href}
      aria-current={href === current ? "page" : undefined}
    >
      {name}
    </Link>
  ));
  return (
    <>
      <a className="skip" href="#content">
        Skip to content
      </a>
      <header className={TOPBARS[variant]}>
        <div className="container topbar__inner">
          <Wordmark />
          <nav className="nav" aria-label="Main">
            {links}
            <Link
              className={
                variant === "field" ? "btn btn--app btn--field" : "btn btn--app"
              }
              href="/upload"
            >
              Start matching
            </Link>
          </nav>
          <Menu>
            {links}
            <Link className="btn btn--app" href="/upload">
              Start matching
            </Link>
          </Menu>
        </div>
      </header>
      <main id="content">{children}</main>
      <footer className="footer">
        <div className="container footer__inner">
          <Wordmark />
          <ul>
            {PAGES.map(({ href, name }) => (
              <li key={href}>
                <Link className="navlink" href={href}>
                  {name}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </footer>
    </>
  );
}
