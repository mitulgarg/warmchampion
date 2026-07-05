import { ActivityTable } from '../components/ActivityTable';
import { LogPanel } from '../components/LogPanel';
import type { Digest } from '../types';

export function ActivityPage({ digest }: { digest: Digest }) {
  return (
    <div className="activity">
      <section>
        <h2 className="section-title">Detected events ({digest.entries.length})</h2>
        <p className="section-sub">
          Every tracked champion whose employer changed. The top {digest.surface_top_n} by score are
          surfaced on the Briefing board; the rest are logged here.
        </p>
        <ActivityTable entries={digest.entries} />
      </section>
      <section>
        <h2 className="section-title">Pipeline log</h2>
        <p className="section-sub">Per-stage trace of the last run.</p>
        <LogPanel logs={digest.logs} />
      </section>
    </div>
  );
}