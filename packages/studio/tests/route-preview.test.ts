import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it, vi } from 'vitest';
import fixture from '../../../tests/fixtures/route_preview_v1.json';
import defaultScene from '../../../presets/studio_turntable.json';
import { buildRoutePreview, defaultRoutePreview, MAX_TEXT_BYTES, normalizeRoutePreview,
  parseRoutePreviewText, RoutePreviewError } from '../src/motion/routePreview';
import { RoutePlanningPreview, RoutePreviewMap, RoutePreviewResult } from '../src/scene/RoutePlanningPreview';

function quantized(value: unknown): unknown {
  if (typeof value === 'number') return Math.floor(value*1e7+.5);
  if (Array.isArray(value)) return value.map(quantized);
  if (value && typeof value === 'object') {
    const o = value as Record<string, unknown>;
    return Object.fromEntries(Object.keys(o).sort().map(k => [k, quantized(o[k])]));
  }
  return value;
}

describe('bounded route preview contract, not actor locomotion', () => {
  for (const item of fixture.cases) it(item.id, async () => {
    const raw = JSON.parse(JSON.stringify({...fixture.base,...item.override}));
    const before = JSON.stringify(raw);
    const normalized = normalizeRoutePreview(raw);
    expect(normalizeRoutePreview(normalized)).toEqual(normalized);
    const preview = buildRoutePreview(raw), { route, plan } = preview;
    expect(JSON.stringify(raw)).toBe(before);
    const e = item.expected;
    expect(preview.status).toBe(e.status);
    expect(route.distance_m).toBeCloseTo(e.distance_m,8);
    expect(route.duration_s).toBeCloseTo(e.duration_s,8);
    expect(route.timeline.filter(q=>q.state==='hold')).toHaveLength(e.holds);
    expect(route.primitives.filter(q=>q.kind==='arc')).toHaveLength(e.arcs);
    expect(route.settings.corridor_m).toBeCloseTo(Math.max(0,normalized.width_m/2-.10-.05),10);
    const times=Array.from({length:21},(_,i)=>route.duration_s*i/20);
    const routeSamples=times.map(t=>route.at(t));
    expect(route.at(-1)).toEqual(route.at(0));
    expect(route.at(route.duration_s+1)).toEqual(route.at(route.duration_s));
    const record = plan?.record() ?? null, footSamples = plan ? times.map(t=>plan.at(t)) : [];
    if (!plan || !record) {
      expect(preview.reason).toBeTruthy(); expect(e.event_count).toBe(0);
    } else {
      expect(preview.reason).toBeNull(); expect(plan.settings.foot_corridor_m).toBe(normalized.width_m/2);
      expect(record.events).toHaveLength(e.event_count);
      expect(record.events.filter(q=>q.kind==='pivot')).toHaveLength(e.pivots);
      expect(plan.at(0).support).toBe('double'); expect(plan.at(route.duration_s).support).toBe('double');
      expect([...times].reverse().map(t=>plan.at(t)).reverse()).toEqual(footSamples);
      for (const q of route.timeline) {
        if (q.state==='hold') {
          const a=plan.at(q.t0), b=plan.at((q.t0+q.t1)/2);
          expect(a.feet).toEqual(b.feet); expect(a.support).toBe('double'); expect(b.support).toBe('double');
        }
        if(q.state==='turn') {
          expect(route.at(q.t0).position).toEqual(route.at((q.t0+q.t1)/2).position);
          expect(record.events.some(t=>q.t0<=t.lift_time_s&&t.lift_time_s<q.t1&&t.kind==='pivot')).toBe(true);
        }
      }
    }
    const parity={document:normalized,status:preview.status,record,route:routeSamples,feet:footSamples};
    const digest=Array.from(new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256',
      new TextEncoder().encode(JSON.stringify(quantized(parity)))))).map(n=>n.toString(16).padStart(2,'0')).join('');
    console.log('ROUTE_PREVIEW_PARITY',item.id,digest);
    raw.waypoints[0].x += 10;
    expect(preview.document).toEqual(normalized);
    expect(route.at(0).position[0]).not.toBe(raw.waypoints[0].x);
  });
  for(const item of fixture.invalid) it('reject '+item.id,()=>{
    expect(()=>buildRoutePreview({...fixture.base,...item.override})).toThrow(RoutePreviewError);
  });
  it('safe JSON text and finite data',()=>{
    expect(parseRoutePreviewText(JSON.stringify(fixture.base))).toEqual(normalizeRoutePreview(fixture.base));
    for(const val of [NaN,Infinity,-Infinity,true,null,1e100]){
      expect(()=>normalizeRoutePreview({...fixture.base,width_m:val})).toThrow(RoutePreviewError);
    }
    for(const bad of ['[1,2]','{bad}',' '.repeat(MAX_TEXT_BYTES+1),
      JSON.stringify({...fixture.base,speed_mps:NaN}),
      '{"schema":"morphstage.route-preview.v1","__proto__":{"actor":1}}']){
      expect(()=>parseRoutePreviewText(bad)).toThrow(RoutePreviewError);
    }
  });
  it('exact bounds and existing scene JSON stays separate',()=>{
    expect(defaultRoutePreview()).toEqual(fixture.base);
    const before=JSON.stringify(defaultScene);
    expect(()=>buildRoutePreview(defaultScene)).toThrow(RoutePreviewError);
    expect(JSON.stringify(defaultScene)).toBe(before);
    const edge={...fixture.base,width_m:10,speed_mps:2,
      waypoints:[{x:1000,z:0,hold_s:30},{x:1000,z:.02,hold_s:30}]};
    expect(normalizeRoutePreview(edge).waypoints[1].z).toBe(.02);
    expect(normalizeRoutePreview({...fixture.base,waypoints:[{x:0,z:0},{x:0,z:30}]}).waypoints[1].z).toBe(30);
  });
  it('planned map shows fixed anchors while rejected schedule shows route only',()=>{
    const good=buildRoutePreview(fixture.base);
    const init=renderToStaticMarkup(createElement(RoutePreviewMap,{result:good,time:0}));
    const count=(text:string,label:string)=>text.split('data-layer="'+label+'"').length-1;
    expect(count(init,'corridor')).toBe(1);
    expect(count(init,'initial-anchor')).toBe(2);
    expect(count(init,'touchdown-anchor')).toBe(12);
    expect(count(init,'current-anchor')).toBe(2);
    const event=good.plan!.events[0];
    const during=renderToStaticMarkup(createElement(RoutePreviewMap,{result:good,time:(event.lift_time_s+event.land_time_s)/2}));
    expect(count(during,'current-anchor')).toBe(1); expect(count(during,'swing-target')).toBe(1);
    const rejected=buildRoutePreview({...fixture.base,width_m:.1});
    const map=renderToStaticMarkup(createElement(RoutePreviewMap,{result:rejected,time:0}));
    expect(count(map,'corridor')).toBe(1);
    expect(count(map,'touchdown-anchor')).toBe(0);expect(count(map,'current-anchor')).toBe(0);
  });
  it('a collapsed result does not sample the route, pose, anchors or SVG geometry', () => {
    const result = buildRoutePreview(fixture.base);
    const probes = [vi.spyOn(result.route, 'at'), vi.spyOn(result.route, 'atDistance'),
      vi.spyOn(result.plan!, 'at'), vi.spyOn(result.plan!, 'record')];
    const props = { result, time: .25, setTime: () => {} };
    expect(renderToStaticMarkup(createElement(RoutePreviewResult, { ...props, open: false }))).toBe('');
    for (const probe of probes) expect(probe).not.toHaveBeenCalled();
    expect(renderToStaticMarkup(createElement(RoutePreviewResult, { ...props, open: true }))).toContain('<svg');
    for (const probe of probes) expect(probe).toHaveBeenCalled();
  });
  it('closed idle UI renders truthful labels and no precomputed plan',()=>{
    const markup=renderToStaticMarkup(createElement(RoutePlanningPreview));
    expect(markup).toContain('<details');
    expect(markup).not.toContain('<details open');
    expect(markup).toContain('Plan anchors');
    expect(markup).toContain('走行は未対応');
    expect(markup).not.toContain('Anchor schedule found');
    expect(markup).not.toContain('<svg');
  });
});
