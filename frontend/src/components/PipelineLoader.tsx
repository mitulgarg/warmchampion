import { useEffect, useRef, useState } from 'react';
import type { Progress } from '../hooks/useDigest';
import type { LogEntry } from '../types';

interface Props {
  progress: Progress | null;
  logs: LogEntry[];
  onCancel: () => void;
}

/**
 * Non-blocking, dockable run monitor. It floats in the corner and does NOT trap
 * interaction — you can navigate the app and browse past runs while a pipeline
 * streams. Collapse it to a compact bar, or Abort to stop the run.
 */
export function PipelineLoader({ progress, logs, onCancel }: Props) {
  const [collapsed, setCollapsed] = useState(false);
  const feedRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = feedRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [logs]);

  const pct = progress && progress.total > 0 ? Math.round((progress.done / progress.total) * 100) : 0;
  const countLabel = progress ? `${progress.done}/${progress.total}` : '…';

  return (
    <div className={`runmonitor${collapsed ? ' runmonitor--collapsed' : ''}`} role="status" aria-live="polite">
      <div className="runmonitor__head">
        <span className="loader__spinner" aria-hidden="true" />
        <div className="runmonitor__meta">
          <span className="runmonitor__title">
            Running pipeline · <strong>{pct}%</strong> ({countLabel})
          </span>
          {!collapsed && progress?.champion && (
            <span className="runmonitor__champ">{progress.champion}</span>
          )}
        </div>
        <div className="runmonitor__actions">
          <button className="runmonitor__btn" onClick={() => setCollapsed((c) => !c)}>
            {collapsed ? 'Expand' : 'Collapse'}
          </button>
          <button className="runmonitor__btn runmonitor__btn--abort" onClick={onCancel}>
            Abort
          </button>
        </div>
      </div>

      <div className="loader__bar">
        <div className="loader__fill" style={{ width: `${pct}%` }} />
      </div>

      {!collapsed && (
        <div className="runmonitor__feed" ref={feedRef}>
          {logs.length === 0 ? (
            <div className="logrow logrow--info">
              <span className="logrow__msg">Connecting to the pipeline…</span>
            </div>
          ) : (
            logs.slice(-40).map((l, i) => (
              <div key={i} className={`logrow logrow--${l.level.toLowerCase()}`}>
                <span className="logrow__level">{l.level}</span>
                <span className="logrow__stage">{l.stage}</span>
                {l.champion && <span className="logrow__champ">{l.champion}</span>}
                <span className="logrow__msg">{l.message}</span>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}