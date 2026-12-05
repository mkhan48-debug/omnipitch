import { describe, expect, it } from 'vitest';
import { samplePlayers } from '../data/sample';
import { defaultAssumptions } from '../stores/workspace';
import { estimatePassOptions } from './geometry';

describe('estimatePassOptions',()=>{
  it('is deterministic and returns only teammates',()=>{
    const first=estimatePassOptions(samplePlayers,'home-8',defaultAssumptions);
    const second=estimatePassOptions(samplePlayers,'home-8',defaultAssumptions);
    expect(first).toEqual(second);
    expect(first).toHaveLength(10);
    expect(first.every(option=>option.target.team==='home')).toBe(true);
  });
  it('genuinely responds to pass-speed assumptions',()=>{
    const slow=estimatePassOptions(samplePlayers,'home-8',{...defaultAssumptions,passSpeedMps:10});
    const fast=estimatePassOptions(samplePlayers,'home-8',{...defaultAssumptions,passSpeedMps:28});
    expect(fast[0].feasibility).not.toBe(slow[0].feasibility);
  });
  it('returns no options for an unknown actor',()=>{
    expect(estimatePassOptions(samplePlayers,'missing',defaultAssumptions)).toEqual([]);
  });
});
