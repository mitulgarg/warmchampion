import { useState } from 'react';
import type { Bucket, DigestEntry } from '../types';

type SortKey = 'score' | 'champion';

export function ActivityTable({ entries }: { entries: DigestEntry[] }) {
  const [sortKey, setSortKey] = useState<SortKey>('score');

  const sorted = [...entries].sort((a, b) =>
    sortKey === 'score'
      ? b.score.value - a.score.value
      : a.champion.localeCompare(b.champion),
  );

  return (
    <div className="table-wrap">
      <table className="table">
        <thead>
          <tr>
            <th>
              <button className="th-sort" onClick={() => setSortKey('champion')}>
                Champion
              </button>
            </th>
            <th>From</th>
            <th>To</th>
            <th>
              <button className="th-sort" onClick={() => setSortKey('score')}>
                Score
              </button>
            </th>
            <th>Bucket</th>
            <th>Hiring</th>
            <th>Industry</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((e) => (
            <tr
              key={`${e.champion}-${e.new_employer}`}
              className={e.surfaced ? '' : 'table__row--muted'}
            >
              <td className="table__strong">{e.champion}</td>
              <td>{e.old_employer}</td>
              <td>{e.new_employer}</td>
              <td className="table__num">{e.score.value}</td>
              <td>
                <span className={`tag tag--${(e.score.bucket as Bucket).toLowerCase()}`}>
                  {e.score.bucket}
                </span>
              </td>
              <td>{e.intel.is_hiring ? e.intel.open_roles_count.toLocaleString() : '—'}</td>
              <td>{e.intel.industry ?? '—'}</td>
              <td>{e.surfaced ? '★ surfaced' : 'logged'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}