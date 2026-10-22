# -*- coding: utf-8 -*-
"""_diag_r105d.py —— R105-6（限位角 → 固定铰链开关）+ R105-1（铰链连两物体仍抖动/穿模）先量后改。

用户原话：
  ·「那个铰链连接两个物体后，还是不断抖动，而且还穿模了」
  ·「还有那个光滑铰链为什么参数里面有调节限位角的功能？我说的限位角是保证连接的两个物体
     不互相穿模而说的限位角，里面的参数应该是**固定铰链**，默认关闭，开启后角度被定死」

夹具：两块**画出来的方框**（W 体，闭合四边形 80×80）相邻摆在 (±50, 300)，销钉在两块之间
      —— 这正是用户截图里的构型（小框绕销转进大框）。铰链两端各自吸附到两块方框上。

量什么（都是产物）：
  A 组 R105-6：参数面板那一行是什么 / 默认值 / 真鼠标点一下开关之后——
               折角 |Δfold| 在「踢一脚」后的变化量（开启 = 刚接 ⇒ 角度不许动）。
  B 组 R105-1：开关**关闭**（默认、完全光滑）时，踢一脚让 B 绕销转起来，逐帧量
               ①两块方框的**穿透深度**（四边形 SAT，正数 = 真的互埋）
               ②B 的逐帧位移/转角（抖动）
               ③销→两心折角轨迹（看是不是在不收敛地来回摆）
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

TOOLS = r"""()=>{
  window.__GDEF=(typeof GRAV!=='undefined')?GRAV:2600;
  window.__grav=function(on){var v=on?window.__GDEF:0;
    try{GRAV=v;}catch(e){}
    if(MW&&MW.engine)MW.engine.gravity.y=v/1000;return v;};
  window.__wbox=function(x,y,h,fixed){
    var K=mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],{shape:'poly',closed:true});
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  window.__fix=function(B,on){B.fixed=!!on;
    if(B.mb&&MW)Matter.Body.setStatic(B.mb,!!on);return !!B.mb;};
  window.__clear=function(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(!B.dead)try{killBody(B);}catch(e){}}return bodies.length;};
  // 四边形 SAT 穿透深度（世界系；返回 >0 = 真的互埋，单位 px）
  function wpts(B){var c=Math.cos(B.th||0),s=Math.sin(B.th||0);
    return B.pts.map(function(p){return {x:B.x+p[0]*c-p[1]*s,y:B.y+p[0]*s+p[1]*c};});}
  function axes(P){var A=[];for(var i=0;i<P.length;i++){var a=P[i],b=P[(i+1)%P.length];
    var ex=b.x-a.x,ey=b.y-a.y,L=Math.hypot(ex,ey)||1;A.push({x:-ey/L,y:ex/L});}return A;}
  function proj(P,ax){var mn=1e9,mx=-1e9;for(var i=0;i<P.length;i++){var d=P[i].x*ax.x+P[i].y*ax.y;
    if(d<mn)mn=d;if(d>mx)mx=d;}return [mn,mx];}
  window.__sat=function(A,B){
    if(!A.pts||!B.pts)return -1;
    var PA=wpts(A),PB=wpts(B),ax=axes(PA).concat(axes(PB)),mn=1e9;
    for(var i=0;i<ax.length;i++){var a=proj(PA,ax[i]),b=proj(PB,ax[i]);
      var ov=Math.min(a[1],b[1])-Math.max(a[0],b[0]);
      if(ov<=0)return 0;                     // 分离轴 ⇒ 不重叠
      if(ov<mn)mn=ov;}
    return +mn.toFixed(3);};
  window.__fold=function(H){
    if(!H||!H.e0||!H.e1)return null;
    var h0=H.anc[0]&&H.anc[0].B,h1=H.anc[1]&&H.anc[1].B;
    if(!h0||!h1)return null;
    var px=(H.e0.x+H.e1.x)/2,py=(H.e0.y+H.e1.y)/2;
    return Math.atan2(h1.y-py,h1.x-px)-Math.atan2(h0.y-py,h0.x-px);};
  // 夹具：两块方框 + 中间一个铰链（两端各吸一块）
  window.__pair=function(){
    // ★几何必须让销**同时**在两者 SPR_PAD(15px) 内，否则 springTryAnchor 一个都不吸
    //   （第一版把销放在离两块各 30px 的中间 ⇒ anc=[null,null]，整组判据全白量）。
    //   两块相邻共边于 x=340：A 中心 300 / B 中心 380，销正好落在共边上。
    var A=window.__wbox(300,300,40,true);
    var B=window.__wbox(380,300,40,false);
    var H=makeHinge(340,300);
    window.__PA=A;window.__PB=B;window.__H=H;
    var r=springTryAnchor(H);
    return {mbA:!!A.mb,mbB:!!B.mb,statA:!!(A.mb&&A.mb.isStatic),
            anc:[H.anc[0]?(H.anc[0].B===A?'A':(H.anc[0].B===B?'B':'?')):null,
                 H.anc[1]?(H.anc[1].B===A?'A':(H.anc[1].B===B?'B':'?')):null],
            e0:[+H.e0.x.toFixed(1),+H.e0.y.toFixed(1)],e1:[+H.e1.x.toFixed(1),+H.e1.y.toFixed(1)],
            d:+Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y).toFixed(2)};
  };
  window.__kick=function(vx,vy){
    var B=window.__PB;if(!B.mb)return 0;
    Matter.Body.setVelocity(B.mb,{x:vx/60,y:(vy||0)/60});
    Matter.Sleeping.set(B.mb,false);return 1;};
  window.__watch=function(){
    window.__W=[];window.__Won=true;
    function tick(){
      if(!window.__Won)return;
      var A=window.__PA,B=window.__PB,H=window.__H;
      if(A&&B&&H){
        window.__W.push([+B.x.toFixed(2),+B.y.toFixed(2),+((B.th||0)).toFixed(4),
                         window.__sat(A,B),+(window.__fold(H)||0).toFixed(4),
                         A.x!=null?+((window.__d0!=null)?Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y):0).toFixed(2):0,
                         (B.dirLock?1:0)]);
      }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);return 1;};
  window.__unwatch=function(){window.__Won=false;return (window.__W||[]).length;};
  window.__wstat=function(){
    var W=window.__W||[],i,n=W.length;
    if(!n)return {n:0};
    var fold=W.map(function(r){return r[4];});
    var penMax=-1e9,penN=0,jmax=0,tmax=0,dx=0;
    for(i=1;i<n;i++){
      var m=Math.hypot(W[i][0]-W[i-1][0],W[i][1]-W[i-1][1]);
      if(m>jmax)jmax=m;
      var t=Math.abs(W[i][2]-W[i-1][2]);if(t>tmax)tmax=t;
    }
    for(i=0;i<n;i++){if(W[i][3]>penMax)penMax=W[i][3];if(W[i][3]>0.5)penN++;}
    var half=fold.slice(Math.floor(n/2));
    var fmin=1e9,fmax=-1e9;
    for(i=0;i<half.length;i++){if(half[i]<fmin)fmin=half[i];if(half[i]>fmax)fmax=half[i];}
    var d0=W[0][5],d1=W[n-1][5];
    return {n:n,penMax:penMax,penFrames:penN,
            jmax:+jmax.toFixed(3),thMax:+tmax.toFixed(4),
            foldFirst:+fold[0].toFixed(4),
            foldMin:+Math.min.apply(null,fold).toFixed(4),
            foldMax:+Math.max.apply(null,fold).toFixed(4),
            foldHalfSpread:+(fmax-fmin).toFixed(4),
            d0:d0,d1:d1,
            tail:W.slice(-4)};
  };
  // ★★2026-10-07 重建（见 A1 上方注释）：`__panel()` 从「只看第 0 行」改成「按**标签**找那一行」，
  //   并额外回报 ① 全部行的标签 ② 有没有「限位角」行 ③ 产品级 `paramDef(H)` ⇒ 判据不再依赖行数。
  window.__panel=function(){
    var rows=prows.querySelectorAll('.prow'),out=[],i,lab,btn;
    for(i=0;i<rows.length;i++){
      lab=rows[i].querySelector('.plab');btn=rows[i].querySelector('button');
      out.push({label:lab?lab.textContent:null,
                val:rows[i].querySelector('.prval')?rows[i].querySelector('.prval').textContent:null,
                btn:btn?btn.textContent:null,
                rect:btn?[Math.round(btn.getBoundingClientRect().x+btn.getBoundingClientRect().width/2),
                          Math.round(btn.getBoundingClientRect().y+btn.getBoundingClientRect().height/2)]:null});
    }
    function pick(rx){for(var k=0;k<out.length;k++){if(rx.test(out[k].label||''))return out[k];}return null;}
    var hf=pick(/固定铰链/),lim=[];
    for(i=0;i<out.length;i++){if(/限位角/.test(out[i].label||''))lim.push(out[i].label);}
    return {n:rows.length,labels:out.map(function(o){return o.label;}),
            label:hf?hf.label:null,val:hf?hf.val:null,btn:hf?hf.btn:null,rect:hf?hf.rect:null,
            limitLabels:lim,
            paramIds:(typeof paramDef==='function'&&window.__H)?paramDef(window.__H):null,
            param:(window.__H&&window.__H.param)?JSON.parse(JSON.stringify(window.__H.param)):null};};
  window.__pairs=function(){
    var A=window.__PA,B=window.__PB,out={A:{},B:{},pair:null,allPairs:[]};
    function info(b){return b?{group:b.collisionFilter.group,mask:b.collisionFilter.mask,
      cat:b.collisionFilter.category,isStatic:!!b.isStatic,isSleeping:!!b.isSleeping,
      nParts:b.parts.length,verts:b.parts.map(function(p){return p.vertices.length;}),
      w:+(b.bounds.max.x-b.bounds.min.x).toFixed(2),h:+(b.bounds.max.y-b.bounds.min.y).toFixed(2),
      x:+b.position.x.toFixed(2),y:+b.position.y.toFixed(2)}:null;}
    out.A=info(A.mb);out.B=info(B.mb);
    var pl=(MW&&MW.engine&&MW.engine.pairs)?MW.engine.pairs.list:[];
    out.nPairs=pl.length;
    for(var i=0;i<pl.length;i++){
      var p=pl[i];
      var a=p.bodyA,b=p.bodyB;
      var rec={active:!!p.isActive,sep:!!p.isSeparated,
        pen:p.collision?+p.collision.penetration.x.toFixed(3):null,
        penY:p.collision?+p.collision.penetration.y.toFixed(3):null,
        ab:(a===A.mb||a===B.mb)?1:0,bb:(b===A.mb||b===B.mb)?1:0,
        isAB:((a===A.mb&&b===B.mb)||(a===B.mb&&b===A.mb))};
      out.allPairs.push(rec);
      if(rec.isAB)out.pair=rec;
    }
    return out;};
  return 'r105d_ready';}"""


def main():
    # ★2026-10-07：支持基线 html 参数（`_probe_r105.py` 聚合器会透传 sys.argv[1:]）——
    #   否则变异体/历史快照上的判别力自证没法做（只能改真产品，太危险）。
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    s = Suite(html=html, viewport=(1400, 900))
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        print("TOOLS:", pg.evaluate(TOOLS))
        pg.evaluate("()=>{ensureMatter();return 1;}")

        info = pg.evaluate("()=>window.__pair()")
        print("  夹具:", json.dumps(info, ensure_ascii=False))
        s.chk("A0 夹具自证：两块方框都有 Matter 体，销两端都吸上了",
              info["mbA"] and info["mbB"] and info["anc"][0] and info["anc"][1],
              str(info))
        pg.wait_for_timeout(400)
        st0 = pg.evaluate("()=>{var A=window.__PA,B=window.__PB,H=window.__H;"
                          "return {d:+Math.hypot(H.e1.x-H.e0.x,H.e1.y-H.e0.y).toFixed(2),"
                          "sat:window.__sat(A,B),fold:window.__fold(H)};}")
        print("  安定后:", json.dumps(st0, ensure_ascii=False))

        # ================= B 组 R105-1：开关关闭（默认）时踢一脚 =================
        print("\n############ B 组 R105-1：默认（完全光滑）下踢一脚，量穿透与抖动 ############")
        pg.evaluate("()=>window.__watch()")
        pg.wait_for_timeout(200)
        pg.evaluate("()=>window.__kick(900,0)")
        pg.wait_for_timeout(2500)
        stB = pg.evaluate("()=>window.__wstat()")
        pg.evaluate("()=>window.__unwatch()")
        print("  B 组统计:", json.dumps(stB, ensure_ascii=False))
        pr = pg.evaluate("()=>window.__pairs()")
        print("  B 组 Matter 眼里的这一对:", json.dumps(pr, ensure_ascii=False))
        # ★决定性：直接问 Matter 自己的窄相，并连续采样配对是否稳定（区分「配对从没建」与「建了但被滤」）
        sat = pg.evaluate(r"""()=>{
          var A=window.__PA.mb,B=window.__PB.mb;
          var c=null;try{c=Matter.SAT.collides(A,B);}catch(e){c={err:String(e)};}
          return {collided:!!(c&&c.collided),
                  depth:(c&&c.depth!=null)?+c.depth.toFixed(3):null,
                  pen:(c&&c.penetration)?[+c.penetration.x.toFixed(2),+c.penetration.y.toFixed(2)]:null,
                  inWorldA:MW.engine.world.bodies.indexOf(A)>=0,
                  inWorldB:MW.engine.world.bodies.indexOf(B)>=0,
                  Aparent:A.parent&&A.parent.id,Bparent:B.parent&&B.parent.id,
                  sameParent:A.parent===B.parent,
                  nWorld:MW.engine.world.bodies.length,
                  enableSleeping:!!MW.engine.enableSleeping};}""")
        print("  Matter 自己的窄相:", json.dumps(sat, ensure_ascii=False))
        s.chk("B1 销钉没被拉开（d 仍 ≤3px）", stB["d1"] is not None and stB["d1"] <= 3.0,
              "d0=%.2f d1=%.2f" % (stB["d0"], stB["d1"]))
        s.chk("B2 ★两块方框的穿透深度 ≤1px（R105-1 判词：不许穿模）",
              stB["penMax"] <= 1.0, "最大穿透=%.3fpx，越界帧=%d/%d"
              % (stB["penMax"], stB["penFrames"], stB["n"]))
        s.chk("B3 ★末段仍稳定（摆动收敛，不是永久抖）：后半窗折角展布 ≤0.06rad",
              stB["foldHalfSpread"] <= 0.06,
              "后半窗折角展布=%.4frad" % stB["foldHalfSpread"])

        # ================= A 组 R105-6：面板行 + 真鼠标点开关 =================
        print("\n############ A 组 R105-6：「固定铰链」开关 ############")
                # ★openParams(B,d)：第二参是**字母**（paramDefForLetter 用），传 B 自己会被当成字母 ⇒
        #   ids 为空、面板根本不渲染（第一版就是这么拿到 n=0 的）。铰链走 paramDef ⇒ 传 null。
        pg.evaluate("()=>{openParams(window.__H,null);}")
        pg.wait_for_timeout(300)
        p0 = pg.evaluate("()=>window.__panel()")
        print("  面板:", json.dumps(p0, ensure_ascii=False))
        # ★★2026-10-07 重建（用户：「顺便检查一下其他尺子有无类似问题」—— 本套原先**恒红**）：
        #   旧判据写死 `p0["n"] == 1`（面板**只有一行**）。这个前提在 R105 之后就过期了 ——
        #   实测现在 `n == 2`（R105 之后面板合法地多了一行），而**用户的要求与"只有几行"无关**：
        #   他的原话是「里面的参数应该是**固定铰链**，默认关闭」+「**不再有**『限位角』这个可调角度」
        #   （产品 `paramDef` 里那条 `if(B.kind==='S'&&B.hinge){ids.push('hfix');return ids;}`
        #     就是这句话的实现）。
        #   ⇒ 判据改成**钉「哪几行」而不是钉行数**（纪律：钉「哪 N 条」而不是「有 N 条」）：
        #     ① 面板里**有**一行「固定铰链」、默认「关闭」、`param.hfix == 0`；
        #     ② 面板里**没有**任何「限位角」行（用户要求的那条负面契约，原来没人守）；
        #     ③ 产品级契约：铰链弹簧的 `paramDef` **恰好**是 `['hfix']`（不给用户多余的旋钮）。
        #   ★判别力自证（L071，2026-10-07 实测）：把产品 `hfix` 的 `def:0` 改成 `def:1`
        #     （副本突变体）⇒ 本条的 ① 立刻红；把「限位角」行加回去 ⇒ ② 红。两条都有牙。
        s.chk("A1 铰链参数行 = **有**「固定铰链」默认关闭、**没有**「限位角」、`paramDef` 恰好 ['hfix']",
              p0["label"] == "固定铰链" and p0["btn"] == "关闭"
              and (p0["param"] or {}).get("hfix", 0) == 0
              and not (p0["limitLabels"] or [])
              and list(p0["paramIds"] or []) == ["hfix"], str(p0))
        # 真鼠标点一下开关
        pg.mouse.click(p0["rect"][0], p0["rect"][1])
        pg.wait_for_timeout(300)
        p1 = pg.evaluate("()=>window.__panel()")
        print("  点一下之后:", json.dumps(p1, ensure_ascii=False))
        s.chk("A2 真鼠标点一下 ⇒ 开关开启（param.hfix=1）",
              (p1["param"] or {}).get("hfix") == 1 and p1["btn"] == "已开启", str(p1))
        # 开启后踢一脚：角度应被定死
        pg.evaluate("()=>window.__watch()")
        pg.wait_for_timeout(150)
        pg.evaluate("()=>window.__kick(900,0)")
        pg.wait_for_timeout(2000)
        stA = pg.evaluate("()=>window.__wstat()")
        pg.evaluate("()=>window.__unwatch()")
        print("  A 组统计（开关开启）:", json.dumps(stA, ensure_ascii=False))
        s.chk("A3 ★开启后折角被定死（后半窗展布 ≤0.01rad）",
              stA["foldHalfSpread"] <= 0.01,
              "折角展布=%.4frad（关闭时=%.4f）" % (stA["foldHalfSpread"], stB["foldHalfSpread"]))
        s.chk("A4 ★开启后确实「刚接」：折角最大偏离基准 ≤0.02rad",
              abs(stA["foldMax"] - stA["foldFirst"]) <= 0.02
              and abs(stA["foldMin"] - stA["foldFirst"]) <= 0.02,
              "基准=%.4f min=%.4f max=%.4f" % (stA["foldFirst"], stA["foldMin"], stA["foldMax"]))

        s.chk("Z9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

    print("\nDIAG_R105D_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
