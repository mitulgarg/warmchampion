import type { Bucket } from '../types';

function initials(name: string): string {
  const parts = name.trim().split(/\s+/);
  return ((parts[0]?.[0] ?? '') + (parts[1]?.[0] ?? '')).toUpperCase();
}

export function Avatar({ name, bucket }: { name: string; bucket: Bucket }) {
  return (
    <span className={`avatar avatar--${bucket.toLowerCase()}`} aria-hidden="true">
      {initials(name)}
    </span>
  );
}