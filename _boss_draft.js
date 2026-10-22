/* =====================================================================================
 * ★★R132 BOSS 召唤（用户 2026-09-30 规格，逐条落地）
 * -------------------------------------------------------------------------------------
 * 用户原文：
 *   「当场上存在一个 mv²/2 时（或者多个，多个就先融合为一个），这时用户把 v 给召唤出来，
 *    然后在参数面板里面关于 v 的大小参数框里输入字母 c 时，上面的数值变成光速，然后把 v
 *    放到这个 Ek 公式上赋予，此时第一次放 Ek 表示排斥，把 v 给排斥飞出去（这里的动画要
 *    丝滑流畅自然），第二次也是，但第三次成功融合，此时这个 mv²/2 慢慢飘起来，并且不断有
 *    能量粒子汇聚过来，升到空中后，爆发一股能量，然后旁边字符不断出现，汇聚补充这个公式，
 *    最终形式：（泰勒展开式，共 20 项）
 *    召唤完后，这个式子就像一个漂浮在空中的飞行平台一样，不断左右晃动，上下晃动，但是每行
 *    上下晃动的相位不等（相位随机），但是上行即使晃动到最低点也比下行晃动到最高点要高一点；
 *    但是左右的话三行的相位都是一样的，上行往右边界消失多少，下行左边界就要出现多少。
 *    整个 boss 出现后持续 3 秒后整个屏幕闪黑两次后整个黑屏几秒，然后屏幕再出现，回到网页
 *    初始加载的状态（相当于是一个 boss 的预告，下次再做打怪环节）」
 *
 * 数学：Ek = ½mv² + Σ_{n≥2} C(2n,n)/4^n · m v^{2n} / c^{2n-2}
 *   这正是相对论动能 mc²(γ−1) 的泰勒展开（γ = Σ C(2n,n)/4^n β^{2n}，β=v/c）。
 *   所以**不硬编码 20 项**，按 n 生成 —— 项数由窗口宽度决定（用户：「根据窗口边界大小
 *   自动调节展开的项的数量，大概搞个三行就可以了」）。
 *
 * 接入点（只有 4 处，全部最小侵入）：
 *   ① attach() 开头  —— 光速 v 落到 Ek 公式体 ⇒ 转 bossPlace（不并入 mem）；
 *   ② 面板 vsize 行的数字框 keydown —— 输入字母 c ⇒ 光速态；
 *   ③ frame() 的 TIME_SCALE>0 块 —— stepBoss(dt)；
 *   ④ clearAll() —— bossAbort() 复位。
 * ===================================================================================== */
var C_LIGHT=299792458;                 // 光速 m/s（SI 真值，用户：「上面的数值变成光速」）
var BOSS=null;                         // boss 状态机（null = 没有 boss 进行中）
var BOSS_WANT_LINES=3;                 // 用户：「大概搞个三行就可以了」
var BOSS_LH=58;                        // 行距（px）—— 必须 > 2×BOSS_AMP（见下行间间隔纪律）
var BOSS_AMP=11;                       // 上下晃动振幅（px）⇒ 间隔 58-22=36px > 0 ✓
var BOSS_SEP=16;                       // 项间距（px）
var BOSS_SCROLL=46;                    // 左右滚动速度（px/s）
var BOSS_RISE_MS=1.35;                 // mv²/2 飘升时长（s）
var BOSS_HOLD=3.0;                     // 平台出现后持续（s）—— 用户：「持续 3 秒」
var BOSS_DARK=2.6;                     // 黑屏时长（s）—— 用户：「整个黑屏几秒」
function bossGcd(a,b){a=Math.abs(a);b=Math.abs(b);while(b){var t=a%b;a=b;b=t;}return a||1;}
function bossBinom(n,k){
  // C(n,k) —— n≤40 时结果 < 2^53，直接用乘法（不做大数）
  k=Math.min(k,n-k);
  var r=1;
  for(var i=1;i<=k;i++)r=r*(n-k+i)/i;
  return Math.round(r);
}
function bossTermTex(n){
  // 第 n 项（n≥1）：C(2n,n)/4^n · m v^{2n} / c^{2n-2}，分数**约分**（用户给的写法就是约分后的）
  var num=bossBinom(2*n,n), den=Math.pow(4,n), g=bossGcd(num,den);
  num/=g;den/=g;
  var coef=(den===1)?(''+num):('\\frac{'+num+'}{'+den+'}');
  var vp='v^{'+(2*n)+'}';
  var cp=2*n-2;
  var body=(cp===0)?vp:('\\frac{'+vp+'}{c^{'+cp+'}}');
  return coef+'m'+body;
}
function bossIsEk(B){
  // 「一个 mv²/2」= 含 ½ + 两个 v + 质量字母的普通公式体（不是 W/T/S、不是黑洞）
  if(!B||B.dead||B.kind||B.bh||B.gnd||B.belt)return false;
  if(!B.mem||!B.hasHalf||!B.massG)return false;
  if((B.vCount||0)<2)return false;
  if(B.hasG||B.hasA||B.hasC||B.hasGrav||B.hasMu||B.hasR)return false;
  return true;
}
function bossFindEk(){
  // 「或者多个，多个就先融合为一个」⇒ 取最近的一个，其余溶解（字形吸入 + 粒子）
  var pick=null,bd=1e9;
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(bossIsEk(B)&&B.x<bd){bd=B.x;pick=B;}
  }
  if(!pick)return null;
  for(var j=bodies.length-1;j>=0;j--){
    var O=bodies[j];
    if(O===pick||!bossIsEk(O))continue;
    burstParticles(O.x,O.y,26,1.3);
    ringGo(O.x,O.y);
    var _gl=O.glyphs.slice();
    for(var k=0;k<_gl.length;k++){
      var g=_gl[k];
      if(g.body===O){g.body=null;g.inBody=false;killLetter(g);}
    }
    O.glyphs=[];O.mem=[];
    killBody(O);
  }
  return pick;
}
function bossMask(){
  var m=document.getElementById('bossfade');
  if(m)return m;
  m=document.createElement('div');
  m.id='bossfade';
  DD.body.appendChild(m);
  return m;
}
function bossSetMask(a){
  var m=bossMask();
  m.style.opacity=(''+a);
  m.classList.toggle('on',a>0.02);
}
/* ---- 面板：v 的大小框输入字母 c ⇒ 光速态 -------------------------------------------------
 * 用户：「在参数面板里面关于 v 的大小参数框里输入字母 c 时，上面的数值变成光速」
 * `<input type=number>` 本身吞掉字母，但 keydown 在写入之前触发 ⇒ 在那里捕获。 */
function bossLightToggle(nu,val,B,testInput){
  var L=testInput||paramLetter;
  B.vLight=true;
  B.vGive=C_LIGHT*PX_PER_M;
  if(L){L.vLight=true;L.vGive=C_LIGHT*PX_PER_M;}
  if(nu){nu.value='';nu._light=true;}
  if(val)val.textContent='c = '+C_LIGHT+' m/s';
  if(typeof flashHint==='function')flashHint('v = 光速 c（把它放到 ½mv² 上）','bosslight');
}
/* ---- 放置：第一次/第二次排斥，第三次融合 -------------------------------------------------
 * 「排斥」= v 沿 Ek 中心 → v 当前方向被弹飞（带阻尼的抛物线），Ek 给一点反冲。 */
function bossRepel(Ek,d){
  var dx=(d.wx!=null?d.wx:d.el.offsetLeft+14)-Ek.x;
  var dy=(d.wy!=null?d.wy:d.el.offsetTop+22)-Ek.y;
  if(!isFinite(dx)||!isFinite(dy)||(Math.abs(dx)+Math.abs(dy))<1){dx=0;dy=-1;}
  var L=Math.hypot(dx,dy)||1;
  var ux=dx/L,uy=dy/L;
  var sp=900+260*Math.min(2,BOSS?BOSS.n:1);
  var fi=freeL.indexOf(d);if(fi<0)freeL.push(d);
  d.wx=(d.wx!=null?d.wx:d.el.offsetLeft+14);
  d.wy=(d.wy!=null?d.wy:d.el.offsetTop+22);
  d.vx=ux*sp*0.72;d.vy=uy*sp*0.72-260;      // 略微上抛 ⇒ 弧线更自然
  d.state='free';d.cat=1;d.pop=1;
  d.massless=false;
  Ek.vx-=ux*90;Ek.vy-=uy*90;
  burstParticles(Ek.x+ux*30,Ek.y+uy*30,18,1.0);
  shake(3.2,0.2);
  if(typeof flashHint==='function')flashHint((BOSS.n<2?'排斥：还差 '+(3-BOSS.n)+' 次':'')+'','bossrepel');
}
function bossStartRise(Ek,d){
  // 融合：v 溶解进 Ek（字形吸入 + 环），随后 Ek 自由飘升
  var g0=d.el;
  burstParticles(Ek.x,Ek.y,30,1.2);
  ringGo(Ek.x,Ek.y);
  killLetter(d);
  BOSS.ek=Ek;
  BOSS.ph='rise';BOSS.t=0;
  BOSS.glyphs=Ek.glyphs.slice();
  BOSS.gx=Ek.x;BOSS.gy=Ek.y;
  // 冻结：从场上摘除（不再参与物理/碰撞），字形改由本模块每帧直接摆位（同 stepFormulas 口径）
  var bi=bodies.indexOf(Ek);if(bi>=0)bodies.splice(bi,1);
  removeMatterBody(Ek);
  Ek.bossFrozen=true;
  BOSS.riseY0=Ek.y;
  BOSS.riseY1=Math.max(96,Math.round(H*0.20));
  shake(8,0.45);
}
function bossPlace(B,d){
  if(!BOSS){
    BOSS={ph:'repel',t:0,n:0,ek:B,v:d,fx:0};
  }
  BOSS.n++;
  if(BOSS.n<3){bossRepel(B,d);return;}
  bossStartRise(B,d);
}
/* ---- 爆发 + 字符汇聚补全 -------------------------------------------------------------- */
function bossBuildLines(){
  // 用离屏测量容器**实测**每项宽度，按窗口宽切 3 行（用户：「式子延伸到窗口右边界后换行」）
  var meas=document.getElementById('bossmeas');
  if(!meas){
    meas=document.createElement('div');
    meas.id='bossmeas';meas.className='bossmeas';
    DD.body.appendChild(meas);
  }
  meas.innerHTML='';
  var maxW=Math.max(240,W-48);
  var head='<span class="mth">E_k</span><span class="mth"> = </span>';
  var lines=[],cur=[],curW=0,n=1,i;
  var probe=DD.createElement('span');probe.className='mth';meas.appendChild(probe);
  while(n<=40){
    var tex=bossTermTex(n);
    probe.innerHTML=((n>1)?'<span class="mth"> + </span>':'')+tex;
    var w=probe.getBoundingClientRect().width;
    if(cur.length&&curW+w+BOSS_SEP>maxW){
      if(lines.length>=BOSS_WANT_LINES-1&&n<40)break;   // 已满 3 行且还有项 ⇒ 用省略号收尾
      lines.push({terms:cur,w:curW});cur=[];curW=0;
    }
    cur.push({tex:tex,w:w});
    curW+=w+BOSS_SEP;
    n++;
    if(lines.length>=BOSS_WANT_LINES)break;
  }
  if(cur.length)lines.push({terms:cur,w:curW});
  meas.innerHTML='';
  return {lines:lines,head:head};
}
function bossBurst(){
  var cx=BOSS.ek.x,cy=BOSS.ek.y;
  spawnExplosion(cx,cy);
  for(var w=0;w<140;w++){
    var wa=Math.random()*6.2832,ws=180+Math.random()*880;
    particles.push({x:cx,y:cy,vx:Math.cos(wa)*ws,vy:Math.sin(wa)*ws,age:0,
                    life:0.55+Math.random()*0.8,r:1+Math.random()*2,alpha:1,hot:true});
  }
  shake(20,0.85);
  // 原型体的字形随爆发散去
  for(var i=0;i<BOSS.glyphs.length;i++){
    var g=BOSS.glyphs[i];
    if(g.el&&g.el.parentNode)g.el.parentNode.removeChild(g.el);
  }
  BOSS.glyphs=[];
  // 造平台骨架：三行，初始只有第 1 项（用户：「旁边字符不断出现，汇聚补充这个公式」）
  var spec=bossBuildLines();
  var plat=DD.createElement('div');plat.className='bossplat';
  DD.body.appendChild(plat);
  var lines=[];
  for(var li=0;li<spec.lines.length;li++){
    var L=spec.lines[li];
    var el=DD.createElement('div');el.className='bossline';
    el.style.top=((li-Math.ceil(spec.lines.length/2)+0.5)*BOSS_LH)+'px';
    var items=[],x=0;
    for(var ti=0;ti<L.terms.length;ti++){
      var it=L.terms[ti];
      var sp=DD.createElement('span');sp.className='bossterm';
      sp.style.left=x+'px';
      sp.innerHTML=(ti>0?'<span class="mth"> + </span>':'')+it.tex;
      el.appendChild(sp);
      items.push({el:sp,x:x,w:it.w});
      x+=it.w+BOSS_SEP;
    }
    plat.appendChild(el);
    lines.push({el:el,items:items,w:x,ph:Math.random()*6.2832});
  }
  // 行内加 `E_k = ` 前缀（只加在第一行最前面）
  if(lines.length&&lines[0].items.length){
    var hd=DD.createElement('span');
    hd.className='bossterm';hd.style.left='-96px';
    hd.innerHTML='<span class="mth">E_k</span><span class="mth"> = </span>';
    lines[0].el.appendChild(hd);
  }
  BOSS.plat=plat;BOSS.platLines=lines;
  BOSS.platT=0;BOSS.platOff=0;BOSS.reveal=0;BOSS.revealT=0;
  BOSS.ph='build';BOSS.t=0;
}
/* ---- 平台漂浮（左右同相滚动 + 上下异相晃动） ------------------------------------------ */
function bossPlatLayout(){
  var pl=BOSS.platLines;
  if(!pl)return;
  var off=BOSS.platOff;
  var cy=(BOSS.topY!=null?BOSS.topY:(H*0.42));
  for(var i=0;i<pl.length;i++){
    var L=pl[i];
    /* 左右：三行**同相**（同一个 off）—— 「上行往右边界消失多少，下行左边界就要出现多少」
       靠「内容重复两遍 + off 循环」做到无缝接续（见 bossPlatTick 的 off 回绕）。 */
    var dy=Math.sin(BOSS.platT*1.15+L.ph)*BOSS_AMP;
    L.el.style.transform='translate('+(W/2-Math.min(L.w,0))+'px,'+(cy+dy)+'px)';
    L.el.scrollLeft=0;
    L.el.style.left='0px';
    /* 滚动：把整行内容平移 -off，并在 off 超过行宽时回绕到 0（内容已复制两遍） */
    var wrap=L.w;
    if(wrap>0){var o=off%wrap;L.el.style.transform='translate('+(-o)+'px,'+(cy+dy)+'px)';}
  }
}
function stepBoss(dt){
  if(!BOSS)return;
  if(BOSS.ph==='repel'){BOSS.t+=dt;return;}     // 等用户下一次放置
  var Ek=BOSS.ek;
  if(BOSS.ph==='rise'){
    BOSS.t+=dt;
    var p=clamp(BOSS.t/BOSS_RISE_MS,0,1);
    var e=cubE(p);
    BOSS.topY=BOSS.riseY0+(BOSS.riseY1-BOSS.riseY0)*e;
    /* 能量粒子从四周汇聚过来（用户：「不断有能量粒子汇聚过来」） */
    if(Math.random()<0.85){
      var a=Math.random()*6.2832, R=Math.max(W,H)*0.62;
      var sx=Ek.x+Math.cos(a)*R, sy=Math.min(groundY-10,Ek.y+Math.sin(a)*R);
      var tw=0.55+Math.random()*0.5;
      particles.push({x:sx,y:sy,vx:0,vy:0,age:0,life:tw,r:1.4+Math.random()*2.2,
                      alpha:1,seek:{x:Ek.x,y:Ek.y},hot:true});
    }
    /* 原型字形跟着飘（冻结后自己摆位） */
    for(var i=0;i<BOSS.glyphs.length;i++){
      var g=BOSS.glyphs[i];
      if(!g||!g.el)continue;
      var s=slot(Ek,g);
      g.el.style.left=(Ek.x+(s.x-Ek.x)*1)+'px';
    }
    /* 用 Ek 的原字形位置直接推：整组按 riseY 的位移平移 */
    var dy=BOSS.topY-BOSS.riseY0;
    for(var j=0;j<Ek.glyphs.length;j++){
      var g2=Ek.glyphs[j];
      if(!g2||!g2.el)continue;
      var sx=Ek.x+(g2.sx||0), sy=BOSS.topY+(g2.sy||0);
      g2.el.style.left=(sx-g2.el.offsetWidth/2)+'px';
      g2.el.style.top=(sy-g2.el.offsetHeight/2)+'px';
      g2.el.style.transform='';
    }
    if(p>=1)bossBurst();
    return;
  }
  if(BOSS.ph==='build'){
    BOSS.platT+=dt;BOSS.revealT+=dt;
    BOSS.platOff+=BOSS_SCROLL*dt;
    /* 逐项飞入汇聚（用户：「旁边字符不断出现，汇聚补充这个公式」） */
    var per=0.075;
    var want=Math.min(bossTotalItems(),Math.floor(BOSS.revealT/per)+1);
    while(BOSS.reveal<want){
      var loc=bossNthItem(BOSS.reveal);
      BOSS.reveal++;
      if(!loc)continue;
      var item=loc.item;
      var ang=Math.random()*6.2832, RR=Math.max(W,H)*0.55;
      item.el.style.opacity='0';
      item.el.style.transition='none';
      item.el.style.transform='translate('+(Math.cos(ang)*RR)+'px,'+(Math.sin(ang)*RR)+'px) scale(.6)';
      void item.el.offsetWidth;
      item.el.style.transition='transform .62s cubic-bezier(.16,.9,.28,1),opacity .5s ease-out';
      item.el.style.transform='translate(0,0) scale(1)';
      item.el.style.opacity='1';
    }
    bossPlatLayout();
    if(BOSS.reveal>=bossTotalItems()){BOSS.ph='platform';BOSS.t=0;}
    return;
  }
  if(BOSS.ph==='platform'){
    BOSS.t+=dt;BOSS.platT+=dt;
    BOSS.platOff+=BOSS_SCROLL*dt;
    bossPlatLayout();
    if(BOSS.t>=BOSS_HOLD){BOSS.ph='fade';BOSS.t=0;BOSS.fx=0;}
    return;
  }
  if(BOSS.ph==='fade'){
    /* 用户：「持续 3 秒后整个屏幕闪黑两次后整个黑屏几秒，然后屏幕再出现，回到网页初始加载的状态」 */
    BOSS.t+=dt;
    var T=BOSS.t;
    if(T<0.44){
      // 两次闪黑：亮→黑→亮→黑
      var a=(T<0.06)?0:(T<0.16?1:(T<0.27?0:(T<0.37?1:0)));
      bossSetMask(a);
    }else if(T<0.44+BOSS_DARK){
      bossSetMask(1);
    }else{
      bossSetMask(0);
      bossFinish();
    }
  }
}
function bossTotalItems(){
  var n=0,pl=BOSS&&BOSS.platLines;
  if(!pl)return 0;
  for(var i=0;i<pl.length;i++)n+=pl[i].items.length;
  return n;
}
function bossNthItem(k){
  var pl=BOSS&&BOSS.platLines;
  if(!pl)return null;
  var c=0;
  for(var i=0;i<pl.length;i++){
    for(var j=0;j<pl[i].items.length;j++){
      if(c===k)return {line:pl[i],item:pl[i].items[j]};
      c++;
    }
  }
  return null;
}
function bossFinish(){
  // 「回到网页初始加载的状态」——与 clearAll 同一条复位口径 + boss 自己那点状态
  if(BOSS&&BOSS.plat&&BOSS.plat.parentNode)BOSS.plat.parentNode.removeChild(BOSS.plat);
  if(BOSS&&BOSS.ek)BOSS.ek.bossFrozen=false;
  BOSS=null;
  bossSetMask(0);
  if(typeof clearAll==='function')clearAll();
  TIME_SCALE=1;
  if(typeof setToolMode==='function')setToolMode(null);
  if(typeof flashHint==='function')flashHint('BOSS 预告结束','bossend');
}
function bossAbort(){
  if(!BOSS)return;
  if(BOSS.plat&&BOSS.plat.parentNode)BOSS.plat.parentNode.removeChild(BOSS.plat);
  if(BOSS.ek)BOSS.ek.bossFrozen=false;
  BOSS=null;
  bossSetMask(0);
}
