import Link from "next/link";

export function Wordmark() {
  return (
    <Link className="wordmark" href="/">
      <svg className="mark" viewBox="0 0 28 20" aria-hidden focusable="false">
        <path d="M4 14 C 12 14, 16 6, 24 6" />
        <circle cx="4" cy="14" r="3" />
        <circle cx="24" cy="6" r="3" />
      </svg>
      Jodoh Kerja
    </Link>
  );
}
