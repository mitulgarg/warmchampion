import type { Bucket, RunMeta } from '../types';

interface Props {
  runs: RunMeta[];
  activeGeneratedAt: string | null;
  onView: (id: string) => void;
  onNew: () => void;
}

const BUCKET_ORDER: Bucket[] = ['PRIORITIZE', 'CONSIDER', 'NOTE'];

export function RunsPage({ runs, activeGeneratedAt, onView, onNew }: Props) {
  return (
    <div className="runs">
      <div className="runs__head">
        <div>
          <h2 className="section-title">Run history ({runs.length})</h2>
          <p className="section-sub">
            Every pipeline run is saved. Open any run to view it — no API calls. “New run” executes the
            pipeline live (this is the only action that spends credits).
          </p>
        </div>
        <button className="refresh" onClick={onNew}>
          + New run
        </button>
      </div>

      {runs.length === 0 ? (
        <p className="state">No runs yet. Click “New run” to execute the pipeline.</p>
      ) : (
        <ul className="runlist">
          {runs.map((r) => {
            const active = r.generated_at === activeGeneratedAt;
            return (
              <li key={r.id}>
                <button
                  className={`runitem${active ? ' runitem--active' : ''}`}
                  onClick={() => onView(r.id)}
                >
                  <span className="runitem__seq">Run {r.seq}</span>
                  <span className="runitem__time">{new Date(r.generated_at).toLocaleString()}</span>
                  <span className={`mode mode--${r.mode}`}>{r.mode}</span>
                  {r.watchlist && <span className="statsbar__wl">{r.watchlist.label}</span>}
                  <span className="runitem__stat">
                    {r.stats.moves} moves · {r.stats.surfaced} surfaced
                  </span>
                  <span className="runitem__buckets">
                    {BUCKET_ORDER.filter((b) => r.stats.buckets[b]).map((b) => (
                      <span key={b} className={`tag tag--${b.toLowerCase()}`}>
                        {r.stats.buckets[b]} {b}
                      </span>
                    ))}
                  </span>
                  {active && <span className="runitem__active-tag">viewing</span>}
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}