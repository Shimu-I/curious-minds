const PATHS = {
  sun: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1",
  arrow: "M5 12h14M13 6l6 6-6 6",
  play: "M9 6.5v11l9-5.5z",
  doc: "M6 3h8l4 4v14H6z M14 3v4h4 M9 12h6 M9 15h6 M9 9h2",
  spark: "M12 2c.8 5.5 3.5 8.2 10 10-6.5 1.8-9.2 4.5-10 10-.8-5.5-3.5-8.2-10-10 6.5-1.8 9.2-4.5 10-10z",
  folder: "M3 6h7l2 2.5h9V19H3z M3 10.5h18",
  graph: "M6 4a2.2 2.2 0 1 0 0 4.4A2.2 2.2 0 0 0 6 4z M18 4a2.2 2.2 0 1 0 0 4.4A2.2 2.2 0 0 0 18 4z M12 15.6a2.2 2.2 0 1 0 0 4.4 2.2 2.2 0 0 0 0-4.4z M8 6.2h8 M7 8l4 8 M17 8l-4 8",
  book: "M3 5.5c3-1 6-1 9 1 3-2 6-2 9-1V19c-3-1-6-1-9 1-3-2-6-2-9-1z M12 6.5V20",
  search: "M11 4.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13z M16 16l5 5",
  people: "M9 5a3 3 0 1 0 0 6 3 3 0 0 0 0-6z M3 20c0-3.5 2.7-6 6-6s6 2.5 6 6 M16 5.5a3 3 0 0 1 0 5.5 M17 14.5c2.5.5 4 2.7 4 5.5",
  grid: "M4 4h7v7H4z M13 4h7v7h-7z M4 13h7v7H4z M13 13h7v7h-7z",
  star: "M12 3l2.7 5.6 6.1.8-4.5 4.2 1.1 6-5.4-3-5.4 3 1.1-6L3.2 9.4l6.1-.8z",
  send: "M4 12l16-8-6 16-3-7z",
  plus: "M12 5v14M5 12h14",
} as const;

export type IconName = keyof typeof PATHS;

const FILLED: IconName[] = ["star"];

export function Icon({ name, className }: { name: IconName; className?: string }) {
  const filled = FILLED.includes(name);
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
      <path
        d={PATHS[name]}
        fill={filled ? "currentColor" : "none"}
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function Leaf({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
      <path d="M8 40c0-16 8-28 30-32-1 14-7 26-24 30" fill="#9dc27a" />
      <path d="M20 38c0-9 4-15 14-18-1 8-5 14-14 18z" fill="#d6ebb0" />
      <path d="M8 40c6-10 14-18 26-26" stroke="#0a1208" strokeWidth="1.5" fill="none" strokeLinecap="round" />
    </svg>
  );
}

export function GitHubIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path
        fill="currentColor"
        d="M12 2a10 10 0 0 0-3.2 19.5c.5.1.7-.2.7-.5v-1.8c-2.8.6-3.4-1.2-3.4-1.2-.5-1.2-1.1-1.5-1.1-1.5-.9-.6.1-.6.1-.6 1 .1 1.6 1 1.6 1 .9 1.5 2.4 1.1 3 .8.1-.7.4-1.1.6-1.4-2.2-.3-4.6-1.1-4.6-5 0-1.1.4-2 1-2.700-.1-.3-.4-1.300.1-2.700 0 0 .8-.3 2.800 1a9.600 9.600 0 0 1 5 0c2-1.300 2.800-1 2.800-1 .5 1.400.2 2.400.1 2.700.6.7 1 1.600 1 2.700 0 3.900-2.400 4.700-4.600 5 .4.3.7.9.7 1.800v2.700c0 .3.2.6.7.5A10 10 0 0 0 12 2z"
      />
    </svg>
  );
}
