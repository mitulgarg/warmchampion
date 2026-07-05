import type { Bucket } from '../types';

const LABELS: Record<Bucket, string> = {
  PRIORITIZE: 'Prioritize',
  CONSIDER: 'Consider',
  NOTE: 'Note',
};

interface Props {
  value: number;
  bucket: Bucket;
  compact?: boolean;
}

export function ScoreChip({ value, bucket, compact = false }: Props) {
  return (
    <div className={`score-chip score-chip--${bucket.toLowerCase()}${compact ? ' score-chip--compact' : ''}`}>
      <span className="score-chip__value">{value}</span>
      <span className="score-chip__scale">/100</span>
      {!compact && <span className="score-chip__bucket">{LABELS[bucket]}</span>}
    </div>
  );
}