(() => {
  'use strict';

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
  const lerp = (a, b, t) => a + (b - a) * t;
  const STORAGE = 'omnipitch-preview-v1';

  const icons = {
    pitch: '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 5h18v14H3zM8 12h8M12 8v8"/><circle cx="12" cy="12" r="2.5"/></svg>',
    upload: '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 16V4M8 8l4-4 4 4M4 15v5h16v-5"/></svg>',
    bookmark: '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M6 4h12v17l-6-4-6 4z"/></svg>',
    check: '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="m5 12 4 4L19 6"/></svg>',
    warning: '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 3 2.8 20h18.4L12 3Z"/><path d="M12 9v5M12 17h.01"/></svg>',
    report: '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M6 3h9l3 3v15H6zM14 3v4h4M9 12h6M9 16h6"/></svg>',
    layers: '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 3 3 8l9 5 9-5-9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/></svg>',
    user: '<svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="8" r="3"/><path d="M5 21c.3-4.4 2.7-7 7-7s6.7 2.6 7 7"/></svg>',
    clock: '<svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><path d="M12 7v5l3 2"/></svg>'
  };

  const players = [
    { id:'h1', team:'home', number:1, name:'A. Reed', role:'GK', x:8, y:34, dx:.2, dy:1.2, phase:.2 },
    { id:'h2', team:'home', number:2, name:'T. Hale', role:'RB', x:27, y:57, dx:2.1, dy:1.4, phase:1.2 },
    { id:'h4', team:'home', number:4, name:'S. Novak', role:'CB', x:25, y:40, dx:1.1, dy:1.0, phase:2.5 },
    { id:'h5', team:'home', number:5, name:'D. Mensah', role:'CB', x:25, y:24, dx:1.2, dy:1.1, phase:.8 },
    { id:'h3', team:'home', number:3, name:'E. Vidal', role:'LB', x:31, y:9, dx:2.4, dy:1.3, phase:1.8 },
    { id:'h6', team:'home', number:6, name:'L. Chen', role:'DM', x:42, y:39, dx:2.0, dy:1.6, phase:2.1 },
    { id:'h8', team:'home', number:8, name:'M. Costa', role:'CM', x:52, y:25, dx:2.8, dy:2.0, phase:.4 },
    { id:'h10', team:'home', number:10, name:'K. Diallo', role:'AM', x:64, y:36, dx:2.6, dy:2.2, phase:1.1 },
    { id:'h7', team:'home', number:7, name:'R. Park', role:'RW', x:70, y:57, dx:3.0, dy:1.5, phase:2.7 },
    { id:'h11', team:'home', number:11, name:'J. Okafor', role:'LW', x:71, y:12, dx:3.2, dy:1.8, phase:1.7 },
    { id:'h9', team:'home', number:9, name:'N. Silva', role:'ST', x:78, y:32, dx:2.4, dy:1.9, phase:.9 },
    { id:'a1', team:'away', number:1, name:'P. Singh', role:'GK', x:98, y:34, dx:.3, dy:1.0, phase:1.4 },
    { id:'a2', team:'away', number:2, name:'Y. Ito', role:'RB', x:76, y:11, dx:1.8, dy:1.4, phase:2.2 },
    { id:'a4', team:'away', number:4, name:'O. Grant', role:'CB', x:81, y:25, dx:1.3, dy:1.5, phase:.1 },
    { id:'a5', team:'away', number:5, name:'B. Rossi', role:'CB', x:82, y:43, dx:1.6, dy:1.2, phase:1.6 },
    { id:'a3', team:'away', number:3, name:'I. Salim', role:'LB', x:75, y:57, dx:2.0, dy:1.0, phase:2.9 },
    { id:'a6', team:'away', number:6, name:'C. Bell', role:'DM', x:65, y:28, dx:2.1, dy:1.7, phase:1.0 },
    { id:'a8', team:'away', number:8, name:'F. Marin', role:'CM', x:57, y:39, dx:2.6, dy:2.0, phase:2.0 },
    { id:'a10', team:'away', number:10, name:'A. Karim', role:'AM', x:48, y:46, dx:2.4, dy:1.7, phase:.5 },
    { id:'a7', team:'away', number:7, name:'V. Sousa', role:'RW', x:39, y:12, dx:2.5, dy:1.5, phase:1.3 },
    { id:'a11', team:'away', number:11, name:'M. Fox', role:'LW', x:41, y:59, dx:3.0, dy:1.3, phase:2.6 },
    { id:'a9', team:'away', number:9, name:'G. King', role:'ST', x:35, y:34, dx:2.2, dy:1.6, phase:.7 }
  ];

  const events = [
    { id:'e1', t:0, clock:'31:04', type:'reception', title:'M. Costa receives', detail:'Left half-space · medium pressure', playerId:'h8', targetId:'h11', sequence:'Central progression under pressure' },
    { id:'e2', t:2.4, clock:'31:06', type:'pressure', title:'Pressure arrives', detail:'F. Marin closes from blind side', playerId:'h8', targetId:'h11', sequence:'Blind-side pressure' },
    { id:'e3', t:4.1, clock:'31:08', type:'pass', title:'Progressive pass', detail:'M. Costa → J. Okafor · completed', playerId:'h8', targetId:'h11', sequence:'Wide progression' },
    { id:'e4', t:6.8, clock:'31:10', type:'reception', title:'J. Okafor receives', detail:'Wide left · low pressure', playerId:'h11', targetId:'h10', sequence:'Wide reception' },
    { id:'e5', t:9.2, clock:'31:13', type:'pass', title:'Cutback pass', detail:'J. Okafor → K. Diallo', playerId:'h11', targetId:'h10', sequence:'Final-third entry' },
    { id:'e6', t:11.9, clock:'31:16', type:'pressure', title:'Two-player press', detail:'Northstar collapse centrally', playerId:'h10', targetId:'h9', sequence:'Central pressure' },
    { id:'e7', t:14.6, clock:'31:19', type:'turnover', title:'Possession contested', detail:'Interception at edge of area', playerId:'h10', targetId:'h9', sequence:'Transition risk' },
    { id:'e8', t:17.3, clock:'31:21', type:'reception', title:'F. Marin recovers', detail:'Defensive transition · high pressure', playerId:'a8', targetId:'a7', sequence:'Counter-press exit' },
    { id:'e9', t:20.1, clock:'31:24', type:'pass', title:'Switch initiated', detail:'F. Marin → V. Sousa', playerId:'a8', targetId:'a7', sequence:'Opposition switch' },
    { id:'e10', t:23.2, clock:'31:27', type:'pressure', title:'Touchline pressure', detail:'R. Park closes passing lane', playerId:'a7', targetId:'a9', sequence:'Wide containment' }
  ];

  const clubs = [
    { name:'AFC Bournemouth', short:'BOU', league:'Premier League', country:'England', colors:['#d71920','#111111'] },
    { name:'Arsenal', short:'ARS', league:'Premier League', country:'England', colors:['#db0007','#f5f5f5'] },
    { name:'Aston Villa', short:'AVL', league:'Premier League', country:'England', colors:['#670e36','#95bfe5'] },
    { name:'Brentford', short:'BRE', league:'Premier League', country:'England', colors:['#e30613','#f5f5f5'] },
    { name:'Brighton & Hove Albion', short:'BHA', league:'Premier League', country:'England', colors:['#0057b8','#ffffff'] },
    { name:'Chelsea', short:'CHE', league:'Premier League', country:'England', colors:['#034694','#ffffff'] },
    { name:'Coventry City', short:'COV', league:'Premier League', country:'England', colors:['#59cbe8','#102b4e'] },
    { name:'Crystal Palace', short:'CRY', league:'Premier League', country:'England', colors:['#1b458f','#c4122e'] },
    { name:'Everton', short:'EVE', league:'Premier League', country:'England', colors:['#003399','#ffffff'] },
    { name:'Fulham', short:'FUL', league:'Premier League', country:'England', colors:['#ffffff','#111111'] },
    { name:'Hull City', short:'HUL', league:'Premier League', country:'England', colors:['#f5a12d','#111111'] },
    { name:'Ipswich Town', short:'IPS', league:'Premier League', country:'England', colors:['#0044aa','#ffffff'] },
    { name:'Leeds United', short:'LEE', league:'Premier League', country:'England', colors:['#ffcd00','#1d428a'] },
    { name:'Liverpool', short:'LIV', league:'Premier League', country:'England', colors:['#c8102e','#00b2a9'] },
    { name:'Manchester City', short:'MCI', league:'Premier League', country:'England', colors:['#6cabdd','#ffffff'] },
    { name:'Manchester United', short:'MUN', league:'Premier League', country:'England', colors:['#da291c','#fbe122'] },
    { name:'Newcastle United', short:'NEW', league:'Premier League', country:'England', colors:['#111111','#ffffff'] },
    { name:'Nottingham Forest', short:'NFO', league:'Premier League', country:'England', colors:['#dd0000','#ffffff'] },
    { name:'Sunderland', short:'SUN', league:'Premier League', country:'England', colors:['#eb172b','#ffffff'] },
    { name:'Tottenham Hotspur', short:'TOT', league:'Premier League', country:'England', colors:['#132257','#ffffff'] },
    { name:'FC Barcelona', short:'BAR', league:'LaLiga', country:'Spain', colors:['#004d98','#a50044'] },
    { name:'Real Madrid CF', short:'RMA', league:'LaLiga', country:'Spain', colors:['#ffffff','#febd11'] },
    { name:'Paris Saint-Germain', short:'PSG', league:'Ligue 1', country:'France', colors:['#004170','#da291c'] },
    { name:'FC Bayern München', short:'FCB', league:'Bundesliga', country:'Germany', colors:['#dc052d','#0066b2'] },
    { name:'Juventus', short:'JUV', league:'Serie A', country:'Italy', colors:['#111111','#ffffff'] },
    { name:'Inter Milan', short:'INT', league:'Serie A', country:'Italy', colors:['#00529f','#111111'] }
  ];

  const defaults = {
    view: 'studio',
    currentTime: 0,
    playing: false,
    speed: 1,
    selectedEventId: 'e1',
    selectedPlayerId: 'h8',
    selectedOptionId: 'h11',
    inspectorTab: 'options',
    pitchMode: 'tracking',
    overlays: { labels:true, trails:true, pressure:false },
    assumptions: { reaction:.65, passSpeed:18, scanAngle:35, scanDuration:.45 },
    moments: [],
    assignments: [],
    importedMatches: [],
    selectedClub: null
  };

  function loadState() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE) || '{}');
      return {
        ...defaults,
        ...saved,
        playing: false,
        overlays: { ...defaults.overlays, ...(saved.overlays || {}) },
        assumptions: { ...defaults.assumptions, ...(saved.assumptions || {}) }
      };
    } catch {
      return { ...defaults, overlays:{...defaults.overlays}, assumptions:{...defaults.assumptions} };
    }
  }

  const state = loadState();
  let lastFrame = performance.now();
  let canvasLayout = null;
  let hoverPlayerId = null;
  let fileDraft = null;
  let importStep = 1;
  let activeFilter = 'all';
  let perceptionProxy = false;

  function persist() {
    const save = { ...state, playing:false };
    localStorage.setItem(STORAGE, JSON.stringify(save));
  }

  function playerById(id) { return players.find(player => player.id === id) || players[6]; }
  function eventById(id) { return events.find(event => event.id === id) || events[0]; }
  function selectedEvent() { return eventById(state.selectedEventId); }
  function selectedPlayer() { return playerById(state.selectedPlayerId); }

  function formatClock(seconds = state.currentTime, milliseconds = true) {
    const total = 31 * 60 + 4 + seconds;
    const minutes = Math.floor(total / 60);
    const secs = Math.floor(total % 60);
    const ms = Math.floor((total - Math.floor(total)) * 1000);
    return `${String(minutes).padStart(2,'0')}:${String(secs).padStart(2,'0')}${milliseconds ? `.${String(ms).padStart(3,'0')}` : ''}`;
  }

  function showToast(title, message, symbol = '✓') {
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.innerHTML = `<i>${symbol}</i><div><strong>${title}</strong><span>${message}</span></div>`;
    $('#toastRegion').append(toast);
    setTimeout(() => toast.remove(), 3400);
  }

  function getPositions(time = state.currentTime) {
    return players.map((player, index) => {
      const drift = Math.sin(time * .26 + player.phase);
      const cross = Math.cos(time * .18 + player.phase * 1.4);
      const transition = time > 14 ? (time - 14) * (player.team === 'away' ? -.12 : -.08) : 0;
      return {
        ...player,
        x: clamp(player.x + drift * player.dx + transition, 2, 103),
        y: clamp(player.y + cross * player.dy + Math.sin(time * .1 + index) * .45, 2, 66),
        orientation: player.team === 'home' ? -.1 + Math.sin(time * .22 + index) * .38 : Math.PI + Math.sin(time * .19 + index) * .36,
        quality: index % 7 === 0 ? .82 : .96
      };
    });
  }

  function distance(a, b) { return Math.hypot(a.x - b.x, a.y - b.y); }
  function pointSegmentDistance(point, a, b) {
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    if (!dx && !dy) return distance(point, a);
    const t = clamp(((point.x-a.x)*dx + (point.y-a.y)*dy) / (dx*dx + dy*dy), 0, 1);
    return distance(point, { x:a.x+t*dx, y:a.y+t*dy });
  }

  function calculateOptions() {
    const positions = getPositions(state.currentTime);
    const actor = positions.find(player => player.id === state.selectedPlayerId) || positions[6];
    const event=selectedEvent();
    const actorOwnsEvent=actor.id===event.playerId;
    const opponents = positions.filter(player => player.team !== actor.team);
    const teammates = positions.filter(player => player.team === actor.team && player.id !== actor.id);
    const { reaction, passSpeed, scanAngle, scanDuration } = state.assumptions;
    const forward = actor.team === 'home' ? 1 : -1;

    const ranked=teammates.map(target => {
      const laneDistance = distance(actor, target);
      const nearestLane = Math.min(...opponents.map(opponent => pointSegmentDistance(opponent, actor, target)));
      const nearestTarget = Math.min(...opponents.map(opponent => distance(opponent, target)));
      const travel = laneDistance / passSpeed;
      const progression = (target.x - actor.x) * forward;
      const angle = Math.abs(Math.atan2(target.y - actor.y, (target.x - actor.x) * forward) * 180 / Math.PI);
      const turnPenalty = clamp((angle - (65 + scanAngle * .18)) / 100, 0, .24);
      const interceptRisk = clamp((6.3 - nearestLane) / 9 + reaction * .11 + travel * .06, .03, .92);
      const pressureRisk = clamp((5.5 - nearestTarget) / 8, 0, .5);
      const feasibility = clamp(.93 - laneDistance / 145 - interceptRisk * .48 - pressureRisk * .18 - turnPenalty + (passSpeed-18)*.004, .05, .96);
      const utility = clamp(progression / 42 + (105-target.x) * forward * -.002 + feasibility * .36 - scanDuration * .018, -.28, .72);
      const uncertainty = clamp(.06 + laneDistance / 420 + interceptRisk * .12 + Math.abs(scanAngle) / 1600, .07, .28);
      return {
        ...target,
        distance: laneDistance,
        lane: nearestLane,
        travel,
        progression,
        feasibility,
        utility,
        turnover: 1 - feasibility,
        uncertainty,
        actual: actorOwnsEvent && target.id === event.targetId
      };
    }).sort((a,b) => (b.utility * b.feasibility) - (a.utility * a.feasibility));
    const visible=ranked.slice(0,4);
    const actual=ranked.find(option=>option.actual);
    if(actual && !visible.some(option=>option.id===actual.id)) visible[visible.length-1]=actual;
    return visible.sort((a,b)=>Number(b.actual)-Number(a.actual) || (b.utility*b.feasibility)-(a.utility*a.feasibility));
  }

  function updateClockUI() {
    const clock = formatClock();
    $('#globalClock').textContent = clock;
    $('#playbackClock').textContent = clock;
    $('#timeScrubber').value = state.currentTime;
  }

  function renderEventTicks() {
    $('#eventTicks').innerHTML = events.map(event => `<i class="event-tick" style="left:${event.t/24*100}%"></i>`).join('');
  }

  function renderEvents() {
    const query = ($('#eventSearch').value || '').trim().toLowerCase();
    const filtered = events.filter(event => {
      const matchesFilter = activeFilter === 'all' || event.type === activeFilter;
      const matchesQuery = !query || `${event.title} ${event.detail}`.toLowerCase().includes(query);
      return matchesFilter && matchesQuery;
    });
    $('#eventList').innerHTML = filtered.length ? filtered.map(event => `
      <button type="button" class="event-card ${event.id === state.selectedEventId ? 'active' : ''}" data-event-id="${event.id}" aria-pressed="${event.id === state.selectedEventId}">
        <time>${event.clock}</time>
        <span><strong>${event.title}</strong><span>${event.detail}</span></span>
        <i class="event-icon ${event.type}">${event.type === 'reception' ? 'R' : event.type === 'pressure' ? 'P' : event.type === 'pass' ? '→' : '!'}</i>
      </button>`).join('') : '<div class="mini-empty" style="padding:22px 15px">No events match this filter.</div>';
    $$('[data-event-id]').forEach(button => button.addEventListener('click', () => selectEvent(button.dataset.eventId)));
  }

  function selectEvent(id) {
    const event = eventById(id);
    state.selectedEventId = event.id;
    state.selectedPlayerId = event.playerId;
    state.selectedOptionId = event.targetId;
    state.currentTime = event.t;
    state.playing = false;
    $('#playButton').classList.remove('playing');
    $('#playButton').setAttribute('aria-label','Play tracking replay');
    $('#selectedSequenceTitle').textContent = event.sequence;
    renderEvents();
    renderPlayerHeader();
    renderInspector();
    updateClockUI();
    persist();
  }

  function renderPlayerHeader() {
    const player = selectedPlayer();
    $('#playerAvatar').textContent = player.number;
    $('#playerAvatar').style.color = player.team === 'home' ? 'var(--home)' : 'var(--away)';
    $('#playerAvatar').style.borderColor = player.team === 'home' ? 'rgba(88,215,251,.42)' : 'rgba(255,116,107,.42)';
    $('#playerName').innerHTML = `${player.name} <small>${player.role}</small>`;
    $('#playerContext').textContent = `${selectedEvent().type[0].toUpperCase()+selectedEvent().type.slice(1)} · ${player.team === 'home' ? 'Rivermouth' : 'Northstar'}`;
  }

  function setupCanvas() {
    const canvas = $('#pitchCanvas');
    const ctx = canvas.getContext('2d');
    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr,0,0,dpr,0,0);
      const outer = 20;
      const availableW = Math.max(100, rect.width - outer * 2);
      const availableH = Math.max(80, rect.height - outer * 2);
      const ratio = 105/68;
      let w = availableW;
      let h = w / ratio;
      if (h > availableH) { h = availableH; w = h * ratio; }
      canvasLayout = { x:(rect.width-w)/2, y:(rect.height-h)/2, w, h, rect, dpr };
      drawPitch(ctx);
    };
    new ResizeObserver(resize).observe(canvas);
    resize();

    canvas.addEventListener('pointermove', event => {
      if (!canvasLayout) return;
      const rect = canvas.getBoundingClientRect();
      const point = { x:event.clientX-rect.left, y:event.clientY-rect.top };
      const positions = getPositions();
      let nearest = null;
      let nearestDistance = 22;
      positions.forEach(player => {
        const screen = worldToScreen(player.x, player.y);
        const d = Math.hypot(point.x-screen.x, point.y-screen.y);
        if (d < nearestDistance) { nearestDistance = d; nearest = player; }
      });
      hoverPlayerId = nearest?.id || null;
      const tooltip = $('#pitchTooltip');
      if (nearest) {
        tooltip.hidden = false;
        tooltip.style.left = `${clamp(point.x+13, 8, rect.width-150)}px`;
        tooltip.style.top = `${clamp(point.y+13, 8, rect.height-58)}px`;
        tooltip.innerHTML = `<strong>#${nearest.number} ${nearest.name}</strong><br><span style="color:var(--muted)">${nearest.role} · ${nearest.quality < .9 ? 'Interpolated sample' : 'Observed sample'}</span>`;
      } else tooltip.hidden = true;
    });
    canvas.addEventListener('pointerleave', () => { hoverPlayerId = null; $('#pitchTooltip').hidden = true; });
    canvas.addEventListener('click', event => {
      const rect=canvas.getBoundingClientRect();
      const point={x:event.clientX-rect.left,y:event.clientY-rect.top};
      let selectedId=hoverPlayerId;
      let nearestDistance=24;
      getPositions().forEach(player=>{
        const screen=worldToScreen(player.x,player.y);
        const d=Math.hypot(point.x-screen.x,point.y-screen.y);
        if(d<nearestDistance){nearestDistance=d;selectedId=player.id;}
      });
      if (!selectedId) return;
      state.selectedPlayerId = selectedId;
      renderPlayerHeader();
      renderInspector();
      persist();
    });
  }

  function worldToScreen(x, y) {
    if (!canvasLayout) return {x:0,y:0};
    return {
      x: canvasLayout.x + (x/105) * canvasLayout.w,
      y: canvasLayout.y + (y/68) * canvasLayout.h
    };
  }

  function drawPitch(ctx) {
    if (!canvasLayout) return;
    const { rect, x, y, w, h } = canvasLayout;
    ctx.clearRect(0,0,rect.width,rect.height);

    const background = ctx.createRadialGradient(rect.width/2, rect.height/2, 10, rect.width/2, rect.height/2, Math.max(rect.width,rect.height)*.7);
    background.addColorStop(0,'#0a1b22');
    background.addColorStop(1,'#040b12');
    ctx.fillStyle = background;
    ctx.fillRect(0,0,rect.width,rect.height);

    ctx.save();
    roundedRect(ctx,x,y,w,h,10);
    ctx.clip();
    const field = ctx.createLinearGradient(x,y,x+w,y+h);
    field.addColorStop(0,'#12664c');
    field.addColorStop(.48,'#0b513e');
    field.addColorStop(1,'#073b30');
    ctx.fillStyle = field;
    ctx.fillRect(x,y,w,h);
    for (let band=0; band<10; band++) {
      ctx.fillStyle = band%2 ? 'rgba(255,255,255,.024)' : 'rgba(0,0,0,.052)';
      ctx.fillRect(x+band*w/10,y,w/10,h);
    }
    const grain = ctx.createLinearGradient(x,y,x,y+h);
    grain.addColorStop(0,'rgba(255,255,255,.035)');
    grain.addColorStop(.5,'rgba(255,255,255,0)');
    grain.addColorStop(1,'rgba(0,0,0,.06)');
    ctx.fillStyle = grain;
    ctx.fillRect(x,y,w,h);
    const edgeShade = ctx.createRadialGradient(x+w/2,y+h/2,Math.min(w,h)*.12,x+w/2,y+h/2,Math.max(w,h)*.62);
    edgeShade.addColorStop(0,'rgba(0,0,0,0)');
    edgeShade.addColorStop(.72,'rgba(0,0,0,.025)');
    edgeShade.addColorStop(1,'rgba(0,0,0,.18)');
    ctx.fillStyle=edgeShade;
    ctx.fillRect(x,y,w,h);
    ctx.restore();

    const sx = w/105, sy = h/68;
    ctx.save();
    ctx.strokeStyle = 'rgba(236,250,245,.8)';
    ctx.lineWidth = Math.max(1, w/850);
    ctx.strokeRect(x+.5,y+.5,w-1,h-1);
    ctx.beginPath();
    ctx.moveTo(x+w/2,y); ctx.lineTo(x+w/2,y+h);
    ctx.stroke();
    ctx.beginPath(); ctx.arc(x+w/2,y+h/2,9.15*sx,0,Math.PI*2); ctx.stroke();
    ctx.fillStyle = 'rgba(234,247,242,.8)';
    ctx.beginPath(); ctx.arc(x+w/2,y+h/2,1.2,0,Math.PI*2); ctx.fill();
    const penaltyW = 16.5*sx, penaltyH = 40.3*sy, goalW=5.5*sx, goalH=18.32*sy;
    ctx.strokeRect(x,y+(h-penaltyH)/2,penaltyW,penaltyH);
    ctx.strokeRect(x+w-penaltyW,y+(h-penaltyH)/2,penaltyW,penaltyH);
    ctx.strokeRect(x,y+(h-goalH)/2,goalW,goalH);
    ctx.strokeRect(x+w-goalW,y+(h-goalH)/2,goalW,goalH);
    ctx.beginPath(); ctx.arc(x+11*sx,y+h/2,1.3,0,Math.PI*2); ctx.fill();
    ctx.beginPath(); ctx.arc(x+w-11*sx,y+h/2,1.3,0,Math.PI*2); ctx.fill();
    ctx.beginPath(); ctx.arc(x+11*sx,y+h/2,9.15*sx,-.92,.92); ctx.stroke();
    ctx.beginPath(); ctx.arc(x+w-11*sx,y+h/2,9.15*sx,Math.PI-.92,Math.PI+.92); ctx.stroke();
    const cornerR=Math.min(1.25*sx,1.25*sy);
    ctx.beginPath(); ctx.arc(x,y,cornerR,0,Math.PI/2); ctx.stroke();
    ctx.beginPath(); ctx.arc(x+w,y,cornerR,Math.PI/2,Math.PI); ctx.stroke();
    ctx.beginPath(); ctx.arc(x,y+h,cornerR,-Math.PI/2,0); ctx.stroke();
    ctx.beginPath(); ctx.arc(x+w,y+h,cornerR,Math.PI,Math.PI*1.5); ctx.stroke();
    ctx.strokeStyle = 'rgba(234,247,242,.5)';
    ctx.strokeRect(x-5,y+(h-7.32*sy)/2,5,7.32*sy);
    ctx.strokeRect(x+w,y+(h-7.32*sy)/2,5,7.32*sy);
    ctx.strokeStyle='rgba(210,238,230,.18)'; ctx.lineWidth=.7;
    for(let net=1;net<4;net++){
      const ny=y+(h-7.32*sy)/2+(7.32*sy)*(net/4);
      ctx.beginPath();ctx.moveTo(x-5,ny);ctx.lineTo(x,ny);ctx.stroke();
      ctx.beginPath();ctx.moveTo(x+w,ny);ctx.lineTo(x+w+5,ny);ctx.stroke();
    }
    ctx.restore();

    const positions = getPositions();
    const actor = positions.find(player => player.id === state.selectedPlayerId) || positions[6];

    if (state.pitchMode === 'visibility' || perceptionProxy) drawVisibility(ctx, actor);
    if (state.pitchMode === 'options') drawOptions(ctx, actor, positions);
    if (state.overlays.pressure) drawPressure(ctx, positions);
    if (state.overlays.trails) drawTrails(ctx, positions);

    positions.forEach(player => drawPlayer(ctx, player, player.id === state.selectedPlayerId, player.id === hoverPlayerId));
    drawBall(ctx, positions);
  }

  function roundedRect(ctx,x,y,w,h,r) {
    ctx.beginPath();
    ctx.moveTo(x+r,y); ctx.arcTo(x+w,y,x+w,y+h,r); ctx.arcTo(x+w,y+h,x,y+h,r); ctx.arcTo(x,y+h,x,y,r); ctx.arcTo(x,y,x+w,y,r); ctx.closePath();
  }

  function drawVisibility(ctx, actor) {
    const p = worldToScreen(actor.x,actor.y);
    const scale = canvasLayout.w/105;
    const angle = actor.orientation;
    ctx.save();
    const gradient = ctx.createRadialGradient(p.x,p.y,4,p.x,p.y,28*scale);
    gradient.addColorStop(0,'rgba(85,216,255,.21)');
    gradient.addColorStop(.7,'rgba(85,216,255,.08)');
    gradient.addColorStop(1,'rgba(85,216,255,0)');
    ctx.fillStyle = gradient;
    ctx.beginPath();
    ctx.moveTo(p.x,p.y);
    ctx.arc(p.x,p.y,28*scale,angle-.9,angle+.9);
    ctx.closePath(); ctx.fill();
    ctx.strokeStyle = 'rgba(85,216,255,.42)';
    ctx.setLineDash([5,5]); ctx.lineWidth=1;
    ctx.beginPath(); ctx.moveTo(p.x,p.y); ctx.lineTo(p.x+Math.cos(angle-.9)*28*scale,p.y+Math.sin(angle-.9)*28*scale); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(p.x,p.y); ctx.lineTo(p.x+Math.cos(angle+.9)*28*scale,p.y+Math.sin(angle+.9)*28*scale); ctx.stroke();
    ctx.restore();
  }

  function drawOptions(ctx, actor) {
    const start = worldToScreen(actor.x,actor.y);
    calculateOptions().forEach((option,index) => {
      const end = worldToScreen(option.x,option.y);
      const active = option.id === state.selectedOptionId;
      ctx.save();
      ctx.strokeStyle = option.actual ? 'rgba(93,227,161,.92)' : active ? 'rgba(85,216,255,.95)' : 'rgba(85,216,255,.46)';
      ctx.lineWidth = option.actual || active ? 2.3 : 1.3;
      ctx.setLineDash(option.actual ? [] : [6,5]);
      ctx.beginPath(); ctx.moveTo(start.x,start.y); ctx.lineTo(end.x,end.y); ctx.stroke();
      ctx.setLineDash([]);
      const t=.58, lx=lerp(start.x,end.x,t), ly=lerp(start.y,end.y,t);
      ctx.fillStyle='rgba(4,12,19,.82)';
      roundedRect(ctx,lx-21,ly-10,42,18,5); ctx.fill();
      ctx.fillStyle=option.actual ? '#5de3a1' : '#cdeef7';
      ctx.font='600 9px '+getComputedStyle(document.documentElement).getPropertyValue('--mono');
      ctx.textAlign='center'; ctx.textBaseline='middle';
      ctx.fillText(`${Math.round(option.feasibility*100)}%`,lx,ly-1);
      ctx.restore();
    });
  }

  function drawPressure(ctx, positions) {
    positions.forEach(player => {
      const p=worldToScreen(player.x,player.y);
      const radius = canvasLayout.w/105 * (player.team==='away' ? 5.5 : 4.2);
      const gradient=ctx.createRadialGradient(p.x,p.y,3,p.x,p.y,radius);
      gradient.addColorStop(0, player.team==='away' ? 'rgba(255,113,103,.16)' : 'rgba(85,216,255,.10)');
      gradient.addColorStop(1,'rgba(0,0,0,0)');
      ctx.fillStyle=gradient; ctx.beginPath(); ctx.arc(p.x,p.y,radius,0,Math.PI*2); ctx.fill();
    });
  }

  function drawTrails(ctx, positions) {
    positions.forEach(player => {
      const trail=[];
      for (let back=1; back<=4; back++) {
        const previous=getPositions(Math.max(0,state.currentTime-back*.38)).find(item=>item.id===player.id);
        trail.push(worldToScreen(previous.x,previous.y));
      }
      const current=worldToScreen(player.x,player.y);
      ctx.save();
      ctx.strokeStyle=player.team==='home' ? 'rgba(88,215,251,.26)' : 'rgba(255,116,107,.22)';
      ctx.lineWidth=1.2; ctx.setLineDash(player.quality<.9 ? [3,3] : []);
      ctx.beginPath(); ctx.moveTo(trail[trail.length-1].x,trail[trail.length-1].y);
      [...trail].reverse().forEach(point=>ctx.lineTo(point.x,point.y)); ctx.lineTo(current.x,current.y); ctx.stroke();
      ctx.restore();
    });
  }

  function drawPlayer(ctx, player, selected, hovered) {
    const p=worldToScreen(player.x,player.y);
    const radius=selected ? 9.5 : hovered ? 8.5 : 7.2;
    if (selected) {
      ctx.strokeStyle='rgba(255,255,255,.9)'; ctx.lineWidth=1.5;
      ctx.beginPath(); ctx.arc(p.x,p.y,radius+4,0,Math.PI*2); ctx.stroke();
      ctx.strokeStyle='rgba(85,216,255,.35)'; ctx.lineWidth=1;
      ctx.beginPath(); ctx.arc(p.x,p.y,radius+8,0,Math.PI*2); ctx.stroke();
    }
    ctx.save();
    ctx.shadowColor=player.team==='home' ? 'rgba(88,215,251,.38)' : 'rgba(255,116,107,.35)';
    ctx.shadowBlur=selected ? 12 : 5;
    ctx.fillStyle=player.team==='home' ? '#45c8ed' : '#f26b63';
    ctx.strokeStyle=player.team==='home' ? '#d4f8ff' : '#ffe0dd';
    ctx.lineWidth=1;
    ctx.beginPath(); ctx.arc(p.x,p.y,radius,0,Math.PI*2); ctx.fill(); ctx.stroke();
    ctx.restore();
    ctx.strokeStyle='rgba(4,13,20,.8)'; ctx.lineWidth=2;
    ctx.beginPath(); ctx.moveTo(p.x,p.y); ctx.lineTo(p.x+Math.cos(player.orientation)*(radius+5),p.y+Math.sin(player.orientation)*(radius+5)); ctx.stroke();
    if (state.overlays.labels) {
      ctx.fillStyle='#06121a'; ctx.font=`800 ${selected ? 8 : 7}px var(--mono)`; ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.fillText(player.number,p.x,p.y+.3);
      if(canvasLayout.rect.width>=520 || selected){ctx.fillStyle='rgba(244,248,252,.84)';ctx.font='600 8px var(--font)';ctx.fillText(player.name.split(' ')[1] || player.name,p.x,p.y+radius+9);}
    }
  }

  function drawBall(ctx, positions) {
    const event=selectedEvent();
    const actor=positions.find(player=>player.id===event.playerId) || positions[6];
    const target=positions.find(player=>player.id===event.targetId) || positions[9];
    const progress=clamp((state.currentTime-event.t)/2.2,0,1);
    const ball={x:lerp(actor.x,target.x,progress),y:lerp(actor.y,target.y,progress)};
    const p=worldToScreen(ball.x,ball.y);
    ctx.save(); ctx.shadowColor='rgba(255,255,255,.82)'; ctx.shadowBlur=11;
    ctx.fillStyle='#f7fafc'; ctx.strokeStyle='#172531'; ctx.lineWidth=1;
    ctx.beginPath(); ctx.arc(p.x,p.y,3.7,0,Math.PI*2); ctx.fill(); ctx.stroke(); ctx.restore();
  }

  function togglePlayback(force) {
    state.playing = typeof force === 'boolean' ? force : !state.playing;
    $('#playButton').classList.toggle('playing',state.playing);
    $('#playButton').setAttribute('aria-label',state.playing ? 'Pause tracking replay' : 'Play tracking replay');
    persist();
  }

  function animationLoop(now) {
    const delta=Math.min((now-lastFrame)/1000,.08);
    lastFrame=now;
    if (state.playing) {
      state.currentTime += delta*state.speed;
      if (state.currentTime>=24) { state.currentTime=24; togglePlayback(false); }
      updateClockUI();
    }
    if(state.view==='studio'){
      const ctx=$('#pitchCanvas').getContext('2d');
      drawPitch(ctx);
    }
    requestAnimationFrame(animationLoop);
  }

  function renderInspector() {
    $$('.inspector-tabs [role="tab"]').forEach(button => {
      button.setAttribute('aria-selected', String(button.dataset.tab === state.inspectorTab));
    });
    const content=$('#inspectorContent');
    content.setAttribute('aria-labelledby',`tab-${state.inspectorTab}`);
    if (state.inspectorTab==='options') content.innerHTML=optionsTemplate();
    else if (state.inspectorTab==='context') content.innerHTML=contextTemplate();
    else if (state.inspectorTab==='perception') content.innerHTML=perceptionTemplate();
    else content.innerHTML=simulationTemplate();
    bindInspectorEvents();
  }

  function optionsTemplate() {
    const options=calculateOptions();
    const actual=options.find(option=>option.actual);
    const actorOwnsEvent=state.selectedPlayerId===selectedEvent().playerId;
    return `
      <div class="status-line"><strong>Supported passing options</strong><span class="estimate-label">GEOMETRIC ESTIMATE</span></div>
      ${actual?`<div class="actual-action">
          <div class="action-top"><span>ACTUAL ACTION</span><em>MEASURED EVENT</em></div>
          <h3>Pass to #${actual.number} ${actual.name}</h3>
          <p>${actual.distance.toFixed(1)} m ground pass · ${actual.progression>0?'+':''}${actual.progression.toFixed(1)} m progression</p>
          <div class="metric-row">
            <div class="metric-tile"><span>Feasibility</span><strong>${Math.round(actual.feasibility*100)}%</strong><small>geometric score</small></div>
            <div class="metric-tile"><span>Turnover risk</span><strong>${Math.round(actual.turnover*100)}%</strong><small>model-relative</small></div>
            <div class="metric-tile"><span>Utility</span><strong>${actual.utility>=0?'+':''}${actual.utility.toFixed(2)}</strong><small>preview units</small></div>
          </div>
        </div>`:`<div class="abstention-card"><div class="abstention-icon">${icons.warning}</div><h3>Context-only player selection</h3><p>${escapeHTML(selectedPlayer().name)} did not perform the selected event. OmniPitch will not relabel another player’s action as measured evidence. Select ${escapeHTML(playerById(selectedEvent().playerId).name)} or choose a matching event.</p></div>`}
      <div class="section-title"><h3>${actorOwnsEvent?'Alternative actions':'Geometric context'}</h3><span>${options.filter(option=>!option.actual).length} supported · current frame</span></div>
      <div class="option-list">
        ${options.filter(option=>!option.actual).map(option=>`
          <button type="button" class="option-card ${state.selectedOptionId===option.id?'active':''}" data-option-id="${option.id}">
            <i class="option-number">${option.number}</i>
            <span><strong>${option.name} · ${option.role}</strong><span>${option.distance.toFixed(1)} m · lane clearance ${option.lane.toFixed(1)} m</span></span>
            <span class="option-score"><strong>${Math.round(option.feasibility*100)}%</strong><span>±${Math.round(option.uncertainty*100)} pts</span></span>
          </button>`).join('')}
      </div>
      <div class="model-note">${icons.warning}<span>Scores are deterministic geometry from a synthetic test fixture, not calibrated completion probabilities or claims about player intent.</span></div>
      <button type="button" class="secondary-button inspector-cta" data-open-simulation>Open assumption laboratory</button>`;
  }

  function contextTemplate() {
    const options=calculateOptions();
    const selected=options.find(option=>option.id===state.selectedOptionId) || options[0];
    const positions=getPositions();
    const actor=positions.find(player=>player.id===state.selectedPlayerId) || positions[0];
    const nearestPressure=Math.min(...positions.filter(player=>player.team!==actor.team).map(player=>distance(actor,player)));
    const timeToPressure=Math.max(.15,(nearestPressure-1.5)/5.2);
    const coverage=Math.round(positions.reduce((sum,player)=>sum+player.quality,0)/positions.length*100);
    const pressureLabel=nearestPressure<3?'High':nearestPressure<6?'Medium-high':'Low';
    return `
      <div class="status-line"><strong>Decision context</strong><span class="estimate-label" style="color:var(--mint);background:var(--mint-soft)">CAUSAL WINDOW</span></div>
      <div class="context-grid">
        <div class="context-stat"><span>Pressure distance</span><strong>${nearestPressure.toFixed(1)} m</strong><small>computed nearest opponent</small></div>
        <div class="context-stat"><span>Time to pressure</span><strong>${timeToPressure.toFixed(2)} s</strong><small>constant-speed estimate</small></div>
        <div class="context-stat"><span>Forward options</span><strong>${options.filter(option=>option.progression>0).length} / ${options.length}</strong><small>supported set</small></div>
        <div class="context-stat"><span>Tracking quality</span><strong>${coverage}%</strong><small>current synthetic frame</small></div>
      </div>
      <div class="pressure-meter">
        <div class="meter-label"><span>Modeled pressure</span><strong>${pressureLabel}</strong></div>
        <div class="meter-track"><i></i></div>
      </div>
      <div class="section-title"><h3>Evidence trace</h3><span>window −3.0 s → action</span></div>
      <div class="evidence-list">
        <div class="evidence-item">${icons.check}<span>Tracking continuity</span><em>241 / 241</em></div>
        <div class="evidence-item">${icons.check}<span>Active player identities</span><em>22 matched</em></div>
        <div class="evidence-item">${icons.check}<span>Event synchronization</span><em>±40 ms</em></div>
        <div class="evidence-item">${icons.warning}<span>Pose orientation</span><em style="color:var(--amber)">unavailable</em></div>
      </div>
      <div class="section-title"><h3>Selected lane</h3><span>#${selected.number} ${selected.name}</span></div>
      <div class="actual-action" style="border-color:rgba(85,216,255,.18);background:var(--cyan-soft)">
        <p>Travel ${selected.travel.toFixed(2)} s · closest lane pressure ${selected.lane.toFixed(1)} m · uncertainty ±${Math.round(selected.uncertainty*100)} points.</p>
      </div>`;
  }

  function perceptionTemplate() {
    return `
      <div class="status-line"><strong>Perception intelligence</strong><span class="estimate-label">INSUFFICIENT POSE</span></div>
      <div class="abstention-card">
        <div class="abstention-icon">${icons.warning}</div>
        <h3>Pose-driven view is unavailable</h3>
        <p>This synthetic fixture includes player tracking but no head or shoulder landmarks. OmniPitch abstains rather than presenting movement direction as gaze.</p>
      </div>
      <div class="proxy-toggle">
        <div><strong>Movement-heading proxy</strong><span>Weaker directional estimate · experimental</span></div>
        <label class="switch"><input type="checkbox" id="proxyToggle" ${perceptionProxy?'checked':''}><i></i><span class="sr-only">Enable movement-heading proxy</span></label>
      </div>
      <div class="section-title"><h3>Available evidence</h3><span>Tier B · tracking + events</span></div>
      <div class="evidence-list">
        <div class="evidence-item">${icons.check}<span>Player positions</span><em>measured</em></div>
        <div class="evidence-item">${icons.check}<span>Movement velocity</span><em>estimated</em></div>
        <div class="evidence-item">${icons.warning}<span>Head orientation</span><em style="color:var(--amber)">missing</em></div>
        <div class="evidence-item">${icons.warning}<span>Visual attention</span><em style="color:var(--amber)">not measured</em></div>
      </div>
      <div class="model-note">${icons.warning}<span>Visibility is not attention. A highlighted region means “potentially within the modeled field,” never “the player saw this.”</span></div>`;
  }

  function simulationTemplate() {
    const option=calculateOptions().find(item=>item.id===state.selectedOptionId) || calculateOptions()[0];
    const scanGain=clamp((Math.abs(state.assumptions.scanAngle)/90)*.07 - state.assumptions.scanDuration*.045 + .025,-.03,.08);
    return `
      <div class="status-line"><strong>Assumption laboratory</strong><span class="estimate-label">SIMULATED</span></div>
      <div class="assumption-list">
        ${rangeControl('reaction','Reaction time',state.assumptions.reaction,.3,1.2,.05,'s')}
        ${rangeControl('passSpeed','Pass speed',state.assumptions.passSpeed,10,28,1,'m/s')}
        ${rangeControl('scanAngle','Scan angle',state.assumptions.scanAngle,-90,90,5,'°')}
        ${rangeControl('scanDuration','Scan duration',state.assumptions.scanDuration,.15,1.2,.05,'s')}
      </div>
      <div class="sim-result">
        <div class="sim-stat"><span>Selected option</span><strong>#${option.number} ${option.name.split(' ').pop()}</strong></div>
        <div class="sim-stat"><span>Geometry score</span><strong>${Math.round(option.feasibility*100)}%</strong></div>
        <div class="sim-stat"><span>Scan-value proxy</span><strong>${scanGain>=0?'+':''}${scanGain.toFixed(3)}</strong></div>
        <div class="sim-stat"><span>Outcome spread</span><strong>±${Math.round(option.uncertainty*100)} pts</strong></div>
      </div>
      <div class="model-note">${icons.warning}<span>Changing a control recomputes lane geometry and timing. These are conditional simulated estimates—not claims about what would have happened.</span></div>
      <div style="display:flex;gap:7px;margin-top:11px"><button type="button" class="secondary-button" id="resetAssumptions" style="flex:1">Reset assumptions</button><button type="button" class="primary-button" id="assignMoment" style="flex:1">Assign moment</button></div>`;
  }

  function rangeControl(key,label,value,min,max,step,unit) {
    const digits=step<1 ? (step<.1?2:1) : 0;
    return `<div class="assumption-control"><label for="assumption-${key}"><span>${label}</span><output>${Number(value).toFixed(digits)} ${unit}</output></label><input type="range" id="assumption-${key}" data-assumption="${key}" min="${min}" max="${max}" step="${step}" value="${value}"></div>`;
  }

  function bindInspectorEvents() {
    $$('[data-option-id]').forEach(button=>button.addEventListener('click',()=>{
      state.selectedOptionId=button.dataset.optionId;
      state.pitchMode='options';
      $$('.mode-switcher button').forEach(item=>item.classList.toggle('active',item.dataset.mode==='options'));
      $('#viewModeBadge').textContent='SUPPORTED OPTIONS';
      renderInspector(); persist();
    }));
    $('[data-open-simulation]')?.addEventListener('click',()=>{ state.inspectorTab='simulate'; renderInspector(); });
    $('#proxyToggle')?.addEventListener('change',event=>{ perceptionProxy=event.target.checked; state.pitchMode=perceptionProxy?'visibility':'tracking'; syncPitchMode(); });
    $$('[data-assumption]').forEach(input=>input.addEventListener('input',event=>{
      state.assumptions[event.target.dataset.assumption]=Number(event.target.value);
      renderInspector(); persist();
    }));
    $('#resetAssumptions')?.addEventListener('click',()=>{
      state.assumptions={...defaults.assumptions}; renderInspector(); persist(); showToast('Assumptions reset','Baseline 0.4 values restored.','↺');
    });
    $('#assignMoment')?.addEventListener('click',openAssignmentModal);
  }

  function syncPitchMode() {
    $$('.mode-switcher button').forEach(button=>button.classList.toggle('active',button.dataset.mode===state.pitchMode));
    $('#viewModeBadge').textContent=state.pitchMode==='tracking'?'MEASURED TRACKING':state.pitchMode==='visibility'?'MOVEMENT PROXY · EXPERIMENTAL':'SUPPORTED OPTIONS';
    persist();
  }

  function renderSavedMoments() {
    const root=$('#savedMomentsMini');
    $('#assignmentCount').textContent=state.assignments.length;
    if (!state.moments.length) {
      root.innerHTML='<div class="mini-empty">Press <strong>B</strong> in the studio to save an evidence-linked moment.</div>';
      return;
    }
    root.innerHTML=state.moments.slice(-3).reverse().map(moment=>`<button type="button" class="mini-moment" data-moment-id="${moment.id}"><time>${moment.clock.slice(0,5)}</time><span>${moment.title}</span></button>`).join('');
    $$('[data-moment-id]',root).forEach(button=>button.addEventListener('click',()=>{
      const moment=state.moments.find(item=>String(item.id)===button.dataset.momentId);
      if (moment) { switchView('studio'); selectEvent(moment.eventId); }
    }));
  }

  function saveMoment() {
    const event=selectedEvent();
    const existing=state.moments.find(moment=>moment.eventId===event.id && Math.abs(moment.time-state.currentTime)<.2);
    if (existing) { showToast('Moment already saved',`${event.clock} · ${event.sequence}`,'•'); return; }
    state.moments.push({ id:Date.now(), eventId:event.id, time:state.currentTime, clock:formatClock(), title:event.sequence, playerId:state.selectedPlayerId, model:'baseline-0.4', created:new Date().toISOString() });
    persist(); renderSavedMoments(); showToast('Moment saved',`${formatClock(state.currentTime,false)} · evidence state preserved.`);
  }

  function openAssignmentModal() {
    const due=new Date(); due.setDate(due.getDate()+7);
    $('#assignmentDue').value=due.toISOString().slice(0,10);
    const player=selectedPlayer();
    const select=$('#assignmentPlayer');
    select.innerHTML=players.map(item=>`<option value="${escapeHTML(item.name)} · #${item.number}" ${item.id===player.id?'selected':''}>${escapeHTML(item.name)} · #${item.number} · ${item.role}</option>`).join('');
    $('#assignmentModal').showModal();
  }

  function renderCommandCenter() {
    $('#view-command').innerHTML=`<div class="page-view">
      <div class="page-header"><div><span class="eyebrow">SAMPLE ANALYSIS WORKSPACE</span><h1>Good evening, analyst.</h1><p>One honest workflow from match evidence to the next coaching decision.</p></div><div class="page-actions"><button type="button" class="secondary-button" data-view="models">Review data quality</button><button type="button" class="primary-button" data-open-import>${icons.upload} Add match</button></div></div>
      <section class="hero-card"><div class="hero-copy"><span class="hero-kicker"><i></i> OMNIPITCH ANALYST PREVIEW</span><h2>See the options. Understand the evidence. Train the next decision.</h2><p>Explore a transparent synthetic tracking fixture, inspect supported passing geometry, and turn a moment into a coaching assignment.</p><button type="button" class="primary-button" data-view="studio">${icons.pitch} Open intelligence studio</button></div></section>
      <div class="stats-row">
        ${summaryCard(icons.pitch,'1','sample fixture','Synthetic · clearly labeled')}
        ${summaryCard(icons.check,'22 / 22','tracked entities','Complete in test window')}
        ${summaryCard(icons.bookmark,String(state.moments.length),'saved moments','Browser-local evidence')}
        ${summaryCard(icons.warning,'0','pose-enabled frames','Perception view abstains')}
      </div>
      <div class="dashboard-grid">
        <section class="content-card table-card"><div class="content-card-header"><h2>Recent matches</h2><button type="button" data-view="matches">View library</button></div><table class="data-table"><thead><tr><th>Match</th><th>Source</th><th>Coverage</th><th>Analysis</th><th>Status</th></tr></thead><tbody><tr><td><div class="match-cell"><span class="mini-crest home">R</span><span><strong>Rivermouth 2 — 1 Northstar</strong><span>4 Dec 2026 · Test Ground</span></span></div></td><td>Synthetic fixture</td><td>Tracking 100%<br><small style="color:var(--subtle)">Pose 0%</small></td><td>Baseline 0.4</td><td><span class="status-badge success">Ready</span></td></tr>${state.importedMatches.slice(-2).map(match=>`<tr><td><div class="match-cell"><span class="mini-crest home">L</span><span><strong>${escapeHTML(match.name)}</strong><span>Local browser import</span></span></div></td><td>${escapeHTML(match.type)}</td><td>${match.rows} rows</td><td>Validation only</td><td><span class="status-badge warning">Local</span></td></tr>`).join('')}</tbody></table></section>
        <section class="content-card"><div class="content-card-header"><h2>Evidence log</h2><button type="button" data-view="models">Methodology</button></div><div class="activity-list">
          ${activity(icons.check,'Fixture validation passed','IDs, units, clock and pitch bounds checked','Now')}
          ${activity(icons.warning,'Pose model abstained','No head or shoulder landmarks available','Now')}
          ${activity(icons.layers,'Baseline analysis ready','Deterministic geometry · baseline-0.4','Now')}
        </div></section>
      </div>
    </div>`;
  }

  function summaryCard(icon,value,label,detail) { return `<div class="summary-card"><i class="summary-icon">${icon}</i><strong>${value}</strong><span>${label}</span><small>${detail}</small></div>`; }
  function activity(icon,title,detail,time) { return `<div class="activity-item"><i class="activity-icon">${icon}</i><span><strong>${title}</strong><span>${detail}</span></span><time>${time}</time></div>`; }

  function renderMatches() {
    $('#view-matches').innerHTML=`<div class="page-view">
      <div class="page-header"><div><span class="eyebrow">MATCH LIBRARY</span><h1>Evidence starts with the source.</h1><p>Import, validate, version, and inspect every analysis input.</p></div><div class="page-actions"><button type="button" class="primary-button" data-open-import>${icons.upload} Add authorized data</button></div></div>
      <div class="notice-banner">${icons.warning}<div><strong>This is a synthetic public demonstration fixture.</strong><span>No real club, player, provider, or match is represented. Imported files remain in your browser in this preview.</span></div></div>
      <section class="library-card">
        <div class="library-hero"><div class="match-up"><div class="team-lockup"><span class="team-crest home">R</span><strong>Rivermouth FC</strong></div><div class="score-lockup"><strong>2 — 1</strong><span>FULL TIME · TEST FIXTURE</span></div><div class="team-lockup"><span class="team-crest away">N</span><strong>Northstar Athletic</strong></div></div></div>
        <div class="library-details">
          ${libraryDetail('Source','Synthetic fixture')}${libraryDetail('Pitch','105 × 68 m')}${libraryDetail('Tracking','10 Hz · 100%')}${libraryDetail('Pose','Unavailable')}${libraryDetail('Version','baseline-0.4')}
        </div>
        <div class="library-actions"><button type="button" class="secondary-button" data-view="models">Quality report</button><button type="button" class="primary-button" data-view="studio">Open studio</button></div>
      </section>
      ${state.importedMatches.map(match=>`<section class="content-card" style="margin-top:10px;padding:16px"><div style="display:flex;justify-content:space-between;gap:16px"><div><span class="status-badge warning">LOCAL VALIDATION</span><h2 style="margin:10px 0 3px;font-size:.82rem">${escapeHTML(match.name)}</h2><p style="margin:0;color:var(--muted);font-size:.63rem">${match.rows} rows · ${escapeHTML(match.type)} · checksum ${escapeHTML(match.hash)}</p></div><button type="button" class="secondary-button" data-view="models">Inspect limits</button></div></section>`).join('')}
      <button type="button" class="empty-upload" data-open-import>${icons.upload}<strong>Add another match</strong><span>Canonical CSV or JSON · processed locally in this preview</span></button>
    </div>`;
  }
  function libraryDetail(label,value){return `<div class="library-detail"><span>${label}</span><strong>${value}</strong></div>`;}

  function renderTeams(query='') {
    const normalized=query.trim().toLowerCase();
    const premier=clubs.filter(club=>club.league==='Premier League' && (!normalized || `${club.name} ${club.short}`.toLowerCase().includes(normalized)));
    const europe=clubs.filter(club=>club.league!=='Premier League' && (!normalized || `${club.name} ${club.short} ${club.league}`.toLowerCase().includes(normalized)));
    const section=(title,subtitle,list)=>`<section class="club-section"><div class="club-section-head"><div><h2>${title}</h2><p>${subtitle}</p></div><span>${list.length} clubs</span></div><div class="club-grid">${list.map(club=>clubCard(club)).join('')||'<div class="mini-empty">No clubs match this search.</div>'}</div></section>`;
    $('#view-teams').innerHTML=`<div class="page-view">
      <div class="page-header"><div><span class="eyebrow">CLUB LIBRARY · 2026/27</span><h1>Build the workspace around your club.</h1><p>All 20 current Premier League clubs plus the European teams you requested.</p></div><div class="page-actions">${state.selectedClub?'<button type="button" class="secondary-button" data-clear-club>Clear preset</button>':'<button type="button" class="secondary-button" data-view="matches">Match library</button>'}<button type="button" class="primary-button" data-open-import>${icons.upload} Add club data</button></div></div>
      <div class="notice-banner">${icons.warning}<div><strong>Club identity preset—not licensed club data.</strong><span>Names and colors help configure the workspace. No crest, roster, match feed, partnership, or data right is implied. Real analysis still requires authorized data.</span></div></div>
      <label class="club-search"><svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="5.5"/><path d="m15 15 4.5 4.5"/></svg><span class="sr-only">Search clubs</span><input type="search" id="clubSearch" value="${escapeHTML(query)}" placeholder="Search all 26 clubs"><span>Verified 4 Dec 2026</span></label>
      ${section('Premier League','Official 2026/27 member clubs · England',premier)}
      ${section('European club presets','Requested elite-club workspace identities',europe)}
      <div class="source-note">Season membership verified against the official <a href="https://www.premierleague.com/en/news/4365156/new-to-the-premier-league-heres-all-you-need-to-know" target="_blank" rel="noopener">Premier League 2026/27 club list</a>. European club names cross-checked with <a href="https://www.uefa.com/uefachampionsleague/clubs/" target="_blank" rel="noopener">UEFA’s current club directory</a>.</div>
    </div>`;
    const search=$('#clubSearch');
    search?.addEventListener('input',event=>renderTeams(event.target.value));
    $$('[data-select-club]').forEach(button=>button.addEventListener('click',()=>selectClub(button.dataset.selectClub)));
    $$('[data-clear-club]').forEach(button=>button.addEventListener('click',()=>{state.selectedClub=null;persist();updateWorkspaceClub();renderTeams();showToast('Club preset cleared','Sample Analysis workspace restored.','↺');}));
    bindDynamicActions();
  }

  function clubCard(club) {
    const selected=state.selectedClub===club.short;
    return `<article class="club-card ${selected?'selected':''}" style="--club-a:${club.colors[0]};--club-b:${club.colors[1]}"><div class="club-monogram">${club.short}</div><div class="club-info"><strong>${escapeHTML(club.name)}</strong><span>${escapeHTML(club.league)} · ${escapeHTML(club.country)}</span></div><button type="button" data-select-club="${club.short}" aria-label="${selected?'Selected workspace club':'Use '+escapeHTML(club.name)+' as workspace club'}">${selected?'Selected':'Use club'}</button></article>`;
  }

  function selectClub(short) {
    const club=clubs.find(item=>item.short===short);
    if(!club)return;
    state.selectedClub=club.short;persist();updateWorkspaceClub();renderTeams($('#clubSearch')?.value||'');
    showToast('Workspace club selected',`${club.name} identity preset applied. Authorized match data is still required.`,'✓');
  }

  function updateWorkspaceClub() {
    const club=clubs.find(item=>item.short===state.selectedClub);
    $('#workspaceName').textContent=club?.name||'Sample Analysis';
    $('#workspaceInitials').textContent=club?.short.slice(0,2)||'SA';
    if(club){$('#workspaceInitials').style.background=`linear-gradient(145deg,${club.colors[0]},${club.colors[1]})`;$('#workspaceInitials').style.color='#fff';}
    else{$('#workspaceInitials').removeAttribute('style');}
  }

  function renderPlayers() {
    $('#view-players').innerHTML=`<div class="page-view">
      <div class="page-header"><div><span class="eyebrow">EVIDENCE-LINKED PROFILE</span><h1>M. Costa · #8</h1><p>Role-aware trends with denominators, coverage, and direct sequence access.</p></div><div class="page-actions"><button type="button" class="secondary-button" data-view="reports">Export profile</button><button type="button" class="primary-button" data-view="studio">Review moments</button></div></div>
      <div class="notice-banner">${icons.warning}<div><strong>Synthetic sandbox profile</strong><span>All values below are calculated from three illustrative moments in the test fixture. They are not athlete measurements or cross-player rankings.</span></div></div>
      <div class="profile-grid">
        <section class="profile-card"><div class="large-avatar">8</div><h2>M. Costa</h2><p>Central midfielder · Rivermouth FC</p><div class="profile-meta"><div><span>Eligible moments</span><strong>3 / 3</strong></div><div><span>Tracking coverage</span><strong>96%</strong></div><div><span>Pose coverage</span><strong>0%</strong></div><div><span>Comparison state</span><strong>Suppressed</strong></div></div><button type="button" class="secondary-button" data-view="studio" style="width:100%;margin-top:15px">Open evidence sequences</button></section>
        <section class="chart-card"><h2>Illustrative option availability</h2><p>Synthetic pressure-band preview · three underlying moments · not a season trend</p><div class="bar-chart">${bar('Low','78%',78)}${bar('Medium','64%',64)}${bar('High','39%',39)}${bar('Very high','22%',22)}</div><div class="metric-row" style="margin-top:16px"><div class="metric-tile"><span>Eligible sample</span><strong>n = 3</strong><small>synthetic moments</small></div><div class="metric-tile"><span>Median pressure</span><strong>4.1 m</strong><small>illustrative fixture</small></div><div class="metric-tile"><span>Pose result</span><strong>Abstain</strong><small>0 eligible frames</small></div></div></section>
      </div>
      <div class="dashboard-grid" style="margin-top:12px"><section class="content-card table-card"><div class="content-card-header"><h2>Underlying sequences</h2><button type="button" data-view="studio">Open all</button></div><table class="data-table"><thead><tr><th>Moment</th><th>Pressure</th><th>Options</th><th>Coverage</th><th>Evidence</th></tr></thead><tbody>${events.filter(event=>event.playerId==='h8').map((event,index)=>`<tr><td><button type="button" data-event-jump="${event.id}" style="border:0;background:transparent;color:var(--text);padding:0">${event.clock} · ${event.sequence}</button></td><td>${index?'High':'Medium'}</td><td>${4-index} supported</td><td>96%</td><td><span class="status-badge success">Available</span></td></tr>`).join('')}</tbody></table></section><section class="content-card"><div class="content-card-header"><h2>Comparison guardrail</h2></div><div style="padding:17px"><div class="abstention-card"><div class="abstention-icon">${icons.warning}</div><h3>Player comparison is disabled</h3><p>Minimum eligible sample is 20 role-matched receptions. This synthetic profile has 3. OmniPitch will not create a misleading ranking.</p></div></div></section></div>
    </div>`;
    $$('[data-event-jump]').forEach(button=>button.addEventListener('click',()=>{switchView('studio');selectEvent(button.dataset.eventJump);}));
  }
  function bar(label,value,height){return `<div class="bar-item" style="--bar:${height}%" data-label="${label}"><span>${value}</span></div>`;}

  function renderCoaching() {
    const saved=state.assignments.map(assignment=>assignmentCard(assignment,false)).join('');
    $('#view-coaching').innerHTML=`<div class="page-view">
      <div class="page-header"><div><span class="eyebrow">COACHING WORKSPACE</span><h1>Turn evidence into practice.</h1><p>Ask first, reveal alternatives second, and keep the coach in control.</p></div><div class="page-actions"><button type="button" class="primary-button" data-create-assignment>New assignment</button></div></div>
      <div class="notice-banner">${icons.warning}<div><strong>Local preview workflow</strong><span>Assignments persist in this browser only. Secure player delivery, identity, and club access controls require the later multi-user release.</span></div></div>
      <div class="assignment-grid">
        ${saved || assignmentCard({player:'M. Costa · #8',prompt:'Before receiving, which option preserves progression while limiting transition risk?',due:'Example',clock:'31:04',status:'Example only'},true)}
        <button type="button" class="empty-upload" data-create-assignment style="min-height:185px">${icons.bookmark}<strong>Assign the selected studio moment</strong><span>Preserve clock, evidence, assumptions, and model version</span></button>
      </div>
    </div>`;
    $$('[data-create-assignment]').forEach(button=>button.addEventListener('click',openAssignmentModal));
  }

  function assignmentCard(assignment,example) {
    return `<article class="assignment-card"><header><div class="assignment-avatar">${escapeHTML((assignment.player||'MC').match(/#(\d+)/)?.[1] || '8')}</div><span class="status-badge ${example?'warning':'info'}">${escapeHTML(assignment.status || 'Assigned')}</span></header><h2>${escapeHTML(assignment.player)}</h2><p>${escapeHTML(assignment.prompt)}</p><footer><span>${escapeHTML(assignment.clock||'31:04')} · ${example?'Sandbox':'baseline-0.4'}</span><span>${escapeHTML(assignment.due||'No due date')}</span></footer></article>`;
  }

  function renderReports() {
    $('#view-reports').innerHTML=`<div class="page-view">
      <div class="page-header"><div><span class="eyebrow">REPORTS &amp; EXPORTS</span><h1>Every claim stays linked to evidence.</h1><p>Export the browser-local review state with provenance, warnings, and model versions.</p></div></div>
      <div class="report-grid">
        <article class="report-card"><i class="report-icon">${icons.report}</i><h2>Moment evidence report</h2><p>Printable HTML containing saved moments, clock references, fixture warnings, and analysis version.</p><footer><span>${state.moments.length} saved moments</span><button type="button" class="secondary-button" data-export="html">Export HTML</button></footer></article>
        <article class="report-card"><i class="report-icon">${icons.layers}</i><h2>Sequence register</h2><p>CSV for analysts and researchers with stable moment IDs, timestamps, player references, and provenance.</p><footer><span>UTF-8 CSV</span><button type="button" class="secondary-button" data-export="csv">Export CSV</button></footer></article>
        <article class="report-card"><i class="report-icon">${icons.warning}</i><h2>Quality &amp; limitations</h2><p>Data-tier coverage, model status, eligibility, abstentions, and intended-use notes for this fixture.</p><footer><span>baseline-0.4</span><button type="button" class="secondary-button" data-view="models">Review cards</button></footer></article>
      </div>
      <section class="content-card table-card" style="margin-top:12px"><div class="content-card-header"><h2>Saved evidence moments</h2><button type="button" data-view="studio">Add from studio</button></div>${state.moments.length?`<table class="data-table"><thead><tr><th>Clock</th><th>Sequence</th><th>Player</th><th>Model</th><th>Type</th></tr></thead><tbody>${state.moments.map(moment=>`<tr><td>${escapeHTML(moment.clock)}</td><td>${escapeHTML(moment.title)}</td><td>${escapeHTML(playerById(moment.playerId).name)}</td><td>${escapeHTML(moment.model)}</td><td><span class="status-badge info">Evidence link</span></td></tr>`).join('')}</tbody></table>`:'<div class="mini-empty" style="padding:28px;text-align:center">No saved moments yet. Open the studio and press <strong>B</strong>.</div>'}</section>
    </div>`;
    $$('[data-export]').forEach(button=>button.addEventListener('click',()=>exportReport(button.dataset.export)));
  }

  function renderModels() {
    $('#view-models').innerHTML=`<div class="page-view">
      <div class="page-header"><div><span class="eyebrow">DATA &amp; MODEL CARDS</span><h1>Know what is measured—and what is not.</h1><p>Eligibility, provenance, abstention, and limitations are part of the product.</p></div><div class="page-actions"><button type="button" class="secondary-button" data-view="matches">Source data</button><button type="button" class="primary-button" data-view="studio">Inspect evidence</button></div></div>
      <div class="model-grid">
        ${modelCard(icons.pitch,'Tracking replay','Stable','Measured synthetic coordinates','22 entities · 10 Hz · 24 s window',['No real-match claim','Nulls remain missing','Coordinate system: 105 × 68 m'])}
        ${modelCard(icons.layers,'Pass geometry','Baseline','Deterministic estimate','baseline-0.4',['Distance and lane pressure','Recomputes with assumptions','Not a calibrated probability'])}
        ${modelCard(icons.warning,'Perception model','Abstained','Unsupported for this fixture','Pose coverage 0%',['No gaze claim','Movement proxy is optional','Pose-driven result suppressed'],true)}
        ${modelCard(icons.clock,'Scenario controls','Experimental','Conditional simulation','Browser-local',['Bounded control ranges','Deterministic recalculation','No causal outcome claim'],true)}
        ${modelCard(icons.bookmark,'Saved evidence','Stable','Local persistence',`${state.moments.length} moments saved`,['Clock and event reference','Model version retained','Browser-local only'])}
        ${modelCard(icons.user,'Coaching workflow','Preview','Human-reviewed assignment',`${state.assignments.length} local assignments`,['Choice before reveal','No cognition score','Secure delivery not enabled'],true)}
      </div>
      <section class="content-card" style="margin-top:12px"><div class="content-card-header"><h2>Capability gate</h2></div><table class="data-table"><thead><tr><th>Capability</th><th>Minimum tier</th><th>Fixture state</th><th>Product behavior</th></tr></thead><tbody><tr><td>2D replay</td><td>Tracking</td><td><span class="status-badge success">Eligible</span></td><td>Enabled</td></tr><tr><td>Pass geometry</td><td>Tracking + events</td><td><span class="status-badge success">Eligible</span></td><td>Geometric score</td></tr><tr><td>Pose visibility</td><td>Pose + tracking</td><td><span class="status-badge warning">Ineligible</span></td><td>Abstain with reason</td></tr><tr><td>Calibrated probability</td><td>Held-out evaluation</td><td><span class="status-badge warning">Unvalidated</span></td><td>Suppressed</td></tr><tr><td>Secure club workflow</td><td>Auth + tenant isolation</td><td><span class="status-badge warning">Not connected</span></td><td>Local preview only</td></tr></tbody></table></section>
    </div>`;
  }

  function modelCard(icon,title,stateLabel,type,coverage,items,experimental=false){return `<article class="model-card ${experimental?'experimental':''}"><header><i>${icon}</i><span class="status-badge ${stateLabel==='Stable'?'success':'warning'}">${stateLabel}</span></header><h2>${title}</h2><p>${type} · ${coverage}</p><ul>${items.map(item=>`<li>${item}</li>`).join('')}</ul><footer><span>${experimental?'Use with caution':'Evidence available'}</span><span>${experimental?'EXP':'R1'}</span></footer></article>`;}

  function renderView(view) {
    if (view==='command') renderCommandCenter();
    else if (view==='matches') renderMatches();
    else if (view==='teams') renderTeams();
    else if (view==='players') renderPlayers();
    else if (view==='coaching') renderCoaching();
    else if (view==='reports') renderReports();
    else if (view==='models') renderModels();
    bindDynamicActions();
  }

  function switchView(view, push=true) {
    if (!document.querySelector(`[data-route="${view}"]`)) view='studio';
    state.view=view;
    $$('.view').forEach(section=>{ const active=section.dataset.route===view; section.hidden=!active; section.classList.toggle('active',active); });
    $$('.nav-item[data-view]').forEach(button=>{ const active=button.dataset.view===view; button.classList.toggle('active',active); if(active) button.setAttribute('aria-current','page'); else button.removeAttribute('aria-current'); });
    if(view!=='studio') renderView(view);
    if(push && location.hash!==`#${view}`) history.pushState(null,'',`#${view}`);
    document.body.classList.remove('nav-open');
    persist();
    $('#main-content').focus({preventScroll:true});
  }

  function bindDynamicActions() {
    $$('[data-view]').forEach(button=>{ if(button.dataset.bound) return; button.dataset.bound='true'; button.addEventListener('click',()=>switchView(button.dataset.view)); });
    $$('[data-open-import]').forEach(button=>button.addEventListener('click',openImportModal));
  }

  function exportReport(type) {
    const moments=state.moments.length?state.moments:[{id:'none',clock:'—',title:'No moments saved',playerId:'h8',model:'baseline-0.4'}];
    if(type==='csv') {
      const rows=[['moment_id','match_clock','sequence','player','model_version','provenance','warning'],...moments.map(moment=>[moment.id,moment.clock,moment.title,playerById(moment.playerId).name,moment.model,'synthetic_test_fixture','not_real_match_data'])];
      const csv=rows.map(row=>row.map(value=>`"${String(value).replaceAll('"','""')}"`).join(',')).join('\n');
      downloadBlob('omnipitch-sequence-register.csv','text/csv;charset=utf-8',csv);
    } else {
      const html=`<!doctype html><html><head><meta charset="utf-8"><title>OmniPitch Evidence Report</title><style>body{font:15px system-ui;margin:40px;color:#14212b}h1{margin-bottom:4px}.warning{padding:12px;background:#fff3d8;border:1px solid #e2bd69}table{border-collapse:collapse;width:100%;margin-top:24px}th,td{border-bottom:1px solid #d7dee4;padding:10px;text-align:left}small{color:#657380}</style></head><body><h1>OmniPitch Evidence Report</h1><small>Generated ${new Date().toLocaleString()} · baseline-0.4</small><p class="warning"><strong>Synthetic test fixture:</strong> This report contains illustrative data only. Pose visibility was unavailable and no calibrated probability or player-intent claim is produced.</p><table><thead><tr><th>Clock</th><th>Sequence</th><th>Player</th><th>Model</th></tr></thead><tbody>${moments.map(moment=>`<tr><td>${escapeHTML(moment.clock)}</td><td>${escapeHTML(moment.title)}</td><td>${escapeHTML(playerById(moment.playerId).name)}</td><td>${escapeHTML(moment.model)}</td></tr>`).join('')}</tbody></table><h2>Provenance</h2><p>Source: OmniPitch synthetic tracking fixture. Coordinates: 105 × 68 m. Tracking: 10 Hz illustrative window. Pose: unavailable. Outputs: deterministic geometry and conditional preview simulation.</p></body></html>`;
      downloadBlob('omnipitch-evidence-report.html','text/html;charset=utf-8',html);
    }
    showToast('Export prepared',`${type.toUpperCase()} includes provenance and limitations.`,'↓');
  }

  function downloadBlob(filename,type,content) {
    const url=URL.createObjectURL(new Blob([content],{type}));
    const link=document.createElement('a'); link.href=url; link.download=filename; link.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  }

  function escapeHTML(value='') { return String(value).replace(/[&<>'"]/g,char=>({ '&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;' }[char])); }

  function openImportModal() {
    importStep=1; fileDraft=null;
    $('#matchFile').value=''; $('#rightsCheck').checked=false;
    $('#dropZone').classList.remove('has-file');
    $('#dropZone').innerHTML=`<input type="file" id="matchFile" accept=".csv,.json,.txt">${icons.upload}<strong>Drop tracking data here</strong><span>CSV or JSON · processed locally · 20 MB preview limit</span><em>Choose file</em>`;
    bindFileInput(); updateImportUI(); $('#importModal').showModal();
  }

  function bindFileInput() {
    const input=$('#matchFile');
    input?.addEventListener('change',()=>handleFile(input.files[0]));
    const zone=$('#dropZone');
    if(zone && !zone.dataset.dropBound){
      zone.dataset.dropBound='true';
      ['dragenter','dragover'].forEach(type=>zone.addEventListener(type,event=>{event.preventDefault();zone.classList.add('dragging');}));
      ['dragleave','drop'].forEach(type=>zone.addEventListener(type,event=>{event.preventDefault();zone.classList.remove('dragging');}));
      zone.addEventListener('drop',event=>handleFile(event.dataTransfer?.files?.[0]));
    }
  }

  async function handleFile(file) {
    if(!file) return;
    if(file.size>20*1024*1024) { showToast('File is too large','The browser preview limit is 20 MB.','!'); return; }
    const text=await file.text();
    let headers=[], rows=[], type=file.name.toLowerCase().endsWith('.json')?'JSON':'CSV';
    try {
      if(type==='JSON') {
        const parsed=JSON.parse(text); const list=Array.isArray(parsed)?parsed:(parsed.frames||parsed.tracking_frames||[]);
        headers=Object.keys(list[0]||{}); rows=list.slice(0,5000);
      } else {
        const parsed=parseCSV(text,5001); headers=parsed[0]||[]; rows=parsed.slice(1).map(row=>Object.fromEntries(headers.map((header,index)=>[header,row[index]])));
      }
    } catch(error) {
      showToast('Unable to parse file',error.message || 'Check the file format.','!'); return;
    }
    const hashBuffer=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text.slice(0,1000000)));
    const hash=[...new Uint8Array(hashBuffer)].slice(0,6).map(value=>value.toString(16).padStart(2,'0')).join('');
    fileDraft={file,name:file.name,type,headers,rows,hash,textSize:text.length,mapping:guessMapping(headers)};
    const zone=$('#dropZone'); zone.classList.add('has-file');
    zone.innerHTML=`<input type="file" id="matchFile" accept=".csv,.json,.txt">${icons.check}<strong>${escapeHTML(file.name)}</strong><span>${rows.length.toLocaleString()} preview rows · ${(file.size/1024).toFixed(1)} KB · SHA-256 ${hash}</span><em>Choose another file</em>`;
    bindFileInput(); updateImportUI();
  }

  function parseCSV(text,limit=Infinity) {
    const rows=[]; let row=[],cell='',quote=false;
    for(let i=0;i<text.length && rows.length<limit;i++) {
      const char=text[i],next=text[i+1];
      if(char==='"' && quote && next==='"'){cell+='"';i++;}
      else if(char==='"') quote=!quote;
      else if(char===',' && !quote){row.push(cell.trim());cell='';}
      else if((char==='\n'||char==='\r') && !quote){if(char==='\r'&&next==='\n')i++;row.push(cell.trim());if(row.some(value=>value!==''))rows.push(row);row=[];cell='';}
      else cell+=char;
    }
    if((cell||row.length)&&rows.length<limit){row.push(cell.trim());rows.push(row);}
    return rows;
  }

  function guessMapping(headers) {
    const find=(candidates)=>headers.find(header=>candidates.includes(header.toLowerCase().replace(/[^a-z0-9]+/g,'_')))||'';
    return {
      time:find(['t_ms','time_ms','timestamp','time','frame_time']),
      entity:find(['entity_id','player_id','track_id','id']),
      x:find(['x_m','x','pos_x','x_position']),
      y:find(['y_m','y','pos_y','y_position']),
      team:find(['team_id','team','side'])
    };
  }

  function mappingTemplate() {
    const fields=[['time','Timestamp / milliseconds'],['entity','Entity or player ID'],['x','Pitch X coordinate'],['y','Pitch Y coordinate'],['team','Team / side (optional)']];
    return fields.map(([key,label])=>`<div class="mapping-row"><span>${label}</span><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 12h14m-4-4 4 4-4 4"/></svg><select data-map-key="${key}" aria-label="Map ${label}"><option value="">Not mapped</option>${fileDraft.headers.map(header=>`<option value="${escapeHTML(header)}" ${fileDraft.mapping[key]===header?'selected':''}>${escapeHTML(header)}</option>`).join('')}</select></div>`).join('');
  }

  function validateDraft() {
    const required=['time','entity','x','y'];
    const missing=required.filter(key=>!fileDraft.mapping[key]);
    const retained=fileDraft.rows;
    const present=value=>value!==''&&value!==null&&value!==undefined;
    const numeric=['time','x','y'].map(key=>({key,valid:retained.filter(row=>{const raw=row[fileDraft.mapping[key]];return present(raw)&&Number.isFinite(Number(raw));}).length,total:retained.length}));
    const bounds=retained.filter(row=>{const rawX=row[fileDraft.mapping.x],rawY=row[fileDraft.mapping.y];if(!present(rawX)||!present(rawY))return false;const x=Number(rawX),y=Number(rawY);return Number.isFinite(x)&&Number.isFinite(y)&&x>=-5&&x<=110&&y>=-5&&y<=73;}).length;
    const uniqueEntities=new Set(retained.map(row=>row[fileDraft.mapping.entity]).filter(present)).size;
    return {missing,numeric,bounds,total:retained.length,uniqueEntities,valid:!missing.length&&numeric.every(item=>item.valid===item.total)&&retained.length>0};
  }

  function validationTemplate() {
    const result=validateDraft();
    const checks=[
      [!result.missing.length,'Required fields',result.missing.length?`Missing: ${result.missing.join(', ')}`:'time, entity, x and y mapped'],
      [result.numeric.every(item=>item.valid===item.total),'Numeric coordinates',`${result.numeric.map(item=>`${item.key} ${item.valid}/${item.total}`).join(' · ')}`],
      [result.bounds===result.total,'Pitch bounds',`${result.bounds}/${result.total} retained rows within tolerance`],
      [result.uniqueEntities>0,'Entity identities',`${result.uniqueEntities} unique IDs in retained rows`],
      [true,'Source checksum',`SHA-256 ${fileDraft.hash}`],
      [true,'Privacy boundary','No file bytes uploaded by this preview']
    ];
    return `<div class="validation-head"><i>${result.valid?'✓':'!'}</i><div><strong>${result.valid?'Canonical preview checks passed':'Review required before import'}</strong><span>${result.valid?`${fileDraft.rows.length.toLocaleString()} rows ready for local persistence.`:'Fix mappings or source values. Unsupported values will not be coerced to zero.'}</span></div></div><div class="validation-list">${checks.map(([ok,title,detail])=>`<div class="validation-item"><i style="color:${ok?'var(--mint)':'var(--coral)'}">${ok?'✓':'!'}</i><span><strong style="display:block;color:var(--text);font-size:.8125rem">${title}</strong><small style="display:block;margin-top:3px;color:var(--subtle);font-size:.75rem">${detail}</small></span></div>`).join('')}</div>`;
  }

  function updateImportUI() {
    $$('.import-step').forEach(section=>section.classList.toggle('active',Number(section.dataset.step)===importStep));
    $$('.stepper span').forEach((span,index)=>span.classList.toggle('active',index<importStep));
    $('#importBack').hidden=importStep===1;
    const next=$('#importNext');
    if(importStep===1){next.textContent='Continue';next.disabled=!fileDraft||!$('#rightsCheck').checked;}
    else if(importStep===2){next.textContent='Validate';next.disabled=false;$('#mappingGrid').innerHTML=mappingTemplate();$$('[data-map-key]').forEach(select=>select.addEventListener('change',()=>{fileDraft.mapping[select.dataset.mapKey]=select.value;}));}
    else {const result=validateDraft();next.textContent=result.valid?'Save local import':'Return to mapping';next.disabled=false;$('#validationSummary').innerHTML=validationTemplate();}
  }

  function finalizeImport() {
    const result=validateDraft();
    if(!result.valid){importStep=2;updateImportUI();return;}
    const record={id:Date.now(),name:fileDraft.name,type:fileDraft.type,rows:fileDraft.rows.length,hash:fileDraft.hash,created:new Date().toISOString(),mapping:fileDraft.mapping};
    const duplicate=state.importedMatches.find(match=>match.hash===record.hash);
    if(!duplicate) state.importedMatches.push(record);
    persist(); $('#importModal').close();
    showToast(duplicate?'Duplicate detected':'Local import saved',duplicate?'Existing checksum matched; no duplicate revision created.':`${record.rows.toLocaleString()} rows validated. Open the library to inspect.`,duplicate?'↺':'✓');
    if(state.view==='matches') renderMatches();
  }

  function setupImport() {
    bindFileInput();
    $('#rightsCheck').addEventListener('change',updateImportUI);
    $('#importNext').addEventListener('click',()=>{
      if(importStep===1){importStep=2;updateImportUI();}
      else if(importStep===2){importStep=3;updateImportUI();}
      else finalizeImport();
    });
    $('#importBack').addEventListener('click',()=>{importStep=Math.max(1,importStep-1);updateImportUI();});
  }

  function setupDialogs() {
    $$('[data-close-modal]').forEach(button=>button.addEventListener('click',()=>button.closest('dialog').close()));
    $$('.modal').forEach(dialog=>dialog.addEventListener('click',event=>{if(event.target===dialog)dialog.close();}));
    $('#assignmentForm').addEventListener('submit',event=>{
      event.preventDefault();
      state.assignments.push({id:Date.now(),player:$('#assignmentPlayer').value,prompt:$('#assignmentPrompt').value.trim(),due:$('#assignmentDue').value||'No due date',clock:formatClock(state.currentTime,false),eventId:state.selectedEventId,status:'Assigned'});
      persist();renderSavedMoments();$('#assignmentModal').close();showToast('Assignment created','Saved locally with the current moment and model version.');
      if(state.view==='coaching')renderCoaching();
    });
  }

  function setupCommandDialog() {
    const dialog=$('#commandDialog'),input=$('#commandInput');
    const commands=[
      ['studio','Intelligence studio','Replay, options, perception and simulation','1'],
      ['matches','Match library','Source data, coverage and import','2'],
      ['teams','Club library','Premier League and European club presets','3'],
      ['players','Player profile','Evidence-linked sample trends','4'],
      ['coaching','Coaching workspace','Assignments and scenario practice','5'],
      ['reports','Reports & exports','CSV and printable HTML','6'],
      ['models','Data & models','Quality, eligibility and limitations','7']
    ];
    const render=()=>{
      const query=input.value.toLowerCase();
      $('#commandResults').innerHTML=commands.filter(item=>`${item[1]} ${item[2]}`.toLowerCase().includes(query)).map(([view,title,detail,key])=>`<button type="button" class="command-result" data-command-view="${view}"><i>${view==='studio'?'⌖':key}</i><span><strong>${title}</strong><span>${detail}</span></span><kbd>${key}</kbd></button>`).join('');
      $$('[data-command-view]').forEach(button=>button.addEventListener('click',()=>{dialog.close();switchView(button.dataset.commandView);}));
    };
    input.addEventListener('input',render);
    $('#searchButton').addEventListener('click',()=>{dialog.showModal();input.value='';render();setTimeout(()=>input.focus(),30);});
    dialog.addEventListener('close',()=>input.blur());
  }

  function setupGlobalEvents() {
    bindDynamicActions();
    $('#eventSearch').addEventListener('input',renderEvents);
    $$('.filter-chips .chip').forEach(button=>button.addEventListener('click',()=>{activeFilter=button.dataset.filter;$$('.filter-chips .chip').forEach(item=>item.classList.toggle('active',item===button));renderEvents();}));
    const inspectorTabs=$$('.inspector-tabs [role="tab"]');
    inspectorTabs.forEach((button,index)=>{
      button.addEventListener('click',()=>{state.inspectorTab=button.dataset.tab;renderInspector();persist();});
      button.addEventListener('keydown',event=>{if(!['ArrowLeft','ArrowRight'].includes(event.key))return;event.preventDefault();const next=(index+(event.key==='ArrowRight'?1:-1)+inspectorTabs.length)%inspectorTabs.length;inspectorTabs[next].focus();inspectorTabs[next].click();});
    });
    $$('.mode-switcher button').forEach(button=>button.addEventListener('click',()=>{state.pitchMode=button.dataset.mode;syncPitchMode();}));
    $$('.overlay-toggle').forEach(button=>button.addEventListener('click',()=>{const key=button.dataset.overlay;state.overlays[key]=!state.overlays[key];button.classList.toggle('active',state.overlays[key]);button.setAttribute('aria-pressed',String(state.overlays[key]));persist();}));
    $('#playButton').addEventListener('click',()=>togglePlayback());
    $('#timeScrubber').addEventListener('input',event=>{state.currentTime=Number(event.target.value);togglePlayback(false);updateClockUI();});
    $$('.speed-control button').forEach(button=>button.addEventListener('click',()=>{state.speed=Number(button.dataset.speed);$$('.speed-control button').forEach(item=>item.classList.toggle('active',item===button));persist();}));
    $('#previousEvent').addEventListener('click',()=>stepEvent(-1));
    $('#nextEvent').addEventListener('click',()=>stepEvent(1));
    $('#fitPitch').addEventListener('click',()=>showToast('Pitch fitted','105 × 68 m view restored.','⌖'));
    $('#timelineFilter').addEventListener('click',()=>{$('.filter-chips .chip').focus();showToast('Event filters ready','Choose all, receptions, or pressure.','⌕');});
    $('#workspaceSelector').addEventListener('click',()=>switchView('teams'));
    $('#profileButton').addEventListener('click',()=>showToast('Local analyst profile','This private preview does not transmit identity or club data.','i'));
    $('#playerActions').addEventListener('click',openAssignmentModal);
    $('#bookmarkButton').addEventListener('click',saveMoment);
    $('#shareSequence').addEventListener('click',async()=>{const text=`OmniPitch sample moment · ${formatClock(state.currentTime,false)} · ${selectedEvent().sequence} · synthetic fixture`;try{await navigator.clipboard.writeText(text);showToast('Moment copied','Evidence label and clock copied.');}catch{showToast('Copy unavailable',text,'i');}});
    $('#clearMoments').addEventListener('click',()=>{if(state.moments.length&&confirm('Clear all browser-local saved moments?')){state.moments=[];persist();renderSavedMoments();showToast('Saved moments cleared','Only browser-local preview data was removed.','×');}});
    $('#mobileMenu').addEventListener('click',()=>document.body.classList.toggle('nav-open'));
    window.addEventListener('popstate',()=>switchView(location.hash.slice(1)||'studio',false));

    document.addEventListener('keydown',event=>{
      const typing=/INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName);
      if((event.metaKey||event.ctrlKey)&&event.key.toLowerCase()==='k'){event.preventDefault();$('#searchButton').click();return;}
      if(typing)return;
      if(event.key===' '){event.preventDefault();togglePlayback();}
      else if(event.key==='ArrowLeft'){event.preventDefault();state.currentTime=clamp(state.currentTime-.1,0,24);updateClockUI();}
      else if(event.key==='ArrowRight'){event.preventDefault();state.currentTime=clamp(state.currentTime+.1,0,24);updateClockUI();}
      else if(event.key==='ArrowUp'){event.preventDefault();stepEvent(-1);}
      else if(event.key==='ArrowDown'){event.preventDefault();stepEvent(1);}
      else if(event.key.toLowerCase()==='b')saveMoment();
      else if(['1','2','3','4'].includes(event.key)&&state.view==='studio'){state.inspectorTab=['options','context','perception','simulate'][Number(event.key)-1];renderInspector();}
    });
  }

  function stepEvent(direction) {
    const current=events.findIndex(event=>event.id===state.selectedEventId);
    selectEvent(events[clamp(current+direction,0,events.length-1)].id);
  }

  function init() {
    renderEventTicks();renderEvents();renderPlayerHeader();renderInspector();renderSavedMoments();syncPitchMode();updateClockUI();updateWorkspaceClub();
    $$('.overlay-toggle').forEach(button=>{const active=state.overlays[button.dataset.overlay];button.classList.toggle('active',active);button.setAttribute('aria-pressed',String(active));});
    $$('.speed-control button').forEach(button=>button.classList.toggle('active',Number(button.dataset.speed)===state.speed));
    setupCanvas();setupImport();setupDialogs();setupCommandDialog();setupGlobalEvents();
    const initial=location.hash.slice(1)||state.view||'studio';switchView(initial,false);
    requestAnimationFrame(animationLoop);
  }

  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);
  else init();
})();
