var ctx=document.createElement('canvas').getContext('2d');
var F=96,GRAV=2600,AACC=1300,R=150,MT={};
var panel=document.getElementById('panel');
var shadow=document.getElementById('shadow');
var handle=document.getElementById('handle');
var ring=document.getElementById('ring');
var menu=document.getElementById('menu');
var pointer={x:-9999,y:-9999};
var W=0,H=0,groundY=0,t=0,menuBody=null;
var dragBody=null,dragLetter=null,rotBody=null,rotGrab=0,hoverBody=null,handleBody=null;
var bodies=[],freeG=[],parts=[],ALL=[],slots={},samples=[];
function clamp(v,a,b){return Math.max(a,Math.min(b,v));}
function shortAng(d){d=d%(Math.PI*2);if(d>Math.PI)d-=Math.PI*2;if(d<-Math.PI)d+=Math.PI*2;return d;}
function met(ch){
  if(MT[ch])return MT[ch];
  ctx.font='italic 96px Georgia,"Times New Roman",serif';
  var q=ctx.measureText(ch);
  var fba=q.fontBoundingBoxAscent||q.actualBoundingBoxAscent||72;
  var fbd=q.fontBoundingBoxDescent||q.actualBoundingBoxDescent||24;
  var ia=q.actualBoundingBoxAscent||0;
  var id=q.actualBoundingBoxDescent||0;
  var bl=(F-(fba+fbd))/2+fba;
  MT[ch]={top:bl-ia-F/2,bot:bl+id-F/2};
  return MT[ch];
}
function isLet(d){return d.type==='g'||d.type==='a'||d.type==='v';}
function GD(ch){
  var el=document.createElement('div');
  el.className='char';
  el.textContent=ch;
  document.body.appendChild(el);
  var d={el:el,ch:ch,type:ch,clone:false,body:null,sx:0,sy:0,w:el.offsetWidth,h:el.offsetHeight,wx:0,wy:0,vx:0,vy:0,anim:0,rung:false,pop:0,r:0,dead:false,m:met(ch)};
  ALL.push(d);
  el.addEventListener('pointerdown',function(e){gdDown(e,d);});
  el.addEventListener('dblclick',function(e){e.preventDefault();if(d.body&&d.body.mem.length)splitBody(d.body);});
  el.addEventListener('contextmenu',function(e){e.preventDefault();if(d.body&&d.body.mem.length)openMenu(e.clientX,e.clientY,d.body);});
  return d;
}
var mO=GD('m');
var gO=GD('g');
var aO=GD('a');
var vO=GD('v');
gO.el.style.zIndex='5';
aO.el.style.zIndex='5';
vO.el.style.zIndex='5';
freeG.push(gO,aO,vO);
function BODY(x,y){
  var B={x:x,y:y,vx:0,vy:0,th:0,glyphs:[],mem:[],open:null,close:null,plus:[],hasG:false,hasA:false,hasV:false,hw:40,hh:30,dv:0,drag:false,diss:false};
  bodies.push(B);
  return B;
}
function setF(B){
  B.hasG=false;B.hasA=false;B.hasV=false;
  for(var i=0;i<B.mem.length;i++){
    if(B.mem[i].type==='g')B.hasG=true;
    else if(B.mem[i].type==='a')B.hasA=true;
    else if(B.mem[i].type==='v')B.hasV=true;
  }
}
function addG(B,d){d.body=B;B.glyphs.push(d);}
function ensureStruct(B,n){
  if(n<2){
    B.open=null;B.close=null;B.plus=[];
    return;
  }
  if(!B.open){B.open=GD('(');B.open.body=B;B.glyphs.push(B.open);}
  if(!B.close){B.close=GD(')');B.close.body=B;B.glyphs.push(B.close);}
  while(B.plus.length<n-1){
    var p=GD('+');
    p.body=B;
    B.glyphs.push(p);
    B.plus.push(p);
  }
}
function layoutBody(B){
  var n=B.mem.length;
  ensureStruct(B,n);
  var mG=null;
  for(var i=0;i<B.glyphs.length;i++)if(B.glyphs[i].type==='m'){mG=B.glyphs[i];break;}
  var seq=[mG];
  if(n===1)seq.push(B.mem[0]);
  else if(n>1){
    seq.push(B.open);
    for(var j=0;j<n;j++){
      if(j)seq.push(B.plus[j-1]);
      seq.push(B.mem[j]);
    }
    seq.push(B.close);
  }
  var top=1e4,bot=-1e4;
  for(var k=0;k<seq.length;k++){
    if(seq[k].m.top<top)top=seq[k].m.top;
    if(seq[k].m.bot>bot)bot=seq[k].m.bot;
  }
  var dv=(top+bot)/2;
  var gap=n>=2?4:(n===1?-6:0);
  mG.sx=0;
  var cur=mG.w/2;
  for(var q=1;q<seq.length;q++){
    var e=seq[q];
    var left=cur+gap;
    e.sx=left+e.w/2;
    cur=left+e.w;
  }
  var fv=(cur-mG.w/2)/2;
  for(var r=0;r<seq.length;r++){
    seq[r].sx-=fv;
    seq[r].sy=-dv;
  }
  B.dv=dv;
  B.hw=(cur+mG.w/2)/2+5;
  B.hh=(bot-top)/2+1;
}
function slot(B,g){
  var co=Math.cos(B.th),si=Math.sin(B.th);
  return {x:B.x+g.sx*co-g.sy*si,y:B.y+g.sx*si+g.sy*co};
}
function initWorld(B){
  for(var i=0;i<B.glyphs.length;i++){
    var s=slot(B,B.glyphs[i]);
    B.glyphs[i].wx=s.x;
    B.glyphs[i].wy=s.y;
  }
}
function setSlots(){
  var tw=gO.w+aO.w+vO.w+44;
  panel.style.width=tw+'px';
  var gap=22;
  var x=W-24-tw+22;
  var y=84;
  var ls=[gO,aO,vO];
  for(var i=0;i<ls.length;i++){
    slots[ls[i].type]={x:x+ls[i].w/2,y:y};
    x+=ls[i].w+gap;
  }
}
function fireRing(x,y){
  ring.style.left=x+'px';
  ring.style.top=y+'px';
  ring.classList.remove('go');
  void ring.offsetWidth;
  ring.classList.add('go');
}
function tickGlyphs(B,dt){
  for(var i=0;i<B.glyphs.length;i++){
    var g=B.glyphs[i];
    if(g.anim>0){
      var s=slot(B,g);
      g.vx+=((s.x-g.wx)*150-g.vx*16)*dt;
      g.vy+=((s.y-g.wy)*150-g.vy*16)*dt;
      g.wx+=g.vx*dt;
      g.wy+=g.vy*dt;
      g.anim-=dt;
      if(g.anim<=0&&!g.rung){
        g.rung=true;
        fireRing(g.wx,g.wy);
      }
    }else{
      var s2=slot(B,g);
      g.wx=s2.x;
      g.wy=s2.y;
    }
  }
}
function walls(B,dt){
  var co=Math.abs(Math.cos(B.th)),si=Math.abs(Math.sin(B.th));
  var ex=B.hw*co+B.hh*si,ey=B.hw*si+B.hh*co;
  var res=B.hasG?0.42:0.65;
  if(B.x<ex){B.x=ex;if(B.vx<0)B.vx=-B.vx*res;}
  else if(B.x>W-ex){B.x=W-ex;if(B.vx>0)B.vx=-B.vx*res;}
  if(B.y<ey){B.y=ey;if(B.vy<0)B.vy=-B.vy*res;}
  var fl=groundY-ey;
  if(B.y>fl){
    B.y=fl;
    if(B.vy>0){
      if(B.vy>80){
        B.vy=-B.vy*res;
        B.vx*=0.85;
      }else B.vy=0;
    }
    B.vx*=Math.exp(-1.6*dt);
    if(Math.abs(B.vx)<5)B.vx=0;
  }
}
function stepBody(B,dt){
  if(B.drag){
    B.vx+=((pointer.x-B.x)*320-B.vx*26)*dt;
    B.vy+=((pointer.y-B.y)*320-B.vy*26)*dt;
    B.x+=B.vx*dt;
    B.y+=B.vy*dt;
    samples.push({x:B.x,y:B.y,t:performance.now()});
    if(samples.length>14)samples.shift();
  }else{
    var fr=B.hasG||B.hasA;
    var ax=0,ay=0;
    if(B.hasG)ay+=GRAV;
    if(B.hasA){ax+=-AACC*Math.cos(B.th);ay+=-AACC*Math.sin(B.th);}
    var dmp=Math.exp(-(fr?0.1:0.2)*dt);
    B.vx=B.vx*dmp+ax*dt;
    B.vy=B.vy*dmp+ay*dt;
    if(!fr&&Math.hypot(B.vx,B.vy)<3){B.vx=0;B.vy=0;}
    B.x+=B.vx*dt;
    B.y+=B.vy*dt;
  }
  if(!B.mem.length)B.th+=shortAng(0-B.th)*Math.min(1,9*dt);
  walls(B,dt);
}
function collide(){
  var arr=[];
  for(var i=0;i<bodies.length;i++)if(bodies[i].hasV&&!bodies[i].drag)arr.push(bodies[i]);
  for(var p=0;p<arr.length;p++)for(var q=p+1;q<arr.length;q++){
    var A=arr[p],C=arr[q];
    var aco=Math.abs(Math.cos(A.th)),asi=Math.abs(Math.sin(A.th));
    var cco=Math.abs(Math.cos(C.th)),csi=Math.abs(Math.sin(C.th));
    var aex=A.hw*aco+A.hh*asi,aey=A.hw*asi+A.hh*aco;
    var cex=C.hw*cco+C.hh*csi,cey=C.hw*csi+C.hh*cco;
    var dx=C.x-A.x,dy=C.y-A.y;
    var ox=aex+cex-Math.abs(dx);
    var oy=aey+cey-Math.abs(dy);
    if(ox<=0||oy<=0)continue;
    var nx=0,ny=0,pen=0;
    if(Math.abs(dx)<0.001&&Math.abs(dy)<0.001){nx=1;pen=Math.min(ox,oy);}
    else if(ox<oy){nx=dx>0?1:-1;pen=ox;}
    else{ny=dy>0?1:-1;pen=oy;}
    A.x-=nx*pen/2;C.x+=nx*pen/2;
    A.y-=ny*pen/2;C.y+=ny*pen/2;
    var rv=(C.vx-A.vx)*nx+(C.vy-A.vy)*ny;
    if(rv<-30){
      var c1=A.vx*nx+A.vy*ny,c2=C.vx*nx+C.vy*ny;
      A.vx+=(c2-c1)*nx;A.vy+=(c2-c1)*ny;
      C.vx+=(c1-c2)*nx;C.vy+=(c1-c2)*ny;
    }else if(rv<0){
      var d1=A.vx*nx+A.vy*ny,d2=C.vx*nx+C.vy*ny;
      var av=(d1+d2)/2;
      A.vx+=(av-d1)*nx;A.vy+=(av-d1)*ny;
      C.vx+=(av-d2)*nx;C.vy+=(av-d2)*ny;
    }
  }
}
function tickFree(dt){
  for(var i=0;i<freeG.length;i++){
    var d=freeG[i];
    if(d.drag){
      d.wx=pointer.x;
      d.wy=pointer.y;
    }else{
      var s=slots[d.type];
      if(!s)continue;
      d.vx+=((s.x-d.wx)*90-d.vx*11)*dt;
      d.vy+=((s.y-d.wy)*90-d.vy*11)*dt;
      d.wx+=d.vx*dt;
      d.wy+=d.vy*dt;
      if(Math.abs(d.wx-s.x)<3&&Math.abs(d.wy-s.y)<3&&Math.hypot(d.vx,d.vy)<24){
        d.wx=s.x;d.wy=s.y;d.vx=0;d.vy=0;
      }
    }
  }
}
function tickParts(dt){
  for(var i=parts.length-1;i>=0;i--){
    var p=parts[i];
    p.vy+=GRAV*0.6*dt;
    p.d.wx+=p.vx*dt;
    p.d.wy+=p.vy*dt;
    p.d.r+=p.vr*dt;
    p.d.el.style.opacity=String(Math.max(0,Math.min(1,p.life/0.55)));
    p.life-=dt;
    if(p.life<=0){
      p.d.el.remove();
      parts.splice(i,1);
    }
  }
}
function spawnPart(g,B){
  g.body=null;
  g.dead=true;
  var a=Math.atan2(g.wy-B.y,g.wx-B.x)+(Math.random()-0.5)*1.2;
  var sp=200+Math.random()*320;
  parts.push({d:g,vx:Math.cos(a)*sp+B.vx*0.4,vy:Math.sin(a)*sp-260+B.vy*0.3,r:B.th*57.3,vr:(Math.random()-0.5)*520,life:0.55});
}
function addMember(B,d){
  for(var i=0;i<B.mem.length;i++)if(B.mem[i].type===d.type)return false;
  var idx=freeG.indexOf(d);
  if(idx>=0)freeG.splice(idx,1);
  var co=Math.cos(B.th),si=Math.sin(B.th);
  var mG=null;
  for(var j=0;j<B.glyphs.length;j++)if(B.glyphs[j].type==='m'){mG=B.glyphs[j];break;}
  var mwx=B.x+mG.sx*co-mG.sy*si;
  var mwy=B.y+mG.sx*si+mG.sy*co;
  d.body=B;
  d.anim=1.4;
  d.rung=false;
  d.pop=1;
  B.glyphs.push(d);
  B.mem.push(d);
  B.mem.sort(function(x,y){var wx=x.type==='g'?0:x.type==='a'?1:2;var wy=y.type==='g'?0:y.type==='a'?1:2;return wx-wy;});
  setF(B);
  var prev=B.glyphs.slice();
  layoutBody(B);
  var nx=mG.sx,ny=mG.sy;
  B.x=mwx-(nx*co-ny*si);
  B.y=mwy-(nx*si+ny*co);
  for(var k=0;k<prev.length;k++){
    prev[k].anim=1.4;
    prev[k].vx=0;
    prev[k].vy=0;
  }
  for(var m=0;m<B.glyphs.length;m++){
    if(prev.indexOf(B.glyphs[m])<0)B.glyphs[m].pop=1;
  }
  return true;
}
function splitBody(B){
  if(B.diss||!B.mem.length)return;
  var mG=null;
  for(var i=0;i<B.glyphs.length;i++)if(B.glyphs[i].type==='m'){mG=B.glyphs[i];break;}
  var keepM=!mG.clone;
  var co=Math.cos(B.th),si=Math.sin(B.th);
  var mwx=B.x+mG.sx*co-mG.sy*si;
  var mwy=B.y+mG.sx*si+mG.sy*co;
  var gs=B.glyphs.slice();
  for(var j=0;j<gs.length;j++){
    var g=gs[j];
    if(g===mG&&keepM)continue;
    if(isLet(g)&&!g.clone){
      g.body=null;
      g.pop=1;
      g.vx=-120;
      g.vy=-480;
      freeG.push(g);
    }else spawnPart(g,B);
  }
  var ng=[];
  for(var k=0;k<B.glyphs.length;k++)if(B.glyphs[k].body===B)ng.push(B.glyphs[k]);
  B.glyphs=ng;
  B.mem.length=0;
  B.open=null;
  B.close=null;
  B.plus=[];
  setF(B);
  if(keepM){
    layoutBody(B);
    var nx=mG.sx,ny=mG.sy;
    B.x=mwx-(nx*co-ny*si);
    B.y=mwy-(nx*si+ny*co);
    initWorld(B);
    mG.rung=false;
    mG.pop=1;
  }else{
    var bi=bodies.indexOf(B);
    if(bi>=0)bodies.splice(bi,1);
  }
}
function copyBody(B){
  var C=BODY(B.x+34,B.y-30);
  C.th=B.th;
  C.vx=B.vx*0.5+40;
  C.vy=B.vy*0.5;
  for(var i=0;i<B.glyphs.length;i++){
    var src=B.glyphs[i];
    var g=GD(src.ch);
    g.clone=true;
    g.sx=src.sx;
    g.sy=src.sy;
    g.body=C;
    C.glyphs.push(g);
    if(g.type==='(')C.open=g;
    else if(g.type===')')C.close=g;
    else if(g.type==='+')C.plus.push(g);
    else if(isLet(g))C.mem.push(g);
  }
  C.hw=B.hw;
  C.hh=B.hh;
  C.dv=B.dv;
  setF(C);
  initWorld(C);
  for(var j=0;j<C.glyphs.length;j++)C.glyphs[j].pop=1;
}
function openMenu(x,y,B){
  menuBody=B;
  menu.classList.add('on');
  var mw=menu.offsetWidth,mh=menu.offsetHeight;
  menu.style.left=Math.min(x+14,W-mw-8)+'px';
  menu.style.top=Math.min(y+14,H-mh-8)+'px';
}
function hideMenu(){
  menu.classList.remove('on');
  menuBody=null;
}
function gdDown(e,d){
  if(e.button!==0||d.dead)return;
  hideMenu();
  if(d.body)startBodyDrag(d.body,e);
  else if(freeG.indexOf(d)>=0)startLetterDrag(d,e);
}
function startBodyDrag(B,e){
  if(B.diss)return;
  dragBody=B;
  B.drag=true;
  samples=[];
  B.vx=0;
  B.vy=0;
  pointer.x=e.clientX;
  pointer.y=e.clientY;
  e.preventDefault();
}
function startLetterDrag(d,e){
  dragLetter=d;
  d.drag=true;
  d.vx=0;
  d.vy=0;
  pointer.x=e.clientX;
  pointer.y=e.clientY;
  e.preventDefault();
}
function releaseVel(B){
  var now=performance.now();
  var old=null;
  for(var i=samples.length-1;i>=0;i--){
    if(now-samples[i].t>=70){old=samples[i];break;}
  }
  if(old&&now-old.t>5){
    B.vx=(B.x-old.x)/((now-old.t)/1000);
    B.vy=(B.y-old.y)/((now-old.t)/1000);
    var sp=Math.hypot(B.vx,B.vy);
    if(sp>2800){B.vx*=2800/sp;B.vy*=2800/sp;}
  }else{B.vx=0;B.vy=0;}
}
function tryMerge(d){
  var best=null,bd=R;
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    var dup=false;
    for(var j=0;j<B.mem.length;j++)if(B.mem[j].type===d.type){dup=true;break;}
    if(dup)continue;
    var dist=Math.hypot(B.x-d.wx,B.y-d.wy);
    if(dist<bd){bd=dist;best=B;}
  }
  if(best)addMember(best,d);
}
function onUp(){
  if(dragBody){
    releaseVel(dragBody);
    dragBody.drag=false;
    dragBody=null;
  }else if(dragLetter){
    var d=dragLetter;
    d.drag=false;
    dragLetter=null;
    tryMerge(d);
  }else if(rotBody){
    rotBody=null;
  }
}
function cancelDrags(){
  if(dragBody){dragBody.drag=false;dragBody=null;}
  if(dragLetter){dragLetter.drag=false;dragLetter=null;}
  dragBody=null;
  dragLetter=null;
  rotBody=null;
}
function drawChar(d){
  var deg=d.body?d.body.th*57.2958:(d.r||0);
  var s=1+(d.pop>0?d.pop*0.55:0);
  d.el.style.transform='translate3d('+(d.wx-d.w/2)+'px,'+(d.wy-d.h/2)+'px,0) rotate('+deg+'deg) scale('+s+')';
}
function renderShadow(){
  var Bn=null,bot=-1e9;
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    var co=Math.abs(Math.cos(B.th)),si=Math.abs(Math.sin(B.th));
    var ey=B.hw*si+B.hh*co;
    var bb=B.y+ey;
    if(bb>bot){bot=bb;Bn=B;}
  }
  if(!Bn){shadow.style.opacity='0';return;}
  var c2=Math.abs(Math.cos(Bn.th)),s2=Math.abs(Math.sin(Bn.th));
  var ex=Math.max(24,Bn.hw*c2+Bn.hh*s2);
  var gap=groundY-bot;
  var k=clamp(1-gap/380,0,1);
  shadow.style.opacity=(k*0.2).toFixed(3);
  var w=ex*(0.7+0.6*(1-k));
  shadow.style.width=w+'px';
  shadow.style.transform='translate3d('+(Bn.x-w/2)+'px,'+(groundY+5)+'px,0)';
}
function renderHandle(){
  var B=hoverBody||rotBody;
  handle.classList.remove('on');
  handleBody=null;
  if(!B||!B.hasA)return;
  var r=B.hh+40;
  var hx=B.x+r*Math.sin(B.th);
  var hy=B.y-r*Math.cos(B.th);
  handle.style.transform='translate3d('+(hx-15)+'px,'+(hy-15)+'px,0) rotate('+(B.th*57.2958)+'deg)';
  handle.classList.add('on');
  handleBody=B;
}
function hoverCheck(){
  hoverBody=null;
  if(dragBody||dragLetter||rotBody)return;
  for(var i=bodies.length-1;i>=0;i--){
    var B=bodies[i];
    if(!B.hasA)continue;
    var co=Math.abs(Math.cos(B.th)),si=Math.abs(Math.sin(B.th));
    var ex=B.hw*co+B.hh*si+20,ey=B.hw*si+B.hh*co+20;
    if(Math.abs(pointer.x-B.x)<ex&&Math.abs(pointer.y-B.y)<ey){hoverBody=B;break;}
  }
  if(!hoverBody&&handleBody){
    var C=handleBody;
    var r=C.hh+40;
    var hx=C.x+r*Math.sin(C.th);
    var hy=C.y-r*Math.cos(C.th);
    if(Math.hypot(pointer.x-hx,pointer.y-hy)<34)hoverBody=C;
  }
}
function tickPops(dt){
  for(var i=0;i<ALL.length;i++)if(ALL[i].pop>0)ALL[i].pop-=dt*2.6;
}
function step(dt){
  t+=dt;
  if(rotBody){
    var tg=Math.atan2(pointer.y-rotBody.y,pointer.x-rotBody.x)-rotGrab;
    rotBody.th+=shortAng(tg-rotBody.th)*Math.min(1,20*dt);
  }
  for(var i=0;i<bodies.length;i++){
    stepBody(bodies[i],dt);
    tickGlyphs(bodies[i],dt);
  }
  collide();
  for(var j=0;j<bodies.length;j++)walls(bodies[j],0);
  tickFree(dt);
  tickParts(dt);
  tickPops(dt);
  hoverCheck();
}
function render(){
  for(var i=0;i<bodies.length;i++)for(var j=0;j<bodies[i].glyphs.length;j++)drawChar(bodies[i].glyphs[j]);
  for(var k=0;k<freeG.length;k++)drawChar(freeG[k]);
  for(var m=0;m<parts.length;m++)drawChar(parts[m].d);
  renderShadow();
  renderHandle();
}
function resize(){
  W=innerWidth;
  H=innerHeight;
  groundY=Math.floor(H*0.8)-1;
  setSlots();
  for(var i=0;i<bodies.length;i++)walls(bodies[i],0.016);
}
function refresh(){
  for(var k in MT)delete MT[k];
  for(var i=0;i<ALL.length;i++){
    var g=ALL[i];
    g.w=g.el.offsetWidth;
    g.h=g.el.offsetHeight;
    g.m=met(g.ch);
  }
  for(var j=0;j<bodies.length;j++){
    layoutBody(bodies[j]);
    initWorld(bodies[j]);
  }
  setSlots();
  for(var m=0;m<freeG.length;m++){
    var s=slots[freeG[m].type];
    if(s){freeG[m].wx=s.x;freeG[m].wy=s.y;}
  }
}
menu.addEventListener('pointerdown',function(e){
  e.stopPropagation();
  if(menuBody)copyBody(menuBody);
  hideMenu();
});
window.addEventListener('pointerdown',function(e){
  if(e.target!==menu)hideMenu();
},true);
handle.addEventListener('pointerdown',function(e){
  var B=hoverBody||handleBody;
  if(!B||!B.hasA)return;
  rotBody=B;
  rotGrab=Math.atan2(e.clientY-B.y,e.clientX-B.x)-B.th;
  e.preventDefault();
  e.stopPropagation();
});
window.addEventListener('pointermove',function(e){
  pointer.x=e.clientX;
  pointer.y=e.clientY;
});
window.addEventListener('pointerup',onUp);
window.addEventListener('blur',cancelDrags);
document.addEventListener('pointercancel',cancelDrags);
window.addEventListener('resize',resize);
resize();
var B0=BODY(W/2,groundY-320);
addG(B0,mO);
layoutBody(B0);
initWorld(B0);
setSlots();
for(var fi=0;fi<freeG.length;fi++){
  var fs=slots[freeG[fi].type];
  freeG[fi].wx=fs.x;
  freeG[fi].wy=fs.y;
}
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(refresh);
var last=performance.now();
function frame(now){
  var dt=Math.min((now-last)/1000,0.033);
  last=now;
  step(dt);
  render();
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
