import { describe, expect, it } from 'vitest';
import spec from '../../../schema/facial-groom-groups.json';
import { readFacialGroomGroups, type GnmManifest, type ChunkSpec } from '../src/gnm/load';

function formatFixture() {
  // Format-only bytes, not a model.
  const body=new Uint8Array(spec.groups.length*4);
  const chunks:Record<string,ChunkSpec>={};
  spec.groups.forEach((name,i)=>{
    const offset=i*4;
    body.set([1,0,1],offset);
    chunks[spec.prefix+name]={offset,bytes:3,dtype:'uint8',shape:[3]};
  });
  const manifest:GnmManifest={schema:'morphstage.gnm.v1',vertexCount:3,triangleCount:1,jointCount:1,
    jointNames:['fixture'],morphs:['fixture'],correctives:['fixture'],anatomy:['fixture'],
    sourceWeightsSha256:spec.sourceWeightsSha256,facialGroomGroups:[...spec.groups],chunks,parts:{}};
  return {manifest,body};
}

describe('optional facial-groom group masks',()=>{
  it('keeps the legacy pack absent and accepts only a complete declared group set',()=>{
    const {manifest,body}=formatFixture();
    const decoded=readFacialGroomGroups(manifest,body.buffer);
    expect(Object.keys(decoded??{})).toEqual(spec.groups);
    expect([...decoded![spec.groups[0]]]).toEqual([1,0,1]);
    const {facialGroomGroups,...legacy}=manifest;
    expect(readFacialGroomGroups({...legacy,chunks:{}},body.buffer)).toBeUndefined();
    expect(()=>readFacialGroomGroups(legacy,body.buffer)).toThrow(/Undeclared/);
    const partial=structuredClone(manifest);
    delete partial.chunks[spec.prefix+spec.groups[0]];
    expect(()=>readFacialGroomGroups(partial,body.buffer)).toThrow(/Incomplete/);
    expect(()=>readFacialGroomGroups({...manifest,sourceWeightsSha256:'wrong'},body.buffer)).toThrow(/Incomplete/);
  });
  it('rejects nonbinary, empty, wrong shape and truncated selection data',()=>{
    const {manifest,body}=formatFixture();
    const key=spec.prefix+spec.groups[0];
    const bad=body.slice();bad[0]=2;
    expect(()=>readFacialGroomGroups(manifest,bad.buffer)).toThrow(/Invalid facial/);
    const empty=body.slice();empty.fill(0,0,3);
    expect(()=>readFacialGroomGroups(manifest,empty.buffer)).toThrow(/Invalid facial/);
    const shape=structuredClone(manifest);shape.chunks[key].shape=[1,3];
    expect(()=>readFacialGroomGroups(shape,body.buffer)).toThrow(/chunk layout/);
    expect(()=>readFacialGroomGroups(manifest,body.slice(0,-4).buffer)).toThrow(/Truncated/);
  });
});
