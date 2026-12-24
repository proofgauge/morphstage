import type { ReactNode } from 'react';
import type { GnmReadiness } from './readiness';

/** Do not mount the real viewport before the required mesh pack has loaded. */
export function AssetViewport({ state, onRetry, children }: { state: GnmReadiness; onRetry: () => void; children?: ReactNode }) {
  if (state.phase === 'ready') return <>{children}</>;
  const failed = state.phase === 'error';
  return (
    <div className="asset-notice">
      <div role={failed ? 'alert' : 'status'}>
        <h2>{failed ? 'GNM body assets unavailable' : 'Loading GNM body assets…'}</h2>
        {failed && <p className="asset-error">{state.detail}</p>}
        <p>The character preview and static body GLB are unavailable until GNM loads. Scene parameters and JSON import/export remain editable.</p>
        {failed && (
          <>
            <p>The binary mesh pack is not included in the source repository. Use the official Google GNM checkout and the export instructions in the repository README to generate it:</p>
            <code>python3 tools/export_gnm.py</code>
            <p>Confirm body.bin and parts.bin, alongside body.json and rig.json, are in packages/studio/public/gnm. Restart or rebuild the studio if needed, then retry. If the error remains, save your JSON and reload the page.</p>
          </>
        )}
      </div>
      {failed && <button type="button" className="primary" onClick={onRetry}>Retry GNM load</button>}
    </div>
  );
}
