import { useEffect, useMemo, useRef, useState } from 'react';
import { estimatePassOptions } from './analysis/geometry';
import { sampleEvents, samplePlayers, formatMatchClock } from './data/sample';
import { clubPresets } from './data/clubs';
import { PitchCanvas } from './pitch/PitchCanvas';
import { type InspectorTab, type Route, useWorkspace } from './stores/workspace';
import { ApiError, OmniPitchClient } from './api/client';
import './styles.css';

const apiClient=new OmniPitchClient({workspaceId:'sample-workspace'});

const nav: {route:Route;label:string}[]=[
  {route:'command',label:'Command center'},
  {route:'matches',label:'Matches'},
  {route:'studio',label:'Intelligence studio'},
  {route:'players',label:'Players'},
  {route:'coaching',label:'Coaching'},
  {route:'reports',label:'Reports'},
  {route:'models',label:'Data & models'}
];

function NavIcon({route}:{route:Route}){
  const paths:Record<Route,string[]|undefined>={
    command:['M4 4h6v7H4zM14 4h6v4h-6zM4 15h6v5H4zM14 12h6v8h-6z'],
    matches:['M4 5h16v14H4zM8 5v14m8-14v14M4 12h16'],
    studio:['M3 5h18v14H3zM12 5v14M3 12h18','M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z'],
    players:['M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4.5 21c.4-4.2 3-6.3 7.5-6.3s7.1 2.1 7.5 6.3'],
    coaching:['M5 4h14v16H5zM8 8h8M8 12h8M8 16h5'],
    reports:['M6 3h9l3 3v15H6zM14 3v4h4M9 12h6M9 16h6'],
    models:['m12 3-9 5 9 5 9-5-9-5ZM3 12l9 5 9-5M3 16l9 5 9-5']
  };
  return <svg aria-hidden="true" viewBox="0 0 24 24">{paths[route]?.map((path,index)=><path key={index} d={path}/>)}</svg>;
}

interface SavedMoment { id:string; eventId:string; clockMs:number; title:string; playerId:string; modelVersion:string; }
interface Assignment { id:string; momentId:string; player:string; prompt:string; status:'assigned'|'completed'; }

function useStored<T>(key:string,initial:T){
  const [value,setValue]=useState<T>(()=>{try{return JSON.parse(localStorage.getItem(key)??'null')??initial;}catch{return initial;}});
  useEffect(()=>localStorage.setItem(key,JSON.stringify(value)),[key,value]);
  return [value,setValue] as const;
}

export default function App(){
  const {state,dispatch}=useWorkspace();
  const [apiState,setApiState]=useState<'checking'|'connected'|'offline'>('checking');
  const [moments,setMoments]=useStored<SavedMoment[]>('omnipitch-moments',[]);
  const [assignments,setAssignments]=useStored<Assignment[]>('omnipitch-assignments',[]);

  useEffect(()=>{const controller=new AbortController();fetch('/api/v1/health',{signal:controller.signal}).then(response=>setApiState(response.ok?'connected':'offline')).catch(()=>setApiState('offline'));return()=>controller.abort();},[]);

  const content=state.route==='studio'?<Studio moments={moments} onMoments={setMoments} assignments={assignments} onAssignments={setAssignments}/>
    :state.route==='matches'?<Matches/>
    :state.route==='players'?<Players/>
    :state.route==='coaching'?<Coaching assignments={assignments}/>
    :state.route==='reports'?<Reports moments={moments}/>
    :state.route==='models'?<Models apiState={apiState}/>
    :<CommandCenter apiState={apiState} moments={moments} assignments={assignments}/>;

  return <div className="app">
    <aside className="sidebar" aria-label="Primary navigation">
      <button className="brand" onClick={()=>dispatch({type:'route',route:'command'})}><span className="brandMark">•</span><span><strong>OMNI<i>PITCH</i></strong><small>DECISION INTELLIGENCE</small></span></button>
      <nav>{nav.map(item=><button key={item.route} aria-label={item.label} className={state.route===item.route?'active':''} aria-current={state.route===item.route?'page':undefined} onClick={()=>dispatch({type:'route',route:item.route})}><NavIcon route={item.route}/><span>{item.label}</span>{item.route==='coaching'&&assignments.length>0?<em>{assignments.length}</em>:null}</button>)}</nav>
      <div className="privacy"><span>♧</span><div><strong>Private by default</strong><small>Workspace authorization enforced by the API.</small></div></div>
    </aside>
    <section className="workspace">
      <header className="topbar"><div className="workspaceName"><span>SA</span><div><small>WORKSPACE</small><strong>Sample Analysis</strong></div></div><div className="topStatus"><time>{formatMatchClock(state.clockMs)}</time><span className={`connection ${apiState}`}>{apiState==='connected'?'API connected':apiState==='checking'?'Checking API':'Local preview'}</span><span className="version">BASELINE 0.4</span><button aria-label="Analyst profile">RK</button></div></header>
      <main>{content}</main>
    </section>
  </div>;
}

function CommandCenter({apiState,moments,assignments}:{apiState:string;moments:SavedMoment[];assignments:Assignment[]}){
  const {dispatch}=useWorkspace();
  return <div className="page"><PageHeader eyebrow="SAMPLE ANALYSIS WORKSPACE" title="Evidence before answers." description="Import an authorized match, find a decision, inspect what the data supports, and turn it into training."/>
    <section className="hero"><div><span className="heroTag">OMNIPITCH PLATFORM</span><h2>See the options. Understand the evidence. Train the next decision.</h2><p>The full-stack workspace connects reproducible match analysis to human-reviewed coaching.</p><button className="primary" onClick={()=>dispatch({type:'route',route:'studio'})}>Open intelligence studio</button></div></section>
    <div className="statGrid"><Stat value={apiState==='connected'?'Connected':'Preview'} label="API state" detail="No hidden fixture fallback"/><Stat value="22 / 22" label="Tracked entities" detail="Synthetic test window"/><Stat value={String(moments.length)} label="Saved moments" detail="Evidence-linked"/><Stat value={String(assignments.length)} label="Assignments" detail="Coach-reviewed workflow"/></div>
    <div className="twoCol"><Card title="Release readiness"><Checklist items={['Canonical schema and guarded API','Deterministic intelligence baselines','Asynchronous job state machine','Reports, privacy and provenance']}/></Card><Card title="Honest capability gate"><p className="muted">Tracking replay and geometric pass analysis are enabled. Pose-driven perception abstains in this fixture because pose coverage is 0%.</p><span className="badge warn">POSE UNAVAILABLE</span></Card></div>
  </div>;
}

function Matches(){
  const {dispatch}=useWorkspace();
  const [file,setFile]=useState<File|null>(null);
  const [authorized,setAuthorized]=useState(false);
  const [hash,setHash]=useState('');
  const [assetKey,setAssetKey]=useState('');
  const [queueState,setQueueState]=useState<{kind:'idle'|'working'|'success'|'error';message:string}>({kind:'idle',message:''});
  useEffect(()=>{if(!file){setHash('');return;}file.arrayBuffer().then(data=>crypto.subtle.digest('SHA-256',data)).then(buffer=>setHash([...new Uint8Array(buffer)].slice(0,8).map(v=>v.toString(16).padStart(2,'0')).join('')));},[file]);
  const queueImport=async()=>{
    if(!file||!authorized||!assetKey.trim())return;
    setQueueState({kind:'working',message:'Validating bundle descriptor…'});
    try{
      const descriptor=JSON.parse(await file.text()) as {
        schema?:unknown;bundle_sha256?:unknown;attribution?:unknown;
        provider_match?:{id?:unknown;date_time?:unknown;home_team?:{short_name?:unknown};away_team?:{short_name?:unknown};competition_id?:unknown};
      };
      const provider=descriptor.provider_match;
      if(descriptor.schema!=='skillcorner-open-bundle-v1'||typeof descriptor.bundle_sha256!=='string'||!/^[a-fA-F0-9]{64}$/.test(descriptor.bundle_sha256))throw new Error('Choose a valid SkillCorner bundle.json descriptor.');
      if(!provider||typeof provider.id!=='number'||typeof provider.date_time!=='string'||typeof provider.home_team?.short_name!=='string'||typeof provider.away_team?.short_name!=='string')throw new Error('The provider match metadata is incomplete. Re-run the sample downloader.');
      if(typeof descriptor.attribution!=='string'||!descriptor.attribution.trim())throw new Error('The bundle must preserve provider attribution.');
      const result=await apiClient.createImport({
        provider:'skillcorner_open_data',source_match_id:String(provider.id),source_hash:descriptor.bundle_sha256,
        source_asset_key:assetKey.trim(),schema_version:descriptor.schema,kickoff_utc:provider.date_time,
        competition:`SkillCorner Open Data · competition ${String(provider.competition_id??'unknown')}`,
        home_team:provider.home_team.short_name,away_team:provider.away_team.short_name,pitch_length_m:105,pitch_width_m:68,
        attribution:descriptor.attribution,authorized:true,terms_confirmed:true,create_revision:false
      });
      setQueueState({kind:'success',message:result.match_id?`Already imported as match ${result.match_id}.`:`Import ${result.job_id} is ${result.status}. The durable worker will verify every asset checksum.`});
    }catch(error){
      const message=error instanceof ApiError?`${error.message} · request ${error.requestId??'unavailable'}`:error instanceof Error?error.message:'Import registration failed.';
      setQueueState({kind:'error',message});
    }
  };
  return <div className="page"><PageHeader eyebrow="MATCH LIBRARY" title="Evidence starts with the source." description="Versioned imports preserve checksums, provenance, pitch geometry, coverage and eligibility."/>
    <div className="notice"><strong>Synthetic test fixture</strong><span>The built-in match is not a real club or provider match. It exists to exercise the platform safely.</span></div>
    <Card title="Rivermouth FC 2 — 1 Northstar Athletic"><div className="matchMeta"><span>Provider<strong>Synthetic fixture</strong></span><span>Pitch<strong>105 × 68 m</strong></span><span>Tracking<strong>10 Hz · complete</strong></span><span>Pose<strong>Unavailable</strong></span><span>Status<strong className="green">Ready</strong></span></div><button className="primary" onClick={()=>dispatch({type:'select-match',matchId:'synthetic-rivermouth-northstar'})}>Open studio</button></Card>
    <Card title="Register authorized SkillCorner data"><div className="importGrid"><p className="muted">Download into private staging with <code>scripts/download_samples.py</code>, then select its small <code>bundle.json</code>. The browser registers metadata only; the worker reads the staged files and rejects checksum failures.</p><label className="drop"><input type="file" accept="application/json,.json" onChange={event=>{const next=event.target.files?.[0]??null;setFile(next);setQueueState({kind:'idle',message:''});}}/><strong>{file?file.name:'Choose staged bundle.json descriptor'}</strong><span>{file?`${(file.size/1024).toFixed(1)} KB · descriptor SHA-256 ${hash||'computing…'}`:'JSON descriptor · source assets stay in controlled staging'}</span></label><label className="importField"><span>Staging asset key</span><input value={assetKey} onChange={event=>setAssetKey(event.target.value)} placeholder="skillcorner/1996435/bundle.json" autoComplete="off"/><small>Path relative to OMNIPITCH_UPLOAD_STAGING_DIR; URLs and traversal are rejected.</small></label><label className="authorization"><input type="checkbox" checked={authorized} onChange={event=>setAuthorized(event.target.checked)}/><span><strong>I am authorized and accept the applicable source terms</strong><small>OmniPitch does not grant footage, provider, athlete, or club rights.</small></span></label><button className="primary" disabled={!file||!authorized||!assetKey.trim()||queueState.kind==='working'} onClick={queueImport}>{queueState.kind==='working'?'Registering…':'Queue validated import'}</button>{queueState.kind!=='idle'?<p className={`importFeedback ${queueState.kind}`} role="status">{queueState.message}</p>:null}</div></Card>
    <ClubPresets/>
  </div>;
}

function ClubPresets(){
  const [query,setQuery]=useState('');
  const [chosen,setChosen]=useStored<string>('omnipitch-club-preset','');
  const visible=clubPresets.filter(club=>`${club.name} ${club.short} ${club.competition}`.toLowerCase().includes(query.toLowerCase()));
  return <Card title="Club workspace presets"><div className="clubIntro"><p className="muted">All 20 official Premier League 2026/27 clubs plus the requested European clubs. Presets configure names and colors only—no private feed, badge, endorsement, or match statistic is implied.{chosen?` Active preset: ${clubPresets.find(club=>club.short===chosen)?.name}.`:''}</p><input aria-label="Search club presets" value={query} onChange={event=>setQuery(event.target.value)} placeholder="Search club or competition"/></div><div className="clubGrid">{visible.map(club=><article key={club.short} className={chosen===club.short?'chosen':''}><span style={{background:`linear-gradient(135deg, ${club.colors[0]} 0 50%, ${club.colors[1]} 50%)`}}>{club.short}</span><div><strong>{club.name}</strong><small>{club.competition} · {club.country}</small></div><button aria-pressed={chosen===club.short} aria-label={`Choose ${club.name}`} onClick={()=>setChosen(club.short)}>{chosen===club.short?'Active':'Choose'}</button></article>)}</div></Card>;
}

function Studio({moments,onMoments,assignments,onAssignments}:{moments:SavedMoment[];onMoments:(value:SavedMoment[])=>void;assignments:Assignment[];onAssignments:(value:Assignment[])=>void}){
  const {state,dispatch}=useWorkspace();
  const [mode,setMode]=useState<'tracking'|'proxy'|'options'>('tracking');
  const frameRef=useRef<number|undefined>(undefined);
  const selectedEvent=sampleEvents.find(event=>event.id===state.selectedEventId)??sampleEvents[0];
  const selectedPlayer=samplePlayers.find(player=>player.id===state.selectedPlayerId)??samplePlayers[6];
  const options=useMemo(()=>estimatePassOptions(samplePlayers,selectedPlayer.id,state.assumptions).slice(0,4),[selectedPlayer.id,state.assumptions]);

  useEffect(()=>{if(!state.playing)return;let previous=performance.now();const tick=(now:number)=>{const next=Math.min(1_888_000,state.clockMs+(now-previous)*state.speed);previous=now;dispatch({type:'clock',clockMs:next});if(next<1_888_000)frameRef.current=requestAnimationFrame(tick);else dispatch({type:'playing',playing:false});};frameRef.current=requestAnimationFrame(tick);return()=>{if(frameRef.current)cancelAnimationFrame(frameRef.current);};},[state.playing,state.speed]);

  const save=()=>{if(moments.some(moment=>moment.eventId===selectedEvent.id))return;onMoments([...moments,{id:crypto.randomUUID(),eventId:selectedEvent.id,clockMs:state.clockMs,title:selectedEvent.title,playerId:selectedPlayer.id,modelVersion:'baseline-0.4'}]);};
  const assign=()=>{let moment=moments.find(item=>item.eventId===selectedEvent.id);if(!moment){moment={id:crypto.randomUUID(),eventId:selectedEvent.id,clockMs:state.clockMs,title:selectedEvent.title,playerId:selectedPlayer.id,modelVersion:'baseline-0.4'};onMoments([...moments,moment]);}onAssignments([...assignments,{id:crypto.randomUUID(),momentId:moment.id,player:selectedPlayer.name,prompt:'Which supported option best balances progression and transition risk?',status:'assigned'}]);};
  return <div className="studioPage"><div className="sequenceBar"><div><small>ANALYSIS WINDOW · SYNTHETIC FIXTURE</small><strong>Central progression under pressure</strong></div><div><span className="badge warn">TEST DATA</span><button className="secondary" onClick={save}>{moments.some(moment=>moment.eventId===selectedEvent.id)?'Moment saved':'Save moment'}</button></div></div>
    <div className="studioGrid">
      <aside className="timeline"><div className="panelHead"><div><small>MATCH FEED</small><h2>Events</h2></div><span>FIRST HALF</span></div>{sampleEvents.map(event=><button key={event.id} className={event.id===selectedEvent.id?'selected':''} onClick={()=>dispatch({type:'select-event',eventId:event.id,playerId:event.playerId,clockMs:event.clockMs})}><time>{formatMatchClock(event.clockMs).slice(0,5)}</time><span><strong>{event.title}</strong><small>{event.detail}</small></span><em>{event.type[0].toUpperCase()}</em></button>)}</aside>
      <section className="pitchPanel"><div className="pitchTools"><div>{(['tracking','proxy','options'] as const).map(item=><button key={item} className={mode===item?'active':''} onClick={()=>setMode(item)}>{item==='proxy'?'Heading proxy':item[0].toUpperCase()+item.slice(1)}{item==='proxy'?<small> EXP</small>:null}</button>)}</div><span>MEASURED TRACKING</span></div><div className="canvasWrap"><PitchCanvas clockMs={state.clockMs} selectedPlayerId={state.selectedPlayerId} mode={mode} onSelectPlayer={playerId=>dispatch({type:'select-player',playerId})}/><span className="fixtureLabel">SYNTHETIC FIXTURE · 10 HZ</span></div><div className="playback"><button onClick={()=>dispatch({type:'select-event',eventId:selectedEvent.id,playerId:selectedEvent.playerId,clockMs:Math.max(1_864_000,state.clockMs-100)})}>Step back</button><button className="play" onClick={()=>dispatch({type:'playing',playing:!state.playing})}>{state.playing?'Pause':'Play'}</button><button onClick={()=>dispatch({type:'clock',clockMs:Math.min(1_888_000,state.clockMs+100)})}>Step forward</button><div><time>{formatMatchClock(state.clockMs)}</time><input aria-label="Match time" type="range" min="1864000" max="1888000" step="10" value={state.clockMs} onChange={event=>dispatch({type:'clock',clockMs:Number(event.target.value)})}/></div><select aria-label="Playback speed" value={state.speed} onChange={event=>dispatch({type:'speed',speed:Number(event.target.value)})}><option value="0.5">0.5×</option><option value="1">1×</option><option value="2">2×</option></select></div></section>
      <aside className="inspector"><div className="playerHead"><span>{selectedPlayer.number}</span><div><small>SELECTED PLAYER</small><h2>{selectedPlayer.name} <em>{selectedPlayer.role}</em></h2><p>{selectedPlayer.team==='home'?'Rivermouth':'Northstar'} · current frame</p></div></div><div className="tabs" role="tablist">{(['options','context','perception','simulate'] as InspectorTab[]).map(tab=><button role="tab" aria-selected={state.inspectorTab===tab} key={tab} onClick={()=>dispatch({type:'inspector',tab})}>{tab[0].toUpperCase()+tab.slice(1)}</button>)}</div><div className="inspectorBody">{state.inspectorTab==='options'?<Options options={options} eventPlayer={selectedEvent.playerId} selectedPlayer={selectedPlayer.id}/>:state.inspectorTab==='context'?<Context/>:state.inspectorTab==='perception'?<Perception/>:<Simulation onAssign={assign}/>}</div></aside>
    </div>
  </div>;
}

function Options({options,eventPlayer,selectedPlayer}:{options:ReturnType<typeof estimatePassOptions>;eventPlayer:string;selectedPlayer:string}){
  const contextOnly=eventPlayer!==selectedPlayer;
  return <><div className="inspectorTitle"><strong>Supported passing options</strong><span className="badge warn">GEOMETRIC</span></div>{contextOnly?<div className="abstain"><strong>Context-only selection</strong><p>This player did not perform the selected event. OmniPitch will not relabel another player’s action as measured evidence.</p></div>:null}<div className="optionList">{options.map((option,index)=><article key={option.target.id}><span>{option.target.number}</span><div><strong>{option.target.name} · {option.target.role}</strong><small>{option.distanceM.toFixed(1)} m · lane {option.laneClearanceM.toFixed(1)} m</small></div><div><strong>{Math.round(option.feasibility*100)}%</strong><small>±{Math.round(option.uncertainty*100)} pts</small></div>{index===0&&!contextOnly?<em>ACTUAL EVENT TARGET</em>:null}</article>)}</div><p className="methodNote">Deterministic geometric estimates—not calibrated completion probabilities or player-intent claims.</p></>;
}

function Context(){return <><div className="inspectorTitle"><strong>Evidence context</strong><span className="badge good">CAUSAL WINDOW</span></div><div className="metricGrid"><Metric label="Tracking coverage" value="96%" detail="synthetic window"/><Metric label="Pose coverage" value="0%" detail="ineligible"/><Metric label="Window" value="−3.0 s" detail="pre-reception"/><Metric label="Entities" value="22" detail="identity matched"/></div><Checklist items={['Clock monotonicity passed','Pitch bounds passed','Future frames excluded','Pose output suppressed']}/></>}
function Perception(){return <><div className="inspectorTitle"><strong>Perception intelligence</strong><span className="badge warn">ABSTAIN</span></div><div className="abstain"><strong>Pose-driven visibility unavailable</strong><p>No head or shoulder landmarks exist in this fixture. Movement heading can be explored as an explicitly weaker proxy; it is not gaze or attention.</p></div><Checklist items={['Player positions: measured','Velocity: estimated','Head orientation: missing','Visual attention: not measured']}/></>}
function Simulation({onAssign}:{onAssign:()=>void}){const {state,dispatch}=useWorkspace();const fields:[keyof typeof state.assumptions,string,number,number,number,string][]=[['reactionTimeS','Reaction time',.3,1.2,.05,'s'],['passSpeedMps','Pass speed',10,28,1,'m/s'],['scanAngleDeg','Scan angle',-90,90,5,'°'],['scanDurationS','Scan duration',.15,1.2,.05,'s']];return <><div className="inspectorTitle"><strong>Assumption laboratory</strong><span className="badge warn">SIMULATED</span></div>{fields.map(([key,label,min,max,step,unit])=><label className="range" key={key}><span>{label}<output>{state.assumptions[key]} {unit}</output></span><input type="range" min={min} max={max} step={step} value={state.assumptions[key]} onChange={event=>dispatch({type:'assumption',key,value:Number(event.target.value)})}/></label>)}<p className="methodNote">Changes recompute geometry and timing. Counterfactual outputs remain conditional simulations.</p><div className="buttonRow"><button className="secondary" onClick={()=>dispatch({type:'reset-assumptions'})}>Reset</button><button className="primary" onClick={onAssign}>Assign moment</button></div></>}

function Players(){return <div className="page"><PageHeader eyebrow="PLAYER PROFILES" title="Evidence-linked development, never a black-box rank." description="Every aggregate retains denominators, role filters, uncertainty and drill-down sequences."/><div className="notice"><strong>Synthetic profile</strong><span>Values below are illustrative test-fixture summaries, not athlete assessments.</span></div><div className="twoCol"><Card title="M. Costa · #8"><div className="profile"><span>8</span><div><h3>Central midfielder</h3><p>3 eligible moments · 96% tracking · 0% pose</p></div></div><Checklist items={['Underlying sequences available','Role-matched comparison suppressed','Minimum sample: 20 receptions']}/></Card><Card title="Option availability"><div className="bars">{[78,64,39,22].map((height,index)=><div key={height}><i style={{height:`${height}%`}}/><span>{['Low','Medium','High','Very high'][index]}</span></div>)}</div></Card></div></div>}
function Coaching({assignments}:{assignments:Assignment[]}){return <div className="page"><PageHeader eyebrow="COACHING WORKSPACE" title="Ask first. Reveal evidence second." description="Assignments preserve the moment, model version and coach-reviewed feedback."/><div className="notice"><strong>Access-controlled workflow</strong><span>Production players see only authorized assignments and their own feedback.</span></div><div className="cardGrid">{assignments.length?assignments.map(item=><Card key={item.id} title={item.player}><p>{item.prompt}</p><span className="badge good">{item.status.toUpperCase()}</span></Card>):<Card title="No assignments yet"><p className="muted">Open a studio moment, choose Simulate, and assign it to the selected player.</p></Card>}</div></div>}
function Reports({moments}:{moments:SavedMoment[]}){const exportCsv=()=>{const body=['id,clock,event,player,model',...moments.map(item=>[item.id,formatMatchClock(item.clockMs),item.title,item.playerId,item.modelVersion].map(value=>`"${String(value).replaceAll('"','""')}"`).join(','))].join('\n');const url=URL.createObjectURL(new Blob([body],{type:'text/csv'}));const link=document.createElement('a');link.href=url;link.download='omnipitch-evidence.csv';link.click();URL.revokeObjectURL(url);};return <div className="page"><PageHeader eyebrow="REPORTS" title="Every claim stays linked to evidence." description="Exports carry provenance, versions, warnings and moment IDs."/><div className="cardGrid"><Card title="Sequence register"><p>{moments.length} saved evidence moments.</p><button className="primary" onClick={exportCsv} disabled={!moments.length}>Export CSV</button></Card><Card title="Printable evidence report"><p className="muted">HTML/PDF generation is queued through the reports service in production.</p><span className="badge">VERSIONED</span></Card><Card title="Research export"><p className="muted">Canonical records include configuration hashes, model versions, seeds and eligibility.</p><span className="badge">REPRODUCIBLE</span></Card></div></div>}
function Models({apiState}:{apiState:string}){return <div className="page"><PageHeader eyebrow="DATA & MODELS" title="Know what is measured—and what is not." description="Capability gates prevent unsupported predictions from reaching the interface."/><div className="cardGrid"><ModelCard title="Tracking replay" state="STABLE" text="Measured coordinates with explicit observed and interpolated flags."/><ModelCard title="Pass geometry" state="BASELINE" text="Deterministic physical feasibility; calibration is a separate model gate."/><ModelCard title="Perception" state="ABSTAIN" text="Pose-dependent output is suppressed when required landmarks are missing."/><ModelCard title="Belief & scan value" state="EXPERIMENTAL" text="Causal-history information model with deterministic seed and uncertainty."/><ModelCard title="Counterfactual rollout" state="EXPERIMENTAL" text="Short-horizon conditional forecast; never an alternate-history fact."/><ModelCard title="Platform API" state={apiState.toUpperCase()} text="Workspace authorization, request IDs and bounded resource queries."/></div></div>}

function PageHeader({eyebrow,title,description}:{eyebrow:string;title:string;description:string}){return <header className="pageHeader"><small>{eyebrow}</small><h1>{title}</h1><p>{description}</p></header>}
function Card({title,children}:{title:string;children:React.ReactNode}){return <section className="card"><h2>{title}</h2>{children}</section>}
function Stat({value,label,detail}:{value:string;label:string;detail:string}){return <div className="stat"><strong>{value}</strong><span>{label}</span><small>{detail}</small></div>}
function Metric({label,value,detail}:{label:string;value:string;detail:string}){return <div className="metric"><span>{label}</span><strong>{value}</strong><small>{detail}</small></div>}
function Checklist({items}:{items:string[]}){return <ul className="checklist">{items.map(item=><li key={item}>{item}</li>)}</ul>}
function ModelCard({title,state,text}:{title:string;state:string;text:string}){return <Card title={title}><span className={`badge ${state==='ABSTAIN'||state==='EXPERIMENTAL'?'warn':'good'}`}>{state}</span><p className="muted">{text}</p></Card>}
