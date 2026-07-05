import type { IntelData } from '../types';

/** Firmographic + buying signals that feed the deterministic score. */
export function Signals({ intel }: { intel: IntelData }) {
  const chips: { label: string; value: string; strong?: boolean }[] = [];

  if (intel.headcount != null) {
    chips.push({ label: 'Headcount', value: intel.headcount.toLocaleString() });
  }
  if (intel.funding_stage) {
    chips.push({ label: 'Funding', value: intel.funding_stage });
  }
  if (intel.industry) {
    chips.push({ label: 'Industry', value: intel.industry });
  }
  if (intel.headcount_growth_pct != null && intel.headcount_growth_pct > 0) {
    chips.push({ label: 'Growth', value: `+${intel.headcount_growth_pct}%`, strong: true });
  }
  chips.push({
    label: 'Hiring',
    value: intel.is_hiring
      ? `${intel.open_roles_count.toLocaleString()} open roles`
      : 'No open roles',
    strong: intel.is_hiring,
  });

  return (
    <ul className="signals" aria-label="Company signals">
      {chips.map((c) => (
        <li key={c.label} className={`signal${c.strong ? ' signal--strong' : ''}`}>
          <span className="signal__label">{c.label}</span>
          <span className="signal__value">{c.value}</span>
        </li>
      ))}
    </ul>
  );
}
