import type { ChurnAlert } from '../types';
import { DraftMessage } from './DraftMessage';

export function ChurnCard({ alert, risk }: { alert: ChurnAlert; risk: string }) {
  return (
    <article className="card card--churn">
      <header className="card__head">
        <span className="card__kicker card__kicker--churn">Churn Alert</span>
        <span className="risk-pill">Renewal risk · {risk}</span>
      </header>

      <h3 className="card__account">{alert.account}</h3>
      <p className="card__lead">{alert.why_it_matters}</p>

      <div className="action">
        <span className="action__label">Recommended action</span>
        <p className="action__text">{alert.recommended_action}</p>
      </div>

      <DraftMessage label="Internal note to the CS owner" message={alert.draft_message} />
    </article>
  );
}