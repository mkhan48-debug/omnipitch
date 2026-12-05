export interface SamplePlayer {
  id: string;
  team: 'home' | 'away';
  number: number;
  name: string;
  role: string;
  x: number;
  y: number;
  phase: number;
}

export interface SampleEvent {
  id: string;
  clockMs: number;
  type: 'reception' | 'pressure' | 'pass' | 'turnover';
  title: string;
  detail: string;
  playerId: string;
  targetId?: string;
}

const home = [
  [1,'A. Reed','GK',8,34],[2,'T. Hale','RB',27,57],[4,'S. Novak','CB',25,40],
  [5,'D. Mensah','CB',25,24],[3,'E. Vidal','LB',31,9],[6,'L. Chen','DM',42,39],
  [8,'M. Costa','CM',52,25],[10,'K. Diallo','AM',64,36],[7,'R. Park','RW',70,57],
  [11,'J. Okafor','LW',71,12],[9,'N. Silva','ST',78,32]
] as const;
const away = [
  [1,'P. Singh','GK',98,34],[2,'Y. Ito','RB',76,11],[4,'O. Grant','CB',81,25],
  [5,'B. Rossi','CB',82,43],[3,'I. Salim','LB',75,57],[6,'C. Bell','DM',65,28],
  [8,'F. Marin','CM',57,39],[10,'A. Karim','AM',48,46],[7,'V. Sousa','RW',39,12],
  [11,'M. Fox','LW',41,59],[9,'G. King','ST',35,34]
] as const;

export const samplePlayers: SamplePlayer[] = [
  ...home.map((player,index) => ({ id:`home-${player[0]}`,team:'home' as const,number:player[0],name:player[1],role:player[2],x:player[3],y:player[4],phase:index*.47 })),
  ...away.map((player,index) => ({ id:`away-${player[0]}`,team:'away' as const,number:player[0],name:player[1],role:player[2],x:player[3],y:player[4],phase:index*.51+.2 }))
];

export const sampleEvents: SampleEvent[] = [
  { id:'event-3104000',clockMs:1_864_000,type:'reception',title:'M. Costa receives',detail:'Left half-space · medium pressure',playerId:'home-8',targetId:'home-11' },
  { id:'event-3106400',clockMs:1_866_400,type:'pressure',title:'Pressure arrives',detail:'F. Marin closes from blind side',playerId:'home-8' },
  { id:'event-3108100',clockMs:1_868_100,type:'pass',title:'Progressive pass',detail:'M. Costa → J. Okafor · completed',playerId:'home-8',targetId:'home-11' },
  { id:'event-3110800',clockMs:1_870_800,type:'reception',title:'J. Okafor receives',detail:'Wide left · low pressure',playerId:'home-11',targetId:'home-10' },
  { id:'event-3113200',clockMs:1_873_200,type:'pass',title:'Cutback pass',detail:'J. Okafor → K. Diallo',playerId:'home-11',targetId:'home-10' },
  { id:'event-3115900',clockMs:1_875_900,type:'pressure',title:'Two-player press',detail:'Northstar collapse centrally',playerId:'home-10' }
];

export function formatMatchClock(ms: number) {
  const minute=Math.floor(ms/60_000);
  const second=Math.floor((ms%60_000)/1_000);
  const millis=ms%1_000;
  return `${String(minute).padStart(2,'0')}:${String(second).padStart(2,'0')}.${String(millis).padStart(3,'0')}`;
}
