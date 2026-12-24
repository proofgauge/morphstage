/** Bounded neutral-source diffuse color ratio; mirrors Blender helper. */
export function facialDiffuseRatio(positions: Float32Array, indices: Uint32Array, head: ArrayLike<number|boolean>, skin: ArrayLike<number|boolean>): Float32Array {
  const n=positions.length/3;
  if(!Number.isInteger(n)||head.length!==n||skin.length!==n||!positions.every(Number.isFinite)||indices.length===0||indices.length%3)throw new Error('Invalid neutral geometry');
  const ratio=new Float64Array(n*3), weights=new Float64Array(n);
  const zone=(i:number,c:number[],s:number[])=>Math.exp(-.5*c.reduce((sum,x,k)=>sum+((positions[3*i+k]-x)/s[k])**2,0));
  for(let i=0;i<n;i++){
    const lip=zone(i,[0,1.533,.146],[.024,.008,.013]);
    const eye=Math.min(1,zone(i,[-.032,1.604,.117],[.015,.013,.018])+zone(i,[.032,1.604,.117],[.015,.013,.018]));
    const cheek=Math.min(1,zone(i,[-.058,1.568,.106],[.024,.025,.028])+zone(i,[.058,1.568,.106],[.024,.025,.028]));
    ratio[3*i]=1-.055*lip-.04*eye+.055*cheek;
    ratio[3*i+1]=1-.19*lip-.065*eye-.025*cheek;
    ratio[3*i+2]=1-.13*lip-.04*eye-.035*cheek;
  }
  for(let i=0;i<indices.length;i+=3){
    const a=indices[i],b=indices[i+1],c=indices[i+2];
    if(a>=n||b>=n||c>=n)throw new Error('Invalid skin triangles');
    const u=[0,1,2].map(k=>positions[3*b+k]-positions[3*a+k]);
    const v=[0,1,2].map(k=>positions[3*c+k]-positions[3*a+k]);
    const w=Math.hypot(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])/6;
    weights[a]+=w;weights[b]+=w;weights[c]+=w;
  }
  let total=0;const sums=[0,0,0];
  for(let i=0;i<n;i++)if(head[i]&&skin[i]){
    total+=weights[i];for(let k=0;k<3;k++)sums[k]+=ratio[3*i+k]*weights[i];
  }
  if(!(total>0)||!Number.isFinite(total))throw new Error('Head skin surface area required');
  const result=new Float32Array(n*3);
  for(let i=0;i<n;i++)for(let k=0;k<3;k++){
    const x=head[i]&&skin[i]?ratio[3*i+k]/(sums[k]/total):1;
    if(!Number.isFinite(x)||x<=.70||x>=1.4)throw new Error('Diffuse ratio out of validated bounds');
    result[3*i+k]=x;
  }
  return result;
}
