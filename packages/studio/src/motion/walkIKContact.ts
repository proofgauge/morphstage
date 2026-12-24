// Source-aware contact experiment. No pose history or Studio renderer dependency.
import { planFoot, solveWalkTargets, type FootGeometry, type Side, type V3 } from './walkIK';

const SIDES:Side[]=['left','right'];
const TOLERANCE=1e-6, ITERATIONS=10, TOE_OFF=.60;
type FootPoints=Record<Side,V3[]>;
type Solved=ReturnType<typeof solveWalkTargets>['legs'];
type Contact={mode:'heel'|'toe'|null;sourceIndex:number;target:V3|null;actual:V3};
const add=(a:V3,b:V3):V3=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
const sub=(a:V3,b:V3):V3=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
export function solveWeightedContacts(legs:Record<Side,FootGeometry>,time:number,flatReference:FootPoints,
  evaluateFeet:(root:V3,solved:Solved)=>FootPoints,period=1.08,step=.56,floor=.012,clearance=.045,toeRollDeg=20) {
  for(const side of SIDES){
    const points=flatReference[side];
    if(!points.length||points.some(p=>p.length!==3||!p.every(Number.isFinite))) throw new Error('Invalid calibrated footprint');
  }
  const plans={left:planFoot(legs.left,time,'left',period,step,floor,clearance,toeRollDeg),right:planFoot(legs.right,time,'right',period,step,floor,clearance,toeRollDeg)};
  const ankles:Record<Side,V3>={left:[...plans.left.ankle],right:[...plans.right.ankle]};
  let error=Infinity;
  for(let iteration=0;iteration<=ITERATIONS;iteration+=1){
    const {root,legs:solved}=solveWalkTargets(legs,time,plans,ankles,period,step);
    const posed=evaluateFeet(root,solved);
    const correction:Record<Side,V3>={left:[0,0,0],right:[0,0,0]};
    const contacts={} as Record<Side,Contact>;
    for(const side of SIDES){
      const p=plans[side],points=posed[side];
      if(points.length!==flatReference[side].length||points.some(v=>v.length!==3||!v.every(Number.isFinite))) throw new Error('Invalid posed source correspondence');
      let index=0;
      for(let i=1;i<points.length;i+=1) if(points[i][1]<points[index][1]) index=i;
      const actual=points[index];
      if(p.contact){
        const offset=side==='left'?0:.5,cycle=Math.floor(time/period+offset+1e-10);
        const target=add(flatReference[side][index],[0,0,2*step*(cycle-offset)+step/2]);target[1]=floor;
        correction[side]=sub(target,actual);
        contacts[side]={mode:p.contact,sourceIndex:index,target,actual};
      }else{
        const u=Math.min(1,Math.max(0,(p.phase-TOE_OFF)/(1-TOE_OFF)));
        const desired=floor+clearance*16*u*u*(1-u)*(1-u);
        correction[side]=[0,Math.max(0,desired-actual[1]),0];
        contacts[side]={mode:null,sourceIndex:index,target:null,actual};
      }
    }
    error=Math.max(...SIDES.map(s=>Math.hypot(...correction[s])));
    if(error<=TOLERANCE) return {root,legs:solved,posed,contacts,iterations:iteration,residualM:error};
    if(iteration<ITERATIONS) for(const side of SIDES) ankles[side]=add(ankles[side],correction[side]);
  }
  throw new Error('Weighted sole contact did not converge: residual '+error+' m');
}
