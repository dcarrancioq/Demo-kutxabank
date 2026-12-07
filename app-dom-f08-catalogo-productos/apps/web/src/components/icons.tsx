import type { SVGProps } from 'react';

const P: Record<string, string> = {
  dashboard: 'M3 13h8V3H3v10Zm0 8h8v-6H3v6Zm10 0h8V11h-8v10Zm0-18v6h8V3h-8Z',
  loan: 'M3 21h18M5 21V10l7-5 7 5v11M9 21v-6h6v6',
  wc: 'M3 7h18v10H3zM7 7V5h10v2M12 10v4M10 12h4',
  share: 'M12 3v18M5 8l7-5 7 5M5 16l7 5 7-5',
  charge: 'M7 7h10l-1 12H8L7 7Zm2 0a3 3 0 0 1 6 0',
  tax: 'M5 19 19 5M7.5 9a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Zm9 9a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Z',
  rate: 'M3 17l5-5 4 4 8-8M15 8h5v5',
  chart: 'M4 20V10m6 10V4m6 16v-7m4 7H2',
  ref: 'M4 6h16M4 12h16M4 18h10',
  trace: 'M9 5H5v4m0 6v4h4m6 0h4v-4m0-6V5h-4M9 12h6',
  plus: 'M12 5v14M5 12h14',
  edit: 'M4 20h4L19 9l-4-4L4 16v4Z',
  trash: 'M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13',
  close: 'M6 6l12 12M18 6 6 18',
  search: 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14Zm9 3-4.3-4.3',
  check: 'M5 12l5 5L20 7',
  api: 'M8 9l-4 3 4 3M16 9l4 3-4 3M14 5l-4 14',
  spark: 'M12 3l2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5L12 3Z',
};

export function Icon({
  name,
  className = 'h-4 w-4',
  ...rest
}: { name: keyof typeof P | string } & SVGProps<SVGSVGElement>) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden
      {...rest}
    >
      <path d={P[name] ?? P.spark} />
    </svg>
  );
}
