import type { Assumptions } from '../stores/workspace';
import type { SamplePlayer } from '../data/sample';

export interface OptionEstimate {
  target: SamplePlayer;
  distanceM: number;
  laneClearanceM: number;
  feasibility: number;
  turnoverRisk: number;
  utility: number;
  uncertainty: number;
  estimateType: 'geometric';
}

const clamp=(value:number,min:number,max:number)=>Math.min(max,Math.max(min,value));
const distance=(a:Pick<SamplePlayer,'x'|'y'>,b:Pick<SamplePlayer,'x'|'y'>)=>Math.hypot(a.x-b.x,a.y-b.y);

function pointSegmentDistance(point:SamplePlayer,start:SamplePlayer,end:SamplePlayer){
  const dx=end.x-start.x,dy=end.y-start.y,denominator=dx*dx+dy*dy;
  if(denominator===0)return distance(point,start);
  const ratio=clamp(((point.x-start.x)*dx+(point.y-start.y)*dy)/denominator,0,1);
  return Math.hypot(point.x-(start.x+ratio*dx),point.y-(start.y+ratio*dy));
}

export function estimatePassOptions(players:SamplePlayer[],actorId:string,assumptions:Assumptions):OptionEstimate[]{
  const actor=players.find(player=>player.id===actorId);
  if(!actor)return [];
  const opponents=players.filter(player=>player.team!==actor.team);
  const forward=actor.team==='home'?1:-1;
  return players.filter(player=>player.team===actor.team&&player.id!==actor.id).map(target=>{
    const distanceM=distance(actor,target);
    const laneClearanceM=Math.min(...opponents.map(opponent=>pointSegmentDistance(opponent,actor,target)));
    const targetPressure=Math.min(...opponents.map(opponent=>distance(opponent,target)));
    const travel=distanceM/assumptions.passSpeedMps;
    const progression=(target.x-actor.x)*forward;
    const relativeAngle=Math.abs(Math.atan2(target.y-actor.y,(target.x-actor.x)*forward)*180/Math.PI);
    const turnPenalty=clamp((relativeAngle-(65+assumptions.scanAngleDeg*.18))/100,0,.24);
    const interceptRisk=clamp((6.3-laneClearanceM)/9+assumptions.reactionTimeS*.11+travel*.06,.03,.92);
    const pressureRisk=clamp((5.5-targetPressure)/8,0,.5);
    const feasibility=clamp(.93-distanceM/145-interceptRisk*.48-pressureRisk*.18-turnPenalty+(assumptions.passSpeedMps-18)*.004,.05,.96);
    const utility=clamp(progression/42+(105-target.x)*forward*-.002+feasibility*.36-assumptions.scanDurationS*.018,-.28,.72);
    return {target,distanceM,laneClearanceM,feasibility,turnoverRisk:1-feasibility,utility,uncertainty:clamp(.06+distanceM/420+interceptRisk*.12,.07,.28),estimateType:'geometric' as const};
  }).sort((a,b)=>b.utility*b.feasibility-a.utility*a.feasibility);
}
