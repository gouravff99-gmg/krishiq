/** KRISHIK mark: a stylised cane node with a leaf blade. */
export function Logo({ className = "" }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <svg viewBox="0 0 32 32" className="h-8 w-8" aria-hidden="true">
        <rect width="32" height="32" rx="8" className="fill-field-800" />
        <path d="M13 26V6" className="stroke-field-100" strokeWidth="2.4" strokeLinecap="round" />
        <path d="M10.5 16h5" className="stroke-field-100" strokeWidth="2" strokeLinecap="round" />
        <path d="M14 15c2-6 6.5-8.5 11-8.5-1 5.5-4.5 9.5-11 10.5" className="fill-[#9cc28f]" />
      </svg>
      <span className="font-display text-xl font-semibold tracking-tight text-field-900">KRISHIK</span>
    </span>
  );
}
