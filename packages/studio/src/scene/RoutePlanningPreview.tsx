import { memo, useMemo, useState } from 'react';
import { buildRoutePreview, defaultRoutePreview, MAX_TEXT_BYTES, parseRoutePreviewText,
  type RoutePreview } from '../motion/routePreview';

const SIDES = ['left', 'right'] as const;
const COLORS = { left: '#65caff', right: '#ffd179' };
const exampleText = () => JSON.stringify(defaultRoutePreview(), null, 2);

export function RoutePreviewMap({ result, time }: { result: RoutePreview; time: number }) {
  const { route, plan, document } = result;
  // Geometry and touchdown records do not depend on the scrub clock.
  const { points, minX, maxX, minZ, maxZ, marker, geometry, record } = useMemo(() => {
    const points = document.waypoints;
    const xs = points.map(p => p.x), zs = points.map(p => p.z);
    const pad = document.width_m / 2 + .18;
    const minX = Math.min(...xs) - pad, maxX = Math.max(...xs) + pad;
    const minZ = Math.min(...zs) - pad, maxZ = Math.max(...zs) + pad;
    const size = Math.max(maxX-minX, maxZ-minZ);
    const marker = Math.min(.12, Math.max(.035, size/110));
    const geometry = route.primitives.flatMap(q => {
      const n = q.kind === 'arc' ? Math.max(2, Math.ceil(q.angle_rad! / (Math.PI/36))) : 1;
      return Array.from({length:n+1}, (_, i) => route.atDistance(q.s0+(q.s1-q.s0)*i/n).position);
    });
    return { points, minX, maxX, minZ, maxZ, marker, geometry, record: plan?.record() };
  }, [document, route, plan]);
  const root = route.at(time);
  const feet = plan?.at(time).feet;
  return (
    <svg role="img" aria-label="Top-down route planning preview with corridor and sole anchor points"
      viewBox={`${minX} ${-maxZ} ${maxX-minX} ${maxZ-minZ}`}
      style={{width:'100%', display:'block', background:'#111b24', border:'1px solid #647785', borderRadius:4}}>
      <polyline data-layer="corridor" points={points.map(p => `${p.x},${-p.z}`).join(' ')}
        fill="none" stroke="#374b5a" strokeWidth={document.width_m}
        strokeLinejoin="round" strokeLinecap="round" />
      <polyline points={points.map(p => `${p.x},${-p.z}`).join(' ')}
        fill="none" stroke="#879bab" strokeWidth="1" strokeDasharray="3 3" vectorEffect="non-scaling-stroke" />
      <polyline points={geometry.map(p => `${p[0]},${-p[2]}`).join(' ')}
        fill="none" stroke="#b9e5c5" strokeWidth="2" vectorEffect="non-scaling-stroke" />
      {points.map((p,i) => <rect key={i} x={p.x-marker/2} y={-p.z-marker/2}
        width={marker} height={marker} fill={p.stop || (p.hold_s ?? 0)>0 ? '#e5a8dc' : '#a1adb6'} />)}
      {record && <>
        {SIDES.map(side => <circle data-layer="initial-anchor" key={side} cx={record.initial[side].position[0]}
          cy={-record.initial[side].position[2]} r={marker*.65} fill={COLORS[side]} opacity={.65} />)}
        {record.events.map((event,i)=><circle data-layer="touchdown-anchor" key={i} cx={event.target.position[0]}
          cy={-event.target.position[2]} r={marker*.65} fill={COLORS[event.side]} opacity={.65} />)}
      </>}
      {feet && SIDES.map(side => {
        const foot = feet[side];
        const ref = foot.state === 'stance' ? foot.anchor : foot.target;
        if (!ref) return null;
        return <circle data-layer={foot.state==='stance'?'current-anchor':'swing-target'} key={side} cx={ref.position[0]} cy={-ref.position[2]}
          r={marker*1.6} stroke={COLORS[side]} strokeWidth="2" vectorEffect="non-scaling-stroke"
          fill={foot.state==='stance' ? COLORS[side] : 'none'} />;
      })}
      <line x1={root.position[0]} y1={-root.position[2]}
        x2={root.position[0]+Math.sin(root.heading_rad)*marker*3}
        y2={-root.position[2]-Math.cos(root.heading_rad)*marker*3}
        stroke="#ffffff" strokeWidth="2" vectorEffect="non-scaling-stroke" />
      <circle cx={root.position[0]} cy={-root.position[2]} r={marker}
        fill="#ffffff" stroke="#142326" strokeWidth="1" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

export function RoutePreviewResult({ open, result, time, setTime }: {
  open: boolean; result: RoutePreview | null; time: number; setTime: (time: number) => void;
}) {
  if (!open || !result) return null;
  const sample = result.route.at(time);
  const support = result.plan?.at(time);
  const count = result.plan?.events.length;
  return <>
    <p role="status" style={{fontWeight:600,color:result.plan?'#b9e5c5':'#ffd179'}}>
      {result.plan?'Anchor schedule found / 足配置案あり':'No bounded anchor plan / 足配置未成立'}
    </p>
    {result.reason && <p className="hint">{result.reason}（道路参考線のみ。人体が歩けるとは限りません。）</p>}
    <RoutePreviewMap result={result} time={time} />
    <p className="hint">灰色の帯＝平面道路幅、緑＝計画経路、白＝中心位置の目安、<span style={{color:COLORS.left}}>青＝左足</span>、<span style={{color:COLORS.right}}>黄＝右足</span>。太円＝支持位置、空円＝次の目標（足の実形状・移動軌跡ではありません）。</p>
    <label htmlFor="route-preview-time">Preview time {sample.time_s.toFixed(2)} / {result.route.duration_s.toFixed(2)} s</label>
    <input id="route-preview-time" type="range" min={0} max={result.route.duration_s}
      step="any" value={sample.time_s} onChange={e=>setTime(Number(e.target.value))}
      style={{width:'100%'}} />
    <p className="hint">
      {result.route.distance_m.toFixed(2)} m · {sample.state} · {sample.speed_mps.toFixed(2)} m/s
      {support && ` · support: ${support.support} · ${count} planned touchdowns`}
    </p>
    {support && SIDES.map(side => {
      const foot = support.feet[side], ref = foot.anchor ?? foot.target;
      return <p className="hint" key={side}>{side}: {foot.state}
        {ref && ` (X ${ref.position[0].toFixed(3)}, Z ${ref.position[2].toFixed(3)} m)`}</p>;
    })}
  </>;
}

// The parent playback clock ticks independently of this editor.
export const RoutePlanningPreview = memo(function RoutePlanningPreview() {
  const [open, setOpen] = useState(false);
  const [text,setText] = useState(exampleText);
  const [result,setResult] = useState<RoutePreview | null>(null);
  const [error,setError] = useState('');
  const [time,setTime] = useState(0);
  const invalidate = (next: string) => {
    setText(next); setResult(null); setError(''); setTime(0);
  };
  const build = () => {
    setResult(null); setError(''); setTime(0);
    try { setResult(buildRoutePreview(parseRoutePreviewText(text))); }
    catch (err) { setError(err instanceof Error ? err.message : 'Route preview could not be built'); }
  };
  return (
    <details onToggle={e => setOpen(e.currentTarget.open)} style={{marginTop:18,borderTop:'1px solid #647785',paddingTop:10}}>
      <summary style={{cursor:'pointer',fontWeight:600}}>Road plan / 道の足配置（実験）</summary>
      <p className="hint">人体・衣装・映像への接続はまだありません。歩行の足配置だけを計画し、走行は未対応です。</p>
      <label htmlFor="route-preview-json">Separate route JSON / 道の点列</label>
      <p className="hint" id="route-preview-help">XZ metres, +Z up on map. width_m は道路の全幅、speed_mps は速度上限。waypoints の stop / hold_s / round_radius_m で停止・曲がり方を指定（点列最大16点、30 m）。</p>
      <textarea id="route-preview-json" aria-describedby="route-preview-help"
        rows={13} maxLength={MAX_TEXT_BYTES} spellCheck={false} value={text}
        onChange={e=>invalidate(e.target.value)}
        style={{width:'100%',boxSizing:'border-box',fontFamily:'monospace',fontSize:12,
          background:'#15232c',color:'#f0f5f8',border:'1px solid #8c9faa',borderRadius:4,padding:6}} />
      <div style={{display:'flex',gap:6,flexWrap:'wrap',margin:'8px 0'}}>
        <button type="button" onClick={build}>Plan anchors / 足配置を計算</button>
        <button type="button" onClick={()=>invalidate(exampleText())}>Reset example</button>
      </div>
      {error && <p role="alert" style={{color:'#ffd179'}}>Invalid or unsupported preview: {error}</p>}
      <RoutePreviewResult open={open} result={result} time={time} setTime={setTime} />
      <p className="hint">このプレビューは別の入力と時計を使用し、現在のシーン JSON、ポーズ、再生時刻、GLB を変更しません。</p>
    </details>
  );
});
