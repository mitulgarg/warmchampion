import { useEffect } from 'react';
import { createPortal } from 'react-dom';
import type { DigestEntry } from '../types';
import { ChurnCard } from './ChurnCard';
import { ExpansionCard } from './ExpansionCard';

/** Full dual-insight detail, revealed on card click. Esc / click-out to close. */
export function MoveDetailModal({ entry, onClose }: { entry: DigestEntry; onClose: () => void }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKey);
    document.body.style.overflow = 'hidden';
    return () => {
      document.removeEventListener('keydown', onKey);
      document.body.style.overflow = '';
    };
  }, [onClose]);

  return createPortal(
    <div className="modal__backdrop" onClick={onClose} role="presentation">
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={`${entry.champion} — move detail`}
        onClick={(e) => e.stopPropagation()}
      >
        <header className="modal__head">
          <div>
            <span className="move__eyebrow">Champion move detected</span>
            <h2 className="modal__title">{entry.champion}</h2>
            <p className="move__route">
              <span className="move__from">{entry.old_employer}</span>
              <span className="move__arrow" aria-hidden="true">→</span>
              <span className="move__to">{entry.new_employer}</span>
            </p>
          </div>
          <button className="modal__close" onClick={onClose} aria-label="Close detail">
            ×
          </button>
        </header>
        <div className="modal__body">
          <ChurnCard alert={entry.churn_alert} risk={entry.churn_risk} />
          <ExpansionCard
            opportunity={entry.expansion_opportunity}
            score={entry.score}
            intel={entry.intel}
          />
        </div>
      </div>
    </div>,
    document.body,
  );
}