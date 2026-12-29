export const pct = (p: number, digits = 0) => `${(p * 100).toFixed(digits)}%`;

export const ACCEPTED_TYPES = ["image/jpeg", "image/png", "image/webp"];
export const MAX_UPLOAD_MB = 10;

/** Client-side pre-check; the server re-validates everything. */
export function checkFile(file: File): string | null {
  if (!ACCEPTED_TYPES.includes(file.type)) return "Please choose a JPEG, PNG or WebP photo.";
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) return `This photo is larger than ${MAX_UPLOAD_MB} MB.`;
  if (file.size === 0) return "This file is empty.";
  return null;
}
