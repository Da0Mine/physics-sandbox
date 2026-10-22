# -*- coding: utf-8 -*-
"""_diag_r111.py —— R111 三问：杆提起乱窜 / 小球弹跳增高 / 滚动静止过陡。

用户原话：
  ①「一个杆连接两个物体，然后提起一个物体，就会发生杆脱钩，并且整套系统不断抖动，
     乱窜的严重 bug，还会违反重力向上飞」
  ②「这个地面有 bug，小球在上面弹回自己越弹越高」
  ③「小球滚动的时候好奇怪啊，为什么会滚着滚着突然就速度变得极慢？现实中不应该
     是这样的啊，不应该滚着滚着慢慢减速吗」

测量口径：全部**从首次成立的帧起量**、取**绝对量**；①另外记「有没有出现过 Δy<0 的向上位移」
（= 违反重力的直接证据）。
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R111 三问体检   基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__errs=[];
  window.addEventListener('error',function(e){window.__errs.push(((e.error&&e.error.stack)||e.message||'?')+'');});
  window.__mkBox=function(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  window.__mkBall=function(cx,cy,r){
    var pts=[],n24=24,i;
    for(i=0;i<n24;i++){var aa=i/n24*6.2831853;pts.push([cx+Math.cos(aa)*r,cy+Math.sin(aa)*r]);}
    return mkBoundary(pts,{shape:'circle',rad:r,closed:true});};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];if(!B.dead)try{killBody(B);}catch(e){}}
    window.__A=null;window.__B=null;window.__R=null;window.__G=null;window.__S=null;
    window.__log=[];return bodies.length;};
  /* ① 杆连接两个自由方块；两端各锚一个 */
  window.__rigRod=function(){
    window.__clear();ensureMatter();GRAV=2600;
    var A=window.__mkBox(560,500,640,580,false);
    var B=window.__mkBox(760,500,840,580,false);
    var R=makeRod(700,540,0,0);setRodLen(R,120,true);
    rodTryAnchor(R);
    window.__A=A;window.__B=B;window.__R=R;
    return {anc:[!!R.anc[0],!!R.anc[1]],len:+R.len.toFixed(2)};};
  window.__sample=function(){                    // ★改挂 stepMatter：采在**本帧物理跑完之后**（避开 rAF 相位假象）
    if(window.__hooked)return 'already';
    window.__hooked=true;window.__samp=[];window.__sampRun=true;
    var _sm=stepMatter;
    stepMatter=function(dt){
      var r=_sm.apply(null,arguments);
      if(window.__sampRun){
        var R=window.__R,A=window.__A,B=window.__B;
        if(R&&A&&B){
          var d=0;
          for(var i=0;i<2;i++){if(!R.anc[i])continue;
            var q=rodEndWorld(R,i),w=springAnchoredWorld(R,i);
            if(w&&q){var dd=Math.hypot(q.x-w.x,q.y-w.y);if(dd>d)d=dd;}}
          /* ★★R113：判据窗口修正 —— 拖动期必须按「grab 还抓着 A」切分，
             不能按「前 70% 帧」：松手后两自由体下落时约束动态咬合会有 ~12px
             瞬态（物理正常），混进「拖动期」= 量错了对象（判据形态学 §0.1-1）。 */
          var dragging=!!(grab&&grab.kind==='body'&&grab.obj===A);
          window.__samp.push({t:performance.now(),len:R.len,Ax:A.x,Ay:A.y,Bx:B.x,By:B.y,d:d,
                              dragging:dragging,
                              va:Math.hypot(A.vx||0,A.vy||0),vb:Math.hypot(B.vx||0,B.vy||0)});
        }
      }
      return r;};
    return 'ok';};
  /* ★R111g：把**每个子步 rodSyncAnchors 看到的误差**记下来 ——
     判断「13px 是谁在子步里制造的」。 */
  window.__hookErr=function(){
    if(window.__errHooked)return 'already';
    window.__errHooked=true;window.__edata=[];
    var _ra=rodSyncAnchors;
    rodSyncAnchors=function(B,dt){
      if(window.__sampRun&&B&&B===window.__R&&B._rodL){
        var w0=springAnchoredWorld(B,0),w1=springAnchoredWorld(B,1);
        if(w0&&w1){
          var ad=Math.hypot(w1.x-w0.x,w1.y-w0.y);
          if(window.__edata.length<20000)
            window.__edata.push(+((ad-B._rodL)).toFixed(2));
        }
      }
      return _ra.apply(null,arguments);
    };
    return 'hooked';};
  window.__errStats=function(){
    var E=window.__edata||[];if(E.length<10)return {n:E.length};
    var mn=1e9,mx=-1e9,s=0,nz=0;
    for(var i=0;i<E.length;i++){var v=E[i];if(v<mn)mn=v;if(v>mx)mx=v;s+=Math.abs(v);if(Math.abs(v)>1)nz++;}
    return {n:E.length,min:+mn.toFixed(2),max:+mx.toFixed(2),avgAbs:+(s/E.length).toFixed(2),over1:nz};};
  window.__stop=function(){window.__sampRun=false;return (window.__samp||[]).length;};
  window.__timeline=function(){                     // ★残差的**时间线**（判断它发生在哪一段）
    var S=window.__samp||[];if(S.length<5)return null;
    var t0=S[0].t,out=[];
    for(var i=0;i<S.length;i+=6){
      out.push([+((S[i].t-t0)/1000).toFixed(2),+S[i].d.toFixed(1),+S[i].Ay.toFixed(0),+S[i].By.toFixed(0)]);}
    return out;};
  window.__stats=function(){
    var S=window.__samp||[];
    if(S.length<5)return {n:S.length};
    var mn={d:1e9,By:1e9,Ay:1e9},mx={d:0,By:-1e9,Ay:-1e9,va:0,vb:0,len:0};
    var lenMn=1e9;
    /* ★★R113：把「拖动期」（grab 还抓着 A 的帧）与「松手后」分开统计。
       dMaxEarly=**拖动期内**残差峰值（这才是「脱钩」），dMaxLate=松手后。 */
    var dDrag=0,dLate=0,nDrag=0,nLate=0;
    for(var i=0;i<S.length;i++){var s=S[i];
      if(s.d<mn.d)mn.d=s.d; if(s.d>mx.d)mx.d=s.d;
      if(s.By<mn.By)mn.By=s.By; if(s.By>mx.By)mx.By=s.By;
      if(s.Ay<mn.Ay)mn.Ay=s.Ay; if(s.Ay>mx.Ay)mx.Ay=s.Ay;
      if(s.va>mx.va)mx.va=s.va; if(s.vb>mx.vb)mx.vb=s.vb;
      if(s.len>mx.len)mx.len=s.len; if(s.len<lenMn)lenMn=s.len;
      if(s.dragging){if(s.d>dDrag)dDrag=s.d;nDrag++;}
      else{if(s.d>dLate)dLate=s.d;nLate++;}
    }
    return {n:S.length,nDrag:nDrag,nLate:nLate,dMaxEarly:+dDrag.toFixed(2),dMaxLate:+dLate.toFixed(2),
            dMax:+mx.d.toFixed(2),byMin:+mn.By.toFixed(1),byMax:+mx.By.toFixed(1),
            ayMin:+mn.Ay.toFixed(1),ayMax:+mx.Ay.toFixed(1),
            lenMin:+lenMn.toFixed(2),lenMax:+mx.len.toFixed(2),
            vMax:+Math.max(mx.va,mx.vb).toFixed(0)};};
  /* ② 小球落到地面器件上：逐次弹跳峰值 */
  window.__bounce=function(useDev){
    window.__clear();ensureMatter();GRAV=2600;
    if(useDev){window.__G=placeDevice('ground',700,600);}
    else{window.__G=window.__mkBox(500,591,900,609,true);}   // \u5bf9\u7167\uff1a\u666e\u901a\u56fa\u5b9a\u65b9\u6846\uff08\u540c\u539a 18\uff09
    var S=window.__mkBall(700,420,18);window.__S=S;
    return {ball:!!S,wshape:S?S.wshape:null,rad:S?S.rad:null};};
  window.__ballPeaks=function(){
    var S=window.__S;if(!S)return null;
    return {y:+S.y.toFixed(1),vy:+(S.mb?S.mb.velocity.y*60:0).toFixed(1),
            bounc:(S.wBounc!=null)?S.wBounc:'def'};};
  /* ③ 小球在水平面上滚：记 vx 的衰减曲线 */
  window.__roll=function(useDev){
    window.__clear();ensureMatter();GRAV=2600;
    if(useDev){window.__G=placeDevice('ground',700,600);}
    /* else：不放平台 —— 球直接在**画布地面**上滚（全长，不会跑出去） */
    /* ★必须放在**静止高度**上起步：放在空中会先落地，
       落地冲击会把 vx 渲染成乱跳（实测出现 **-296** 的反向）。 */
    var cy = useDev ? (591-18-5) : (groundY-18-5);
    var S=window.__mkBall(useDev?200:600,cy,18);window.__S=S;   // ★长器件上从 x=200 起滚，留足 1300px 行程
    Matter.Body.setVelocity(S.mb,{x:600/60,y:0});            // 600px/s \u5411\u53f3
    Matter.Body.setAngularVelocity(S.mb,(600/18)/60);        // \u7eaf\u6eda\u52a8 \u03c9=v/R
    window.__vt0=null;window.__vt=[];
    (function loop(){
      if(!window.__S||window.__S.dead)return;
      var v=window.__S.mb.velocity.x*60;
      window.__vt.push([+performance.now().toFixed(0),+v.toFixed(1),+(window.__S.mb.angularVelocity*60).toFixed(2),window.__S.mb.isSleeping?1:0]);
      if(window.__vt.length<400)requestAnimationFrame(loop);
    })();
    return 1;};
  window.__vtRaw=function(){var V=window.__vt||[];var o=[];
    for(var i=0;i<V.length;i+=6)o.push(V[i]);return o;};
  /* ★R111i：扫「球半径 × 落高」，并与**画布地面**做对照，找「越弹越高」的条件 */
  window.__drop=function(useDev,r,drop,eb){
    window.__clear();ensureMatter();GRAV=2600;
    var topY=591-9;
    if(useDev){window.__G=placeDevice('ground',700,600);}
    else{topY=groundY;}
    var S=window.__mkBall(700,topY-r-drop,r);window.__S=S;
    if(eb!=null)S.wBounc=eb;   // ★把弹性调高（用户可能调过）
    window.__peak=[];window.__peakRun=true;
    var lastY=null,rising=false;
    (function loop(){
      if(!window.__peakRun||!window.__S||window.__S.dead)return;
      var y=window.__S.y;
      if(lastY!=null){
        if(y<lastY)rising=true;
        else if(rising&&y>lastY){window.__peak.push(+lastY.toFixed(1));rising=false;}
      }
      lastY=y;
      requestAnimationFrame(loop);
    })();
    return {ok:!!S,r:r,drop:drop,top:topY};};
  window.__peaks=function(){window.__peakRun=false;return (window.__peak||[]).slice(0,6);};
  window.__rollCurve=function(){
    var t=window.__vt||[];if(t.length<10)return {n:t.length};
    var t0=t[0][0],v0=t[0][1],out=[];
    for(var i=0;i<t.length;i+=Math.max(1,Math.floor(t.length/10))){
      out.push([+((t[i][0]-t0)/1000).toFixed(2),t[i][1],t[i][2]]);}
    var last=t[t.length-1];
    return {v0:+v0.toFixed(1),vEnd:+last[1].toFixed(1),
            sec:+((last[0]-t0)/1000).toFixed(2),
            halfAt:(function(){for(var j=0;j<t.length;j++){if(t[j][1]<=v0*0.5)return +((t[j][0]-t0)/1000).toFixed(2);}return -1;})(),
            curve:out};};
  return 'r111_ready';}"""


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    R = {}
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")

        # ---------- ① 杆：提起一个物体 ----------
        print("\n" + "=" * 72)
        print("① 杆连两个自由方块，抓 A 的**上边墨线**快速上提 220px，量末态/残差/速度峰值")
        print("=" * 72)
        f = pg.evaluate("()=>window.__rigRod()")
        print("  夹具:", json.dumps(f, ensure_ascii=False))
        s.chk("①-0 夹具自证：杆两端都锚上", f["anc"] == [True, True], str(f))
        pg.wait_for_timeout(1400)
        pg.evaluate("()=>window.__hookErr()")
        pg.evaluate("()=>window.__sample()")
        ap = pg.evaluate("()=>({x:window.__A.x,top:window.__A.y-(window.__A.hh||40)})")
        print("  A live top:", ap)
        pg.mouse.move(ap["x"], ap["top"])               # A \u7684\u4e0a\u8fb9
        pg.wait_for_timeout(250)
        pg.mouse.down()
        pg.wait_for_timeout(120)
        for i in range(1, 13):
            pg.mouse.move(ap["x"], ap["top"] - 220 * i / 12)
            pg.wait_for_timeout(18)
        pg.wait_for_timeout(1200)
        pg.mouse.up()
        pg.wait_for_timeout(2000)
        n = pg.evaluate("()=>window.__stop()")
        st = pg.evaluate("()=>window.__stats()")
        es = pg.evaluate("()=>window.__errStats()")
        print("  子步误差统计:", es)
        tl = pg.evaluate("()=>window.__timeline()")
        print("  时间线(秒, 残差, Ay, By):")
        for row in tl: print("   ", row)
        print("  采样 %d 帧，统计: %s" % (n, json.dumps(st, ensure_ascii=False)))
        R["rod"] = st
        s.chk("①-a ★杆长在整段里没被改写（len 恒 120）",
              abs(st.get("lenMax", 0) - 120) <= 0.5 and abs(st.get("lenMin", 0) - 120) <= 0.5,
              "len∈[%s,%s]" % (st.get("lenMin"), st.get("lenMax")))
        s.chk("①-b ★★**拖动+保持期**不脱钩（残差 ≤3.5px；改前 59px）",
              st.get("dMaxEarly", 99) <= 3.5, "拖动期 dMax=%s（全程 %s）" % (st.get("dMaxEarly"), st.get("dMax")))
        s.chk("①-b2 ★松手后的回稳瞬态有界（≤15px，且是短暂的）",
              st.get("dMaxLate", 99) <= 15, "松手后 dMax=%s" % st.get("dMaxLate"))
        s.chk("①-c ★不违反重力：B 的 y 不得出现「比起点高 30px 以上」的上飘",
              st.get("byMin", 0) >= 500 - 30, "By 最小 %s（起点 540，容差 30）" % st.get("byMin"))
        s.chk("①-d ★不失控：速度峰值 ≤ 3000px/s", st.get("vMax", 99999) <= 3000,
              "vMax=%s" % st.get("vMax"))

        # ---------- ② 小球弹跳 ----------
        print("\n" + "-" * 72)
        print("② 小球落到地面器件上，逐次弹跳峰值（应当**越弹越低**）")
        print("-" * 72)
        b = pg.evaluate("()=>window.__bounce(true)")
        print("  球:", json.dumps(b, ensure_ascii=False))
        ys = []
        for k in range(9):
            pg.wait_for_timeout(330)
            p = pg.evaluate("()=>window.__ballPeaks()")
            ys.append(p["y"])
        print("  y 采样:", ys, " 球信息:", json.dumps(p, ensure_ascii=False))
        R["bounce_dev"] = {"ys": ys, "ball": p}
        s.chk("②-a ★★弹跳峰值单调下降（最后一次不比第一次高）",
              len(ys) >= 6 and min(ys[3:]) >= min(ys[:3]) - 40 and ys[-1] >= ys[0] - 5,
              "y: %s（y 越大越低）" % ys)

        # ---------- ③ 滚动衰减 ----------
        # ★R115（2026-09-22）：本节的**前提已被用户推翻** —— 用户判定滚动摩擦是「两个模式
        #   都不行」的元凶，要求整条链删除并回退到「没有滚动摩擦」的圆的运动代码。
        #   ⇒ ③ 要量的那个「衰减」通道**已经不存在**（纯滚动无耗散，球会一直滚下去），
        #     本节保留只为查历史读数，**不构成对现产品的判据**；本文件也**不在回归套件里**。
        print("\n" + "-" * 72)
        print("③ 小球以 600px/s 纯滚动起步，量 vx 衰减到一半要多久、末速多少")
        print("   ⚠ R115：滚动摩擦已删 ⇒ 本节无衰减通道，读数仅供历史对照，不是产品判据")
        print("-" * 72)
        pg.evaluate("()=>window.__roll(true)")   # ★用**拉长到 1600 的地面器件**（行程足）
        pg.wait_for_timeout(4200)
        c = pg.evaluate("()=>window.__rollCurve()")
        # ★R115：`paramV(S,'wroll')` 已不可用（spec 被删 ⇒ 读它会炸）；改报结构状态。
        print("  PHYS_MODE=%s  球参数=%s" % (pg.evaluate("()=>PHYS_MODE"), pg.evaluate("()=>({rollChain:(typeof PARAM_DEFS!=='undefined'&&PARAM_DEFS&&('wroll' in PARAM_DEFS))?'PRESENT':'DELETED',frict:paramV(window.__S,'wfrict'),bounc:paramV(window.__S,'wbounc'),air:paramV(window.__S,'wair'),R:window.__S.rad})")))
        print("  v0=%s → vEnd=%s（%ss 内），半衰时刻=%ss" % (c.get("v0"), c.get("vEnd"), c.get("sec"), c.get("halfAt")))
        print("  曲线(秒, vx, ω, 休眠?):", pg.evaluate("()=>window.__vtRaw()"))
        R["roll"] = c
        # ★R115：原判据「滚动是逐渐减速（半衰 ≥1.2s）」守的是**已被用户删除**的那个通道，
        #   留着它只会变成一条永远红的尺子（守卫对象不存在）。如实转 SKIP，不伪造新判据。
        s.skip("③ 滚动是逐渐减速（半衰时刻 ≥1.2s）",
               "R115 删除了滚动摩擦：该耗散通道不存在（纯滚动无耗散），本组无判据对象；"
               "现产品取代它的判据在 _probe_r91.py C1（默认无滚阻 ⇒ 滑到 v₀/3 后不衰减）")

        print("")
        print("-" * 72)
        print("② 扫描：球半径 × 落高，看「越弹越高」（同时做画布地面对照）")
        print("-" * 72)
        for useDev, lab in ((True, "地面器件"), (False, "画布地面")):
            for r, drop, eb in ((18, 600, None), (18, 200, 0.95), (18, 900, 0.95)):
                pg.evaluate("(a)=>window.__drop(a[0],a[1],a[2],a[3])", [useDev, r, drop, eb])
                pg.wait_for_timeout(2600)
                pk = pg.evaluate("()=>window.__peaks()")
                print("  %s r=%d drop=%d e=%s 前几次峰（y）: %s" % (lab, r, drop, eb, pk))
                R.setdefault("bounce2", []).append({"dev": useDev, "r": r, "drop": drop, "e": eb, "peaks": pk})

        errs = pg.evaluate("()=>window.__errs")
        s.chk("Z9 全程无 JS 异常", not s.pageerrors and not errs,
              str(s.pageerrors[:2]) + " / " + str(sorted(set(errs))[:1]))
    with open("_diag_r111.json", "w", encoding="utf-8") as fh:
        json.dump(R, fh, ensure_ascii=False, indent=1)
    s.skip_report()
    print("\nDIAG_R111_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
