import type { DigestEntry } from '../types';
import { Avatar } from './Avatar';
import { ScoreChip } from './ScoreChip';

/** Compact, clickable card. Click opens the full detail modal. */
export function MoveCard({ entry, onOpen }: { entry: DigestEntry; onOpen: () => void }) {
  const { intel } = entry;
  const headline = intel.is_hiring
    ? `${intel.open_roles_count.toLocaleString()} open roles`
    : intel.headcount != null
      ? `${intel.headcount.toLocaleString()} employees`
      : 'Limited signal';

  return (
    <button
      type="button"
      className={`movecard movecard--${entry.score.bucket.toLowerCase()}`}
      onClick={onOpen}
    >
      <div className="movecard__top">
        <Avatar name={entry.champion} bucket={entry.score.bucket} />
        <ScoreChip value={entry.score.value} bucket={entry.score.bucket} compact />
      </div>
      <h3 className="movecard__name">{entry.champion}</h3>
      <p className="movecard__route">
        <span className="movecard__from">{entry.old_employer}</span>
        <span className="movecard__arrow" aria-hidden="true">→</span>
        <span className="movecard__to">{entry.new_employer}</span>
      </p>
      <div className="movecard__foot">
        <span className="movecard__signal">{headline}</span>
        <span className="movecard__risk">churn {entry.churn_risk}</span>
      </div>
    </button>
  );
}