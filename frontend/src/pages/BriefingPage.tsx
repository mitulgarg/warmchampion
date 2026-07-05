import { useState } from 'react';
import { MoveCard } from '../components/MoveCard';
import { MoveDetailModal } from '../components/MoveDetailModal';
import type { Digest, DigestEntry } from '../types';

export function BriefingPage({ digest }: { digest: Digest }) {
  const [active, setActive] = useState<DigestEntry | null>(null);
  const surfaced = digest.entries.filter((e) => e.surfaced);

  if (surfaced.length === 0) {
    return <p className="state">No moves to surface right now. All advocates are where you left them.</p>;
  }

  return (
    <>
      <div className="grid">
        {surfaced.map((e) => (
          <MoveCard
            key={`${e.champion}-${e.new_employer}`}
            entry={e}
            onOpen={() => setActive(e)}
          />
        ))}
      </div>
      {active && <MoveDetailModal entry={active} onClose={() => setActive(null)} />}
    </>
  );
}