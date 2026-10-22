# -*- coding: utf-8 -*-
"""_mk_boss_tune.py —— 生成 **BOSS 独立调参页** `boss_tune.html`。

用户（2026-10-02 晚）：「你给我新建一个网页，专门用来调试这个 boss 的参数，等我调好了再到主网页应用，
这个测试网页打开就直接是那个 boss 和参数调节面板」。

做法 = **产品文件的一份副本**（保证行为与主网页逐位一致）+ 三处注入：
  ① 把两个晃动频率从字面量提成变量 `BOSS_FX` / `BOSS_FY`（主网页里是 0.41 / 1.05），
     这样调参页能实时拖动频率；主网页**不动**。
  ② 页面加载完自动造一个 ½mv² 并**直接跳到 build 相位**（跳过 rise/shake），
     于是打开就是「BOSS + 面板」，不用再放三次光速 v。
  ③ 注入一个可拖动/可折叠的调参面板，暴露下面这些常量，改完点「复制参数」拿到回填片段。

调参页 = 一次性工具，**不入回归、不改主网页**；定稿后由用户决定回填哪些值。
"""
import io
import os
import sys

SRC = "index.html"
DST = "boss_tune.html"

# 面板要暴露的参数：[(显示名, 变量名, min, max, step, 说明)]
PANEL = [
    ("左右振幅", "BOSS_AMPX", 0, 200, 1, "px（整块共同；必须 < BOSS_PAD_X）"),
    ("左右频率", "BOSS_FX", 0.05, 3.0, 0.01, "越大晃得越快"),
    ("上下振幅", "BOSS_AMP", 0, 120, 1, "px（逐行）"),
    ("上下频率", "BOSS_FY", 0.05, 3.0, 0.01, "越大抖得越快"),
    ("行距", "BOSS_LH", 40, 200, 1, "px（三行之间的竖向间距）"),
    ("基准字宽", "BOSS_WT", 80, 320, 1, "每项目标墨迹宽，超出按比例缩字号"),
    ("基准字号", "BOSS_FS", 20, 72, 1, "px（与 CSS .bossterm 一致）"),
    ("停留时长", "BOSS_HOLD", 1, 20, 0.5, "s（式子出来后停留多久）"),
    ("补全时长", "BOSS_BUILD_SEC", 0.5, 8, 0.1, "s（逐字显现用多久）"),
    ("左右外扩", "BOSS_PAD_X", 20, 300, 1, "px（行盒两侧外扩，须 > 左右振幅）"),
]

PANEL_CSS = """
/* ==== BOSS 调参页专用 ==== */
#btune{position:fixed;left:12px;top:12px;z-index:400;width:308px;
  background:rgba(255,255,255,.86);backdrop-filter:blur(6px);
  border:1px solid rgba(38,34,28,.22);border-radius:14px;
  box-shadow:0 10px 30px rgba(0,0,0,.14);color:#26221C;
  font:13px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;
  padding:10px 12px 11px;user-select:none}
#btune h4{margin:0 0 7px;font-size:13px;font-weight:600;display:flex;align-items:center;gap:8px}
#btune h4 b{font-weight:600}
#btune h4 span{margin-left:auto;font-size:11px;color:#7a736a;cursor:pointer;text-decoration:underline}
#btune .rw{display:grid;grid-template-columns:62px 1fr 54px;gap:7px;align-items:center;margin:3px 0}
#btune .rw label{color:#3a352c}
#btune .rw input[type=range]{width:100%}
#btune .rw input[type=number]{width:100%;padding:2px 4px;border:1px solid rgba(38,34,28,.22);
  border-radius:7px;background:rgba(255,255,255,.7);color:#26221C;font:12px/1.3 inherit;text-align:right}
#btune .hint{color:#7a736a;font-size:10.5px;margin:2px 0 0 69px}
#btune .btns{display:flex;gap:6px;margin-top:9px;flex-wrap:wrap}
#btune button{border:1px solid rgba(38,34,28,.24);background:rgba(255,255,255,.75);
  color:#26221C;border-radius:9px;padding:4px 9px;font:12px inherit;cursor:pointer}
#btune button:hover{background:#fff}
#btune pre{margin:7px 0 0;max-height:132px;overflow:auto;background:rgba(38,34,28,.06);
  border-radius:8px;padding:6px 7px;font:11px/1.4 ui-monospace,Consolas,monospace;
  white-space:pre-wrap;word-break:break-all;display:none}
#btune.min .body{display:none}
#btune.min{width:auto}
#btune.min h4{margin:0}
"""

PANEL_JS2 = r"""
/* R132-10f: fragments fly to exact slot -> char lights on arrival */
(function(){
  var FRAGS=[], G=2600, started=false, ph2="idle", SHOCKS=[];
  var asmQ=[], asmActive=[], asmT=0, INTV=0.012, DUR=1.5;
  var css=document.createElement("style");
  css.textContent=".bossfrag{position:fixed;z-index:39;pointer-events:none;left:0;top:0;transform:translate(-50%,-50%) rotate(var(--r,0deg));opacity:1;white-space:nowrap;font-family:Georgia,Times New Roman,serif;color:#26221C;text-shadow:0 1px 0 rgba(255,255,255,.25)}"
    +".bossshock{position:fixed;z-index:38;pointer-events:none;border-radius:50%;left:0;top:0;transform:translate(-50%,-50%);border:3px solid rgba(0,0,0,.7);box-shadow:0 0 20px rgba(0,0,0,.25),inset 0 0 10px rgba(0,0,0,.12)}"
    +".boss-notrans .bcharg{transition:none!important}";
  document.head.appendChild(css);
  function measure(){
    document.body.classList.add("boss-notrans");
    for(var i=0;i<BOSS.chars.length;i++){var ce=BOSS.chars[i];
      if(ce.classList.contains("on"))continue;
      ce.style.setProperty("--dx","0px");ce.style.setProperty("--dy","0px");}
    void document.body.offsetWidth;
    var slots=[];
    for(i=0;i<BOSS.chars.length;i++){
      if(BOSS.chars[i].classList.contains("on")){slots.push(null);continue;}
      var r=BOSS.chars[i].getBoundingClientRect();
      slots.push({x:r.left+r.width/2,y:r.top+r.height/2,fs:getComputedStyle(BOSS.chars[i]).fontSize});}
    return slots;
  }
  function startShrapnel(){
    var slots=measure(),i,cx=W/2,cy=BOSS.y||BOSS.y1||(H*0.25);
    var gy=(typeof groundY!=="undefined"?groundY:600);
    for(i=0;i<slots.length;i++){
      var ce=BOSS.chars[i];
      if(ce.classList.contains("on")||!slots[i]){FRAGS.push({ce:ce,hasFrag:false});continue;}
      if(Math.random()>=0.28){FRAGS.push({ce:ce,hasFrag:false});continue;}
      var _u=Math.max(1e-10,Math.random()),_v=Math.random();
      var _z=Math.sqrt(-2*Math.log(_u))*Math.cos(2*Math.PI*_v);
      var tx=cx+_z*380; if(tx<20)tx=20; if(tx>W-20)tx=W-20;
      var ty=gy-8-Math.random()*26;
      var el=document.createElement("div");el.className="bossfrag";
      el.textContent=(ce.textContent||"");el.style.fontSize=slots[i].fs;
      el.style.setProperty("--r","0deg");document.body.appendChild(el);
      FRAGS.push({el:el,ce:ce,x:cx,y:cy,vx:(tx-cx)*(0.95+Math.random()*0.15)/0.78,
        vy:-(240+Math.random()*200),rot:0,vr:(Math.random()*2-1)*460,
        bounces:0,settled:false,tx:tx,ty:ty,
        sr:(Math.random()<0.5?-1:1)*(18+Math.random()*57),hasFrag:true});
    }
    BOSS.__fragT=0;
    startShockwave(cx,cy);
  }
  function startShockwave(cx,cy){
    var rings=[{dur:0.45,maxR:240,op:0.85,bw:4,delay:0},
      {dur:0.75,maxR:420,op:0.55,bw:3,delay:0.06},
      {dur:1.05,maxR:600,op:0.30,bw:2,delay:0.14}];
    for(var i=0;i<rings.length;i++){var c=rings[i];
      var el=document.createElement("div");el.className="bossshock";
      el.style.left=cx+"px";el.style.top=cy+"px";
      el.style.width="0px";el.style.height="0px";el.style.opacity=0;
      document.body.appendChild(el);
      SHOCKS.push({el:el,t:0,dur:c.dur,maxR:c.maxR,op:c.op,bw:c.bw,delay:c.delay});}
  }
  function stepShockwave(dt){
    for(var i=SHOCKS.length-1;i>=0;i--){var s=SHOCKS[i];
      s.t+=dt; if(s.t<s.delay)continue;
      var p=Math.min(1,(s.t-s.delay)/s.dur);
      var e=1-Math.pow(1-p,3);
      var r=s.maxR*e,d=r*2;
      s.el.style.width=d.toFixed(1)+"px";s.el.style.height=d.toFixed(1)+"px";
      s.el.style.opacity=((1-p)*s.op).toFixed(3);
      s.el.style.borderWidth=(s.bw*(1-p*0.6)).toFixed(2)+"px";
      if(p>=1){if(s.el.parentNode)s.el.parentNode.removeChild(s.el);SHOCKS.splice(i,1);}}
  }
  function stepShrapnel(dt){
    var T=1.8;BOSS.__fragT+=dt;
    stepShockwave(dt);
    for(var i=0;i<FRAGS.length;i++){var f=FRAGS[i];
      if(!f.hasFrag||f.settled)continue;
      f.vy+=G*dt;f.x+=f.vx*dt;f.y+=f.vy*dt;f.rot+=f.vr*dt;
      var floor=f.ty-6;
      if(f.y>=floor){f.y=floor;
        if(f.bounces<2&&Math.abs(f.vy)>60){f.bounces++;f.vy=-f.vy*0.25;f.vx*=0.40;f.vr*=-0.2;}
        else{f.settled=true;f.x+=(f.tx-f.x)*0.45;f.y=f.ty;f.rot=f.sr;f.vx=0;f.vy=0;f.vr=0;}}
      f.el.style.left=f.x.toFixed(1)+"px";f.el.style.top=f.y.toFixed(1)+"px";
      f.el.style.setProperty("--r",f.rot.toFixed(1)+"deg");}
    if(BOSS.__fragT>=T){document.body.classList.remove("boss-notrans");buildAsmQueue();ph2="assemble";BOSS.ph="assemble";BOSS.t=0;}
  }
  function buildAsmQueue(){
    var gy=(typeof groundY!=="undefined"?groundY:600);
    for(var i=0;i<BOSS.chars.length;i++){
      var ce=BOSS.chars[i];
      if(ce.classList.contains("on"))continue;
      var frag=null;
      for(var j=0;j<FRAGS.length;j++)if(FRAGS[j].ce===ce&&FRAGS[j].hasFrag){frag=FRAGS[j];break;}
      if(frag){var _fx=frag.x,_fy=frag.y;
        if(!isFinite(_fx))_fx=cx; if(_fx<-400)_fx=-400; if(_fx>W+400)_fx=W+400;
        if(!isFinite(_fy))_fy=gy; if(_fy<0)_fy=0; if(_fy>H)_fy=H;
        asmQ.push({ce:ce,fromX:_fx,fromY:_fy,fromRot:frag.rot,fs:frag.el.style.fontSize,el:frag.el});}
      else{var fromLeft=Math.random()<0.5;
        asmQ.push({ce:ce,fromX:fromLeft?-(200+Math.random()*180):(W+200+Math.random()*180),
          fromY:gy-20-Math.random()*40,fromRot:0,fs:getComputedStyle(ce).fontSize,el:null});}
    }
    asmT=0;
  }
  function stepAssemble(dt){
    asmT+=dt;
    while(asmQ.length>0&&asmT>=INTV){
      asmT-=INTV;var item=asmQ.shift();
      var r=item.ce.getBoundingClientRect();var tx=r.left+r.width/2,ty=r.top+r.height/2;
      if(!isFinite(tx))tx=W/2; if(!isFinite(ty))ty=gy;
      var el=item.el;
      if(!el){el=document.createElement("div");el.className="bossfrag";
        el.textContent=(item.ce.textContent||"");el.style.fontSize=item.fs;
        el.style.setProperty("--r","0deg");document.body.appendChild(el);}
      el.style.left=item.fromX.toFixed(1)+"px";el.style.top=item.fromY.toFixed(1)+"px";
      el.style.setProperty("--r",item.fromRot.toFixed(1)+"deg");
      asmActive.push({el:el,ce:item.ce,fromX:item.fromX,fromY:item.fromY,
        fromRot:item.fromRot,tx:tx,ty:ty,t:0,dur:DUR});
    }
    for(var i=asmActive.length-1;i>=0;i--){
      var f=asmActive[i];f.t+=dt;
      var p=Math.min(1,f.t/f.dur);
      var e=p<0.5?2*p*p:1-Math.pow(-2*p+2,2)/2;
      var _nx=f.fromX+(f.tx-f.fromX)*e,_ny=f.fromY+(f.ty-f.fromY)*e;
      if(!isFinite(_nx))_nx=f.fromX; if(!isFinite(_ny))_ny=f.fromY;
      f.el.style.left=_nx.toFixed(1)+"px";f.el.style.top=_ny.toFixed(1)+"px";
      f.el.style.setProperty("--r",(f.fromRot*(1-e)).toFixed(1)+"deg");
      if(p>=1){f.ce.classList.add("on");
        if(f.el.parentNode)f.el.parentNode.removeChild(f.el);
        asmActive.splice(i,1);BOSS.reveal=(BOSS.reveal||0)+1;}
    }
    if(asmQ.length===0&&asmActive.length===0){
      BOSS.reveal=BOSS.chars.length;ph2="done";BOSS.ph="platform";BOSS.t=0;
      for(var k=0;k<FRAGS.length;k++)if(FRAGS[k].el&&FRAGS[k].el.parentNode)FRAGS[k].el.parentNode.removeChild(FRAGS[k].el);
      for(var m=0;m<SHOCKS.length;m++)if(SHOCKS[m].el&&SHOCKS[m].el.parentNode)SHOCKS[m].el.parentNode.removeChild(SHOCKS[m].el);
      FRAGS=[];asmActive=[];asmQ=[];SHOCKS=[];started=false;document.body.classList.remove("boss-notrans");}
    BOSS.platT+=dt;
    if(typeof bossPlatLayout==="function")bossPlatLayout();
  }
  function myStep(){
    if(typeof BOSS==="undefined"||!BOSS){
      for(var i=0;i<FRAGS.length;i++)if(FRAGS[i].el&&FRAGS[i].el.parentNode)FRAGS[i].el.parentNode.removeChild(FRAGS[i].el);
      for(var j=asmActive.length-1;j>=0;j--)if(asmActive[j].el.parentNode)asmActive[j].el.parentNode.removeChild(asmActive[j].el);
      for(var m=0;m<SHOCKS.length;m++)if(SHOCKS[m].el&&SHOCKS[m].el.parentNode)SHOCKS[m].el.parentNode.removeChild(SHOCKS[m].el);
      FRAGS=[];asmActive=[];asmQ=[];SHOCKS=[];started=false;ph2="idle";document.body.classList.remove("boss-notrans");return;}
    if(!started&&BOSS.ph==="shake"&&BOSS.chars&&BOSS.chars.length){
      started=true;startShrapnel();ph2="shrapnel";}
    if(ph2==="shrapnel"){BOSS.ph="shrapnel";stepShrapnel(1/60);}
    else if(ph2==="assemble"){BOSS.ph="assemble";stepAssemble(1/60);}
  }
  function loop(){requestAnimationFrame(loop);myStep();}
  loop();
  if(typeof window.__tick==="function"){
    var _tk=window.__tick;
    window.__tick=function(n,d){var r=_tk.apply(this,arguments);myStep();return r;};
  }
})();
"""

PANEL_JS = """
/* ==== BOSS 调参页：自动进 build 相位 + 悬浮调参面板 ==== */
(function(){
var P = __PANEL__;          /* [[显示名, 变量名, min, max, step, 说明], ...] */
function mk(tag,cls,txt){var e=document.createElement(tag);if(cls)e.className=cls;
  if(txt!=null)e.textContent=txt;return e;}
function build(){
  var box=mk('div');box.id='btune';
  var h=mk('h4');h.appendChild(mk('b',null,'BOSS 参数调试'));
  var tg=mk('span',null,'收起');h.appendChild(tg);box.appendChild(h);
  var body=mk('div','body');box.appendChild(body);
  var rows={};
  P.forEach(function(p){
    var rw=mk('div','rw');
    var lb=mk('label',null,p[0]);rw.appendChild(lb);
    var rg=document.createElement('input');rg.type='range';
    rg.min=p[2];rg.max=p[3];rg.step=p[4];rg.value=window[p[1]];
    var nb=document.createElement('input');nb.type='number';
    nb.min=p[2];nb.max=p[3];nb.step=p[4];nb.value=window[p[1]];
    function set(v){
      if(!isFinite(v))return; v=Math.max(p[2],Math.min(p[3],v));
      window[p[1]]=v; rg.value=v; nb.value=v;
      if(p[1]==='BOSS_AMPX'&&window.BOSS_PAD_X<=v){
        window.BOSS_PAD_X=v+34;                     // 防晃动露边（R132-9f 的原约束）
        if(rows['BOSS_PAD_X']){rows['BOSS_PAD_X'].rg.value=window.BOSS_PAD_X;
                               rows['BOSS_PAD_X'].nb.value=window.BOSS_PAD_X;}
      }
      out();
    }
    rows[p[1]]={rg:rg,nb:nb};            /* ★先登记（set() 里要回读 BOSS_PAD_X 那一行） */
    rg.addEventListener('input',function(){set(parseFloat(rg.value));});
    nb.addEventListener('change',function(){set(parseFloat(nb.value));});
    rw.appendChild(rg);rw.appendChild(nb);body.appendChild(rw);
    var hint=mk('div','hint',p[5]);body.appendChild(hint);
  });
  var btns=mk('div','btns');
  var bRe=mk('button',null,'重新生成式子');
  bRe.addEventListener('click',function(){ if(window.__btuneStart)window.__btuneStart(); });
  var bCp=mk('button',null,'复制参数');
  var bRs=mk('button',null,'恢复默认');
  btns.appendChild(bRe);btns.appendChild(bCp);btns.appendChild(bRs);body.appendChild(btns);
  var pre=mk('pre');body.appendChild(pre);
  tg.addEventListener('click',function(){
    box.classList.toggle('min');
    tg.textContent=box.classList.contains('min')?'展开':'收起';
  });
  bRs.addEventListener('click',function(){
    P.forEach(function(p){ rows[p[1]].rg.value=DEF[p[1]]; rows[p[1]].nb.value=DEF[p[1]];
      window[p[1]]=DEF[p[1]]; });
    if(window.__btuneStart)window.__btuneStart(); out();
  });
  function out(){
    var t='/* ↓↓ 回填到 index.html 的常量（BOSS_AMP/BOSS_AMPX 那一段） */\\n';
    P.forEach(function(p){ t+='var '+p[1]+'='+window[p[1]]+';'; });
    pre.textContent=t; return t;
  }
  bCp.addEventListener('click',function(){
    var t=out(); pre.style.display='block';
    try{navigator.clipboard.writeText(t);}catch(e){}
    bCp.textContent='已复制 ✓';
    setTimeout(function(){bCp.textContent='复制参数';},1200);
  });
  document.body.appendChild(box);
  window.__btuneOut=out;
  out();
  var DEF={'BOSS_AMPX':26,'BOSS_FX':0.41,'BOSS_AMP':15,'BOSS_FY':1.05,'BOSS_LH':98,
           'BOSS_WT':185,'BOSS_FS':48,'BOSS_HOLD':8,'BOSS_BUILD_SEC':2.2,'BOSS_PAD_X':60};
}
/* —— 自动造 ½mv² 并直接跳到 build 相位（跳过 rise/shake 的演出） —— */
window.__btuneStart=function(){
  try{
    if(typeof killBody==='function'){
      for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
    }
    var ps=null;
    for(var k=0;k<WHOLE_PRESETS.length;k++){var q=WHOLE_PRESETS[k];
      if(q.mem&&q.mem.length===3&&q.mem[0]===HALF&&q.mem[1]==='v'&&q.mem[2]==='v'){ps=q;break;}}
    if(!ps)return false;
    var Ek=spawnWhole(ps,700,260);
    ensureMatter();
    /* ★`bossStartRise` 直接写 `BOSS.ph` ⇒ 必须先按 `bossPlace` 的样子把 BOSS 建出来 */
    window.BOSS={n:3,ek:Ek,ph:'repel',t:0,live:1e9};
    bossStartRise(Ek,1/60);
    BOSS.live=1e9;              // 别让它超时自动撤场
    BOSS.t=99;                  // 下一帧直接跳到 build
    BOSS.shakeK=1;
    return true;
  }catch(e){ window.__btuneErr=(e&&e.message)||String(e); return false; }
};
function boot(){
  var tries=0;
  (function wait(){
    if(typeof bossStartRise==='function'&&typeof spawnWhole==='function'&&document.body){
      if(!document.getElementById('btune'))build();
      window.__btuneStart();
      return;
    }
    if(++tries<200)setTimeout(wait,50);
  })();
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',boot);
else boot();
})();
"""


def main():
    if not os.path.exists(SRC):
        print("!! 找不到 %s" % SRC)
        return 1
    s = io.open(SRC, encoding="utf-8", newline="").read()
    n = len(s)

    # ① 频率字面量 → 变量
    a1 = "  var dxAll=Math.sin(BOSS.platT*0.41)*ampX;"
    b1 = "  var dxAll=Math.sin(BOSS.platT*BOSS_FX)*ampX;"
    a2 = "    var dy=Math.sin(BOSS.platT*1.05+R.ph)*amp;"
    b2 = "    var dy=Math.sin(BOSS.platT*BOSS_FY+R.ph)*amp;"
    for a, b in ((a1, b1), (a2, b2)):
        if s.count(a) != 1:
            print("!! 频率锚点命中 %d 次：%r" % (s.count(a), a[:48]))
            return 1
        s = s.replace(a, b)

    # 声明两个频率变量（紧跟 BOSS_AMPX 之后）
    a3 = "var BOSS_PAD_X=60;"
    b3 = ("var BOSS_FX=0.41;            /* ★调参页专用：左右晃动频率（主网页里是字面量 0.41） */\n"
          "var BOSS_FY=1.05;            /* ★调参页专用：上下晃动频率（主网页里是字面量 1.05） */\n"
          "var BOSS_PAD_X=60;")
    if s.count(a3) != 1:
        print("!! BOSS_PAD_X 锚点命中 %d 次" % s.count(a3))
        return 1
    s = s.replace(a3, b3)

    # ② ③ 注入 CSS + 面板脚本
    s = s.replace("</style>", PANEL_CSS + "</style>", 1)
    lit = "[" + ",".join("[" + ",".join(('"%s"' % str(x).replace('"', '\\"')) for x in t) + "]"
                         for t in PANEL) + "]"
    js = PANEL_JS.replace("__PANEL__", lit) + PANEL_JS2
    i = s.rfind("</body>")
    if i < 0:
        print("!! 找不到 </body>")
        return 1
    s = s[:i] + "<script>" + js + "</script>\n" + s[i:]

    out = "\n".join(s.split("\n"))
    assert len(out) > 800000, "长度自检失败"
    io.open(DST, "w", encoding="utf-8", newline="\n").write(out)
    print("生成 %s：%d → %d 字符（+面板）" % (DST, n, len(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
