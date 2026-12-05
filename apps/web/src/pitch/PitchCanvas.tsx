import { useEffect, useRef } from 'react';
import { samplePlayers } from '../data/sample';

interface Props {
  clockMs: number;
  selectedPlayerId: string | null;
  mode: 'tracking' | 'proxy' | 'options';
  onSelectPlayer: (id: string) => void;
}

type Positioned = (typeof samplePlayers)[number] & { px: number; py: number; orientation: number };

function positioned(clockMs: number): Positioned[] {
  const t=(clockMs-1_864_000)/1_000;
  return samplePlayers.map((player,index)=>({
    ...player,
    px:Math.max(1,Math.min(104,player.x+Math.sin(t*.26+player.phase)*(1.2+(index%3)*.6))),
    py:Math.max(1,Math.min(67,player.y+Math.cos(t*.19+player.phase)*(1+(index%2)*.55))),
    orientation:player.team==='home' ? Math.sin(t*.17+index)*.3 : Math.PI+Math.sin(t*.15+index)*.3
  }));
}

export function PitchCanvas({ clockMs, selectedPlayerId, mode, onSelectPlayer }: Props) {
  const ref=useRef<HTMLCanvasElement>(null);
  const geometry=useRef<{x:number;y:number;w:number;h:number}>({x:0,y:0,w:1,h:1});

  useEffect(()=>{
    const canvas=ref.current;
    if(!canvas)return;
    const context=canvas.getContext('2d');
    if(!context)return;
    const draw=()=>{
      const rect=canvas.getBoundingClientRect();
      const dpr=Math.min(devicePixelRatio||1,2);
      canvas.width=Math.floor(rect.width*dpr);canvas.height=Math.floor(rect.height*dpr);
      context.setTransform(dpr,0,0,dpr,0,0);
      const pad=18,ratio=105/68;
      let w=rect.width-pad*2,h=w/ratio;
      if(h>rect.height-pad*2){h=rect.height-pad*2;w=h*ratio;}
      const x=(rect.width-w)/2,y=(rect.height-h)/2;
      geometry.current={x,y,w,h};
      context.clearRect(0,0,rect.width,rect.height);
      const backdrop=context.createRadialGradient(rect.width/2,rect.height/2,20,rect.width/2,rect.height/2,rect.width*.7);
      backdrop.addColorStop(0,'#0a1b22');backdrop.addColorStop(1,'#040b12');context.fillStyle=backdrop;context.fillRect(0,0,rect.width,rect.height);
      const grass=context.createLinearGradient(x,y,x+w,y+h);grass.addColorStop(0,'#12664c');grass.addColorStop(.48,'#0b513e');grass.addColorStop(1,'#073b30');context.fillStyle=grass;context.fillRect(x,y,w,h);
      for(let band=0;band<10;band++){context.fillStyle=band%2?'rgba(255,255,255,.024)':'rgba(0,0,0,.052)';context.fillRect(x+band*w/10,y,w/10,h);}
      const vignette=context.createRadialGradient(x+w/2,y+h/2,Math.min(w,h)*.12,x+w/2,y+h/2,Math.max(w,h)*.62);vignette.addColorStop(0,'rgba(0,0,0,0)');vignette.addColorStop(.72,'rgba(0,0,0,.025)');vignette.addColorStop(1,'rgba(0,0,0,.18)');context.fillStyle=vignette;context.fillRect(x,y,w,h);
      const point=(wx:number,wy:number)=>({x:x+wx/105*w,y:y+wy/68*h});
      context.strokeStyle='rgba(240,252,247,.8)';context.lineWidth=1;
      context.strokeRect(x+.5,y+.5,w-1,h-1);context.beginPath();context.moveTo(x+w/2,y);context.lineTo(x+w/2,y+h);context.stroke();
      context.beginPath();context.arc(x+w/2,y+h/2,9.15*w/105,0,Math.PI*2);context.stroke();
      const boxW=16.5*w/105,boxH=40.3*h/68,goalH=7.32*h/68;
      context.strokeRect(x,y+(h-boxH)/2,boxW,boxH);context.strokeRect(x+w-boxW,y+(h-boxH)/2,boxW,boxH);
      context.strokeStyle='rgba(230,248,242,.52)';context.strokeRect(x-5,y+(h-goalH)/2,5,goalH);context.strokeRect(x+w,y+(h-goalH)/2,5,goalH);
      context.strokeStyle='rgba(215,240,233,.18)';context.lineWidth=.7;
      for(let net=1;net<4;net++){const ny=y+(h-goalH)/2+goalH*(net/4);context.beginPath();context.moveTo(x-5,ny);context.lineTo(x,ny);context.stroke();context.beginPath();context.moveTo(x+w,ny);context.lineTo(x+w+5,ny);context.stroke();}
      const players=positioned(clockMs),selected=players.find(player=>player.id===selectedPlayerId)??players[6];
      if(mode==='proxy'){
        const p=point(selected.px,selected.py),radius=27*w/105;
        const gradient=context.createRadialGradient(p.x,p.y,2,p.x,p.y,radius);gradient.addColorStop(0,'rgba(85,216,255,.22)');gradient.addColorStop(1,'rgba(85,216,255,0)');
        context.fillStyle=gradient;context.beginPath();context.moveTo(p.x,p.y);context.arc(p.x,p.y,radius,selected.orientation-.9,selected.orientation+.9);context.closePath();context.fill();
      }
      if(mode==='options'){
        const actor=point(selected.px,selected.py);
        players.filter(player=>player.team===selected.team&&player.id!==selected.id).sort((a,b)=>Math.hypot(a.px-selected.px,a.py-selected.py)-Math.hypot(b.px-selected.px,b.py-selected.py)).slice(0,4).forEach((target,index)=>{
          const p=point(target.px,target.py);context.save();context.strokeStyle=index===0?'#5de3a1':'rgba(85,216,255,.7)';context.setLineDash(index===0?[]:[6,5]);context.lineWidth=index===0?2:1.4;context.beginPath();context.moveTo(actor.x,actor.y);context.lineTo(p.x,p.y);context.stroke();context.restore();
        });
      }
      players.forEach(player=>{
        const p=point(player.px,player.py),isSelected=player.id===selectedPlayerId,r=isSelected?10:7.5;
        if(isSelected){context.strokeStyle='rgba(255,255,255,.95)';context.lineWidth=1.5;context.beginPath();context.arc(p.x,p.y,r+4,0,Math.PI*2);context.stroke();context.strokeStyle='rgba(92,221,255,.35)';context.lineWidth=1;context.beginPath();context.arc(p.x,p.y,r+8,0,Math.PI*2);context.stroke();}
        context.save();context.shadowColor=player.team==='home'?'rgba(92,221,255,.38)':'rgba(255,118,110,.34)';context.shadowBlur=isSelected?12:5;context.fillStyle=player.team==='home'?'#5cddff':'#ff766e';context.strokeStyle='rgba(255,255,255,.82)';context.beginPath();context.arc(p.x,p.y,r,0,Math.PI*2);context.fill();context.stroke();context.restore();
        context.fillStyle='#07101b';context.font='800 8px ui-monospace';context.textAlign='center';context.textBaseline='middle';context.fillText(String(player.number),p.x,p.y);
      });
    };
    const observer=new ResizeObserver(draw);observer.observe(canvas);draw();return()=>observer.disconnect();
  },[clockMs,selectedPlayerId,mode]);

  const select=(event:React.PointerEvent<HTMLCanvasElement>)=>{
    const canvas=ref.current;if(!canvas)return;
    const rect=canvas.getBoundingClientRect(),g=geometry.current;
    const click={x:event.clientX-rect.left,y:event.clientY-rect.top};
    let best:{id:string;distance:number}|null=null;
    for(const player of positioned(clockMs)){
      const p={x:g.x+player.px/105*g.w,y:g.y+player.py/68*g.h};const distance=Math.hypot(p.x-click.x,p.y-click.y);
      if(distance<22&&(!best||distance<best.distance))best={id:player.id,distance};
    }
    if(best)onSelectPlayer(best.id);
  };

  return <canvas ref={ref} onPointerDown={select} aria-label="Interactive top-down tracking pitch. Synthetic fixture." />;
}
