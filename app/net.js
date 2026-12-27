// Two players: what is sent, what is believed, and what is shown of the other ship.
// Each side flies its own ship and decides about its own damage; whoever fires decides whether it hits.
// In a game together against Dorn, the first player's browser runs Dorn.
const NET=(()=>{
const num=(a,n)=>Array.isArray(a)&&a.length===n&&a.every(v=>Number.isFinite(v)&&Math.abs(v)<1e4),r3=v=>Math.round(v*1000)/1000;
const n={open:false,side:0,name:'Speler',go:0,peerPaused:false,heard:0,lobby:null,slow:false,cb:null};let ws=null,tries=0;
n.send=m=>{if(ws&&ws.readyState===1)ws.send(JSON.stringify(m))};
n.connect=cb=>{n.cb=cb;if(typeof WebSocket==='undefined'||!/^http/.test(location.protocol)||!window.TOGETHER)return;let was=false;try{ws=new WebSocket((location.protocol==='https:'?'wss://':'ws://')+location.host+'/ws')}catch(e){return}
ws.onopen=()=>{was=n.open=true;tries=0;cb.lobby();cb.open()};ws.onmessage=e=>{let m;try{m=JSON.parse(e.data)}catch(x){return}if(m&&typeof m.t==='string')take(m)};ws.onclose=()=>{n.open=false;n.lobby=null;cb.lobby();cb.gone('bye');if(was||tries)if(tries++<20)setTimeout(()=>n.connect(cb),3000)}};
const take=m=>{const c=n.cb;n.heard=performance.now();
if(m.t==='lobby'){n.lobby=m;n.slow=false;c.lobby()}
else if(m.t==='slow'){n.slow=true;n.lobby=null;c.lobby()}
else if(m.t==='pair'){n.name=String(m.name||'Speler').slice(0,14);n.side=m.side?1:0;n.peerPaused=false;c.pair(m.mode==='coop'?'coop':'versus',[0,1,2].includes(m.lv)?m.lv:1)}
else if(m.t==='bye'||m.t==='ended')c.gone(m.t);
else if(m.t==='p'){n.peerPaused=!!m.v;if(!m.v&&m.n)n.go=performance.now()+3000}
else if(m.t==='s'){if(num(m.a,14))c.ship(0,m.a);if(num(m.f,14))c.ship(1,m.f)}
else if(m.t==='f'){if(num(m.p,3)&&num(m.d,3)&&Number.isInteger(m.k)&&m.k>=0&&m.k<6)c.fire(m.w?1:0,m.k,m.p,m.d)}
else if(m.t==='h'){if(Number.isFinite(m.d)&&m.d>0)c.hit(Math.min(80,m.d))}
else if(m.t==='d'||m.t==='x')c.down(m.t);
else if(m.t==='g'&&Number.isInteger(m.i))c.taken(m.i)};
n.pack=s=>[s.p.x,s.p.y,s.p.z,s.q.x,s.q.y,s.q.z,s.q.w,s.v.x,s.v.y,s.v.z,s.hp,s.sh,s.w,s.dead?1:0].map(r3);
// the other ship: glide to where it should be by now
n.unpack=(s,a)=>{const f=!s.net;s.net=s.net||{p:V(),q:new THREE.Quaternion(),v:V()};s.net.p.set(a[0],a[1],a[2]);s.net.q.set(a[3],a[4],a[5],a[6]).normalize();s.net.v.set(a[7],a[8],a[9]);s.net.t=performance.now();s.hp=Math.min(100,Math.max(0,a[10]));s.sh=Math.min(100,Math.max(0,a[11]));s.w=Math.min(5,Math.max(0,a[12]|0));if(f){s.p.copy(s.net.p);s.q.copy(s.net.q)}};
const to=V();n.glide=(s,dt)=>{const g=s.net;if(!g)return;to.copy(g.p).addScaledVector(g.v,Math.min(.25,(performance.now()-g.t)/1000));if(to.distanceTo(s.p)>12)s.p.copy(to);else s.p.lerp(to,1-Math.exp(-16*dt));s.q.slerp(g.q,1-Math.exp(-18*dt));s.v.copy(g.v)};
return n})();
