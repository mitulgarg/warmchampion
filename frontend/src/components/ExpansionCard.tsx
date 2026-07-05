import type { ExpansionOpportunity, IntelData, ScoreData } from '../types';
import { DraftMessage } from './DraftMessage';
import { ScoreChip } from './ScoreChip';
import { Signals } from './Signals';

export function ExpansionCard({
  opportunity,
  score,
  intel,
}: {
  opportunity: ExpansionOpportunity;
  score: ScoreData;
  intel: IntelData;
}) {
  return (
    <article className="card card--expansion">
      <header className="card__head">
        <span className="card__kicker card__kicker--expansion">Ranked Expansion</span>
        <ScoreChip value={score.value} bucket={score.bucket} />
      </header>

      <h3 className="card__account">{opportunity.company}</h3>
      <p className="card__lead">{opportunity.why_warm}</p>

      <Signals intel={intel} />

      {intel.web_fact && (
        <p className="context">
          <span className="context__label">Fresh context</span>
          {intel.web_fact}
        </p>
      )}

      {/* Deterministic score rationale — kept separate from Claude's prose. */}
      <details className="why-score">
        <summary>Why this score ({score.value}/100)</summary>
        <ul>
          {score.reasons.map((r, i) => (
            <li key={i}>{r}</li>
          ))}
        </ul>
      </details>

      <div className="action">
        <span className="action__label">Recommended action</span>
        <p className="action__text">{opportunity.recommended_action}</p>
      </div>

      <DraftMessage label="Warm outreach to the champion" message={opportunity.draft_message} />
    </article>
  );
}