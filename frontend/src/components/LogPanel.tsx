import type { LogEntry } from '../types';

function timeOf(ts: string): string {
  const d = new Date(ts);
  return Number.isNaN(d.getTime()) ? '' : d.toLocaleTimeString();
}

export function LogPanel({ logs }: { logs: LogEntry[] }) {
  return (
    <div className="logpanel" role="log">
      {logs.map((l, i) => (
        <div key={i} className={`logrow logrow--${l.level.toLowerCase()}`}>
          <span className="logrow__time">{timeOf(l.ts)}</span>
          <span className="logrow__level">{l.level}</span>
          <span className="logrow__stage">{l.stage}</span>
          {l.champion && <span className="logrow__champ">{l.champion}</span>}
          <span className="logrow__msg">{l.message}</span>
        </div>
      ))}
    </div>
  );
}