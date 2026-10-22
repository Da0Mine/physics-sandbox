# -*- coding: utf-8 -*-
"""_diag_r104u.py —— 决定性实验：E1/F1 那个 1.2~1.8px 的残差到底是什么、散布多大。

背景（本轮）：
  E1/F1 原来判「逐帧 d 的最大值 ≤ 2.5」。同**一份未变异产品**连跑 3 次读到 1.217/1.757/1.217；
  而两个**纯渲染**变异（M2 绳虚影垂度归零、M6 drawHinge 的 bothAnc 门拿掉）竟让这个「物理量」
  冲到 ≥2.5 ⇒ 假红。渲染路径不可能改物理，所以问题在读数。
  改成「只取指针静止 ≥2 帧的稳态样本」之后，稳态 max 仍是 1.217（不是 0）——说明这个量
  **不是**指针跳变的瞬态，而是**稳态**的：两块 80×80 的板共用「销所在的那条边」，
  产品自己的 collideBodies 每子步把它们顶开一点点，销钉再拉回来 ⇒ 残差。

本实验要回答两件事：
  Q1 这个稳态残差在同一次会话内重复 8 次的散布有多大？（决定「阈值能不能定在 1.0/2.5」）
  Q2 它对**机器负载**敏感吗？（开一个 busy-loop 抢 CPU，再看散布）
  Q3 若把夹具改成「两板只在销点处相切、完全不重叠」，残差是否塌到 ~0？
     （若是 ⇒ 说明 1.2px 确实是接触解算的产物，夹具本身可以做得更干净）
     用 __Dfix2/__Ffix2 两个**旁路夹具**测，不改产品、也不动正式夹具。

用法： D:/python3.12.1/python.exe _diag_r104u.py [基线html名]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("R104u 夹具残差散布  基线 = %s" % HTML)

REPS = int(os.environ.get("REPS", "8"))
LOAD = os.environ.get("LOAD", "0") == "1"

TOOLS = r"""()=>{
  window.__GDEF=(typeof GRAV!=='undefined')?GRAV:2600;
  window.__mkbox=function(x,y,h){
    return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],{shape:'poly',closed:true});
  };
  window.__grav=function(on){
    if(typeof GRAV!=='undefined'){GRAV=on?window.__GDEF:0;}
    if(MW&&MW.engine)MW.engine.gravity.y=(on?window.__GDEF:0)/1000;
    return on?window.__GDEF:0;};
  window.__fix=function(B,on){
    // ★必须与 _probe_r104.py 逐字相同：裸写 B.mb.isStatic 不等价于 Matter.Body.setStatic
    //   —— 实测（本 diag 第一版）A 会被产品自己的「拖装配体」逻辑整块搬走（A 从 240 跑到 458），
    //   于是两块板**一起平移**、d 恒 0，看着像「完美约束」其实是夹具没钉住。
    B.fixed=!!on;
    if(B.mb&&MW){Matter.Body.setStatic(B.mb,!!on);Matter.Sleeping.set(B.mb,false);}
    return !!on;};
  window.__d=function(S){return Math.hypot(S.e1.x-S.e0.x,S.e1.y-S.e0.y);};
  window.__PT=null;
  try{document.addEventListener('pointermove',function(e){
    window.__PT=[e.clientX,e.clientY];},true);}catch(_e){}
  // ★稳态采样：连续静止 >=2 帧才算稳态（与 _probe_r104.py 的修订⑩同一口径）
  window.__watch=function(){
    var tok={};window.__TOK=tok;
    window.__W=[];window.__Won=true;
    window.__PTprev=null;window.__still=0;
    function tick(){
      if(!window.__Won||window.__TOK!==tok)return;
      var B=window.__B,S=window.__S;
      if(B&&S){
        var mv=0;
        if(window.__PT){
          if(!window.__PTprev)mv=1;
          else if(Math.abs(window.__PT[0]-window.__PTprev[0])>0.3||
                  Math.abs(window.__PT[1]-window.__PTprev[1])>0.3)mv=1;
          window.__PTprev=[window.__PT[0],window.__PT[1]];
        }
        if(mv)window.__still=0;else window.__still=(window.__still||0)+1;
        window.__W.push([+window.__d(S).toFixed(4),(window.__still>=2)?1:0]);
      }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);return 1;};
  window.__unwatch=function(){window.__Won=false;return window.__W.length;};
  window.__stat=function(){
    var W=window.__W||[],mx=-1e9,pmx=-1e9,np=0;
    var hist={};
    for(var i=0;i<W.length;i++){
      var d=W[i][0];
      if(i<2)continue;
      if(d>mx)mx=d;
      if(W[i][1]){np++;if(d>pmx)pmx=d;
        var k=d.toFixed(2);hist[k]=(hist[k]||0)+1;}
    }
    return {n:W.length,npark:np,peak:(mx>-1e8)?+mx.toFixed(4):null,
            park:(pmx>-1e8)?+pmx.toFixed(4):null,hist:hist,
            bx:+window.__B.x.toFixed(2),by:+window.__B.y.toFixed(2),
            bth:+(window.__B.th||0).toFixed(3),
            ax:+window.__A.x.toFixed(2),ay:+window.__A.y.toFixed(2),
            grabbed:(grab&&grab.kind)?grab.kind:'none'};};
  // ---- 正式夹具（与探针逐字相同）----
  window.__Dfix=function(){
    clearAll();ensureMatter();window.__grav(false);
    var A=window.__mkbox(240,300,40),B=window.__mkbox(320,300,40);
    window.__fix(A,true);
    var S=makeHinge(280,300);
    S.e0={x:280,y:300};S.e1={x:280,y:300};
    S.anc[0]={B:A};springAnchorOffset(S,0);
    S.anc[1]={B:B};springAnchorOffset(S,1);
    springSyncEnds(S);
    window.__A=A;window.__B=B;window.__S=S;window.__watch();
    return {d:+window.__d(S).toFixed(2),grabPt:[+(B.x+(B.hw||40)).toFixed(1),B.y]};};
  window.__Ffix=function(){
    clearAll();ensureMatter();window.__grav(false);
    var A=window.__mkbox(360,300,40),B=window.__mkbox(440,300,40);
    var H=makeHinge(400,300);
    H.e0={x:400,y:300};H.e1={x:400,y:300};
    H.anc[0]={B:A};springAnchorOffset(H,0);
    H.anc[1]={B:B};springAnchorOffset(H,1);
    springSyncEnds(H);
    window.__A=A;window.__B=B;window.__S=H;window.__watch();
    return {grabPt:[+(A.x-(A.hw||40)).toFixed(1),A.y]};};
  // ---- 旁路夹具：只在销点**相切**，板体完全不重叠（A 在销的左上方，B 在右下方）----
  window.__Dfix2=function(){
    clearAll();ensureMatter();window.__grav(false);
    var A=window.__mkbox(240,260,40);          // x 200..280, y 220..300（销=右下角）
    var B=window.__mkbox(320,340,40);          // x 280..360, y 300..380（销=左上角）
    window.__fix(A,true);
    var S=makeHinge(280,300);
    S.e0={x:280,y:300};S.e1={x:280,y:300};
    S.anc[0]={B:A};springAnchorOffset(S,0);
    S.anc[1]={B:B};springAnchorOffset(S,1);
    springSyncEnds(S);
    window.__A=A;window.__B=B;window.__S=S;window.__watch();
    return {d:+window.__d(S).toFixed(2),grabPt:[+(B.x+(B.hw||40)).toFixed(1),
            +(B.y+(B.hh||40)).toFixed(1)]};};
  window.__Ffix2=function(){
    clearAll();ensureMatter();window.__grav(false);
    var A=window.__mkbox(360,260,40);          // 销=右下角 (400,300)
    var B=window.__mkbox(440,340,40);          // 销=左上角 (400,300)
    var H=makeHinge(400,300);
    H.e0={x:400,y:300};H.e1={x:400,y:300};
    H.anc[0]={B:A};springAnchorOffset(H,0);
    H.anc[1]={B:B};springAnchorOffset(H,1);
    springSyncEnds(H);
    window.__A=A;window.__B=B;window.__S=H;window.__watch();
    return {grabPt:[+(A.x-(A.hw||40)).toFixed(1),+(A.y-(A.hh||40)).toFixed(1)]};};
  // ★负载发生器：抢 CPU（放在**另一个 rAF**里，不阻塞渲染，只制造调度压力）
  window.__load=function(ms){
    window.__LON=true;var t0=performance.now();
    function spin(){
      if(!window.__LON)return;
      var s=0;for(var i=0;i<40000;i++)s+=Math.sqrt(i);
      if(performance.now()-t0<ms)requestAnimationFrame(spin);
      else window.__LON=false;
    }
    requestAnimationFrame(spin);return 1;};
  window.__unload=function(){window.__LON=false;return 1;};
  return 'diag';}"""

ALIVE = "(ms)=>{var t0=MW.engine.timing.timestamp;var p=performance.now();" \
        "return new Promise(function(r){var id=setInterval(function(){" \
        "if(MW.engine.timing.timestamp>t0){clearInterval(id);r(true);}" \
        "else if(performance.now()-p>ms){clearInterval(id);r(false);}},40);});}"


def drag(pg, x0, y0, dx, dy=0.0, steps=12, hold=90, settle=120):
    pg.mouse.move(x0, y0)
    pg.wait_for_timeout(70)
    pg.mouse.down()
    pg.wait_for_timeout(40)
    for i in range(1, steps + 1):
        t = i / float(steps)
        pg.mouse.move(x0 + dx * t, y0 + dy * t)
        pg.wait_for_timeout(hold)
    pg.wait_for_timeout(settle)
    pg.mouse.up()
    pg.wait_for_timeout(150)


def main():
    with Suite(viewport=(1400, 900), html=HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)

        for tag, fx, dx, dy in (("E  共享边(正式)", "__Dfix", 360.0, 0.0),
                                ("F  共享边(正式)", "__Ffix", 260.0, 0.0),
                                ("E2 点相切(旁路)", "__Dfix2", 360.0, 0.0),
                                ("F2 点相切(旁路)", "__Ffix2", 260.0, 0.0)):
            print("\n---- %s ----" % tag)
            peaks, parks = [], []
            for k in range(REPS):
                if LOAD:
                    pg.evaluate("(ms)=>window.__load(ms)", 4000)
                st = pg.evaluate("()=>window.%s()" % fx)
                assert pg.evaluate(ALIVE, 1500), "模拟没在跑"
                pg.wait_for_timeout(150)
                drag(pg, st["grabPt"][0], st["grabPt"][1], dx, dy)
                r = pg.evaluate("()=>{window.__unwatch();return window.__stat();}")
                peaks.append(r["peak"])
                parks.append(r["park"])
                print("   第 %d 次: 稳态 max=%-9s 峰值=%-9s (样本 %d, 稳态 %d) "
                      "B=(%s,%s th=%s) A=(%s,%s) grab=%s\n            稳态 d 直方图: %s"
                      % (k + 1, r["park"], r["peak"], r["n"], r["npark"],
                         r["bx"], r["by"], r["bth"], r["ax"], r["ay"], r["grabbed"],
                         sorted(r["hist"].items(), key=lambda kv: -kv[1])[:6]))
                pg.evaluate("()=>window.__unload()")
            pk = sorted(p for p in parks if p is not None)
            print("   → 稳态 max 散布: min=%s max=%s 中位=%s   （全部：%s）"
                  % (pk[0], pk[-1], pk[len(pk) // 2], ",".join(str(v) for v in pk)))
            if LOAD:
                print("   ★本轮带负载（__load 抢 CPU）")
        print("\n  pageerror: %s" % (s.pageerrors[:4] if s.pageerrors else "无"))


if __name__ == "__main__":
    main()
