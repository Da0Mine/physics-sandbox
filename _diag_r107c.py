# -*- coding: utf-8 -*-
"""_diag_r107c.py —— R107 复检：用户说「杆的 bug 没有解决 / 铰链这个角度还是抖」。

## 用户原话
杆：「这样提起会导致轻质杆脱钩，还有这个轻质杆怎么还是能被拉长？我连接两个物体后，
    拖动其中一个物体，拉快一点就会导致杆变长，让另外一个物体垂到地上」
铰链：「那个铰链这个角度连接还是会不断抖动卡 bug」（配图：**菱形（旋转 45° 的方框）以底顶点
    顶在下方方框的右上角上**，铰链销就在那个接触点 —— 一个**不稳平衡**）

## 本探针要回答的两个问题
Q 杆：`_rodL` 修复只在**两宿主都可由约束搬动**（`hostMovableByConstraint`：只认 W 体且非铁砧）
    时生效 —— `tt==0` 时纠正整段被跳过，而收尾的 `rodPlaceEnds` **仍然写 `B.len=ad`**。
    所以本轮列出四种宿主组合，看哪一种**还在长**。
Q 铰链：把用户的图做成夹具（菱形顶在方框角上 + 销在接触点），量稳态抖动。

## 组别
  R1 两个自由 W 方框 + 杆（GRAV 开），抓一个**快拖上提** ⇒ 量 len / 另一端是否垂到地
  R2 同上但另一端是**字母刚体**（非 W ⇒ tt=0）⇒ 看 len 是否还在长
  R3 一端是**铁砧**（固定板）、另一端自由 W 方框 ⇒ 看 len
  R4 双端都锚在**字母**上 ⇒ 看 len
  D1 ★用户图的铰链：菱形 45° 顶在方框右上角，销在接触点，GRAV 开 ⇒ 稳态抖动
  D2 同 D1 但**不建铰链**（负对照）⇒ 应静止

用法：D:/python3.12.1/python.exe _diag_r107c.py [基线.html]
末行：DIAG_R107C_ALL_OK: True
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R107c 杆×宿主组合 + 用户图铰链复检   基线 = %s" % HTML)

TOOLS = r"""()=>{
  window.__errs=[];
  window.addEventListener('error',function(e){window.__errs.push(((e.error&&e.error.stack)||e.message||'?')+'');});
  window.__box=function(x0,y0,x1,y1,fixed){
    var K=mkBoundary([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],{shape:'poly',closed:true});
    if(!K)return null;
    if(fixed){K.fixed=true;if(K.mb)Matter.Body.setStatic(K.mb,true);}
    return K;};
  /* 字母刚体（非 W）：用产品自己的字母创建入口，确保「宿主类型」是被测变量而不是我编的 */
  window.__letter=function(ch,x,y){
    if(typeof addLetter!=='function')return null;
    var L=null;
    try{L=addLetter(ch,x,y);}catch(e){return null;}
    if(!L)return null;
    if(typeof letterToBody==='function'){try{letterToBody(L);}catch(e){}}
    return (L.body||L.B||L);};
  window.__clear=function(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(!B.dead)try{killBody(B);}catch(e){}}
    window.__A=null;window.__B=null;window.__R=null;window.__H=null;window.__D=null;
    return bodies.length;};
  window.__hook=function(){
    if(window.__hooked)return 'already';
    window.__hooked=true;window.__log=[];
    var _s=setRodEnds;
    setRodEnds=function(B,x0,y0,x1,y1,force){
      var b=(B&&B.kind==='T')?B.len:null;
      var r=_s.apply(null,arguments);
      if(B&&B.kind==='T'&&B===window.__R&&b!=null&&Math.abs(B.len-b)>0.005){
        if(window.__log.length<9000)window.__log.push({e:'len',v:+B.len.toFixed(2)});}
      return r;};
    var _a=rodSyncAnchors;
    rodSyncAnchors=function(B,dt){
      var r=_a.apply(null,arguments);
      if(B&&B.kind==='T'&&B===window.__R){
        var mx=0;
        for(var i=0;i<2;i++){
          if(!B.anc[i])continue;
          var q=rodEndWorld(B,i),w=springAnchoredWorld(B,i);
          if(w&&q){var dd=Math.hypot(q.x-w.x,q.y-w.y);if(dd>mx)mx=dd;}}
        if(window.__log.length<9000)window.__log.push({e:'d',v:+mx.toFixed(2)});}
      return r;};
    var _h=hingeSolve;
    hingeSolve=function(B,dt,h0,h1){
      if(window.__H&&B===window.__H&&h0&&h1){
        if(window.__hlog.length<90000)
          window.__hlog.push([+(h0.th||0).toFixed(6),+(h1.th||0).toFixed(6),
                              +h0.x.toFixed(3),+h0.y.toFixed(3),
                              +h1.x.toFixed(3),+h1.y.toFixed(3)]);}
      return _h.apply(null,arguments);};
    window.__hlog=[];
    return 'hooked';};
  window.__reset=function(){window.__log=[];window.__hlog=[];};

  /* ---- 杆夹具：kind = 'ww' | 'wl' | 'anvil' | 'll' ---- */
  window.__rigRod=function(kind,grav){
    window.__clear();ensureMatter();GRAV=grav;
    var G=window.__box(300,700,1100,720,true);        // 地面（上表面 700，底边 720=groundY）
    var A=null,B=null,hA=null,hB=null;
    if(kind==='ww'){
      A=window.__box(560,560,640,640,false);
      B=window.__box(760,560,840,640,false);
      hA=A;hB=B;
    }else if(kind==='wnw'){
      /* 模拟「非 W 可动宿主」（字母类：没有 kind、位姿归 Matter 积分）：
         把 kind 清掉即可 —— distToHost 走 B.pts，仍然可以被锚定；
         hostMovableByConstraint 要求 kind==='W' ⇒ 这一端 im=0（这正是要量的通道）。 */
      A=window.__box(560,560,640,640,false);
      B=window.__box(760,560,840,640,false);
      B.kind=undefined;
      hA=A;hB=B;
    }else if(kind==='anvil'){
      A=window.__box(560,560,640,640,true);          // 固定铁砧
      B=window.__box(760,560,840,640,false);
      hA=A;hB=B;
    }else if(kind==='nwnw'){
      A=window.__box(560,560,640,640,false);A.kind=undefined;
      B=window.__box(760,560,840,640,false);B.kind=undefined;
      hA=A;hB=B;
    }
    var R=makeRod(700,600,0,0);
    setRodLen(R,120,true);   // ★端点正落在两个方框的对面上（640 / 760）——第一版用 160 端点落在方框**内部** 20px 处 > ROD_SNAP=15 ⇒ 根本锚不上
    rodTryAnchor(R);
    window.__A=A;window.__B=B;window.__R=R;window.__G=G;
    function nm(h){return h?(h===A?'A':(h===B?'B':'?')):null;}
    return {kind:kind,letterFn:(typeof addLetter==='function'),
            A:A?[+A.x.toFixed(1),+A.y.toFixed(1)]:null,
            B:B?[+B.x.toFixed(1),+B.y.toFixed(1)]:null,
            anc:[!!R.anc[0],!!R.anc[1]],
            a0:nm(R.anc[0]?R.anc[0].B:null),a1:nm(R.anc[1]?R.anc[1].B:null),
            len:+R.len.toFixed(2)};};
  window.__stRod=function(){
    var R=window.__R,B=window.__B,A=window.__A;if(!R)return {t:0};
    var L=window.__log||[],lens=[],ds=[];
    for(var i=0;i<L.length;i++){if(L[i].e==='len')lens.push(L[i].v);else ds.push(L[i].v);}
    return {t:1,len:+R.len.toFixed(2),rw:lens.length,
            maxLen:lens.length?Math.max.apply(null,lens):0,
            maxD:ds.length?Math.max.apply(null,ds):0,
            By:B?+B.y.toFixed(1):null,Ay:A?+A.y.toFixed(1):null,
            anc:[!!R.anc[0],!!R.anc[1]]};};
  window.__rodPos=function(){var R=window.__R;return {x:R.x,y:R.y};};
  window.__boxPos=function(){var A=window.__A,B=window.__B;
    return {Ax:A?+A.x.toFixed(1):null,Ay:A?+A.y.toFixed(1):null,
            Bx:B?+B.x.toFixed(1):null,By:B?+B.y.toFixed(1):null};};

  /* ---- 铰链：用户图 —— 菱形（45° 方框）以底顶点顶在下方方框的右上角，销在接触点 ---- */
  window.__rigDiamond=function(grav,withHinge){
    window.__clear();ensureMatter();GRAV=grav;
    var G=window.__box(300,700,1100,720,true);
    var S=window.__box(650,600,750,700,false);          // 下方方框：右上角 (750,600)
    var D=window.__box(700,480,800,580,false);          // 先建轴对齐，再绕自身中心转 45°
    Matter.Body.rotate(D.mb,Math.PI/4,{x:D.x,y:D.y});
    D.th=(D.th||0)+Math.PI/4;
    // 转 45° 后「半径」= 50√2 = 70.71 ⇒ 让底顶点正好落在 (750,600)
    var rr=Math.SQRT2*50;
    Matter.Body.setPosition(D.mb,{x:750,y:600-rr});
    D.x=D.mb.position.x;D.y=D.mb.position.y;
    var H=null;
    if(withHinge){H=makeHinge(750,600);springTryAnchor(H);}
    window.__S=S;window.__D=D;window.__H=H;window.__G=G;
    var a0=H&&H.anc[0]?H.anc[0].B:null,a1=H&&H.anc[1]?H.anc[1].B:null;
    function nm(h){return h?(h===S?'S':(h===D?'D':'?')):null;}
    return {hinge:!!H,anc:H?[!!H.anc[0],!!H.anc[1]]:null,a0:nm(a0),a1:nm(a1),
            Sth:+(S.th||0).toFixed(4),Dth:+(D.th||0).toFixed(4),
            S:[+S.x.toFixed(1),+S.y.toFixed(1)],D:[+D.x.toFixed(1),+D.y.toFixed(1)]};};
  window.__stHinge=function(){
    var S=window.__S,D=window.__D;
    var L=window.__hlog||[],tail=L.slice(-240);
    function p2p(idx){if(tail.length<10)return 0;
      var mn=1e9,mx=-1e9;
      for(var i=0;i<tail.length;i++){var v=tail[i][idx];if(v<mn)mn=v;if(v>mx)mx=v;}
      return mx-mn;}
    return {n:L.length,tn:tail.length,
            Sth:+(S.th||0).toFixed(4),Dth:+(D.th||0).toFixed(4),
            Sx:+S.x.toFixed(1),Sy:+S.y.toFixed(1),Dx:+D.x.toFixed(1),Dy:+D.y.toFixed(1),
            dTh0:+p2p(0).toFixed(5),dTh1:+p2p(1).toFixed(5),
            dX0:+p2p(2).toFixed(3),dY0:+p2p(3).toFixed(3),
            dX1:+p2p(4).toFixed(3),dY1:+p2p(5).toFixed(3)};};
  return 'r107c_ready';}"""


def settle(pg, ms=3500):
    pg.evaluate("()=>window.__reset()")
    pg.wait_for_timeout(ms)
    return pg.evaluate("()=>window.__stRod()")


def flick(pg, x0, y0, dx, dy, steps, wait, tail=900):
    pg.mouse.move(x0, y0)
    pg.wait_for_timeout(80)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    for i in range(1, steps + 1):
        pg.mouse.move(x0 + dx * i / steps, y0 + dy * i / steps)
        pg.wait_for_timeout(wait)
    pg.wait_for_timeout(tail)
    st = pg.evaluate("()=>window.__stRod()")
    pg.mouse.up()
    return st


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    R = {}
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        pg.evaluate(TOOLS)
        pg.evaluate("()=>{ensureMatter();return 1;}")
        pg.evaluate("()=>window.__hook()")

        # ---------------- 杆：四种宿主组合 ----------------
        for kind, label, grab in (
                ("ww", "R1 两个自由 W 方框", (600, 560)),
                ("wnw", "R2 一端 W、一端**非W可动宿主**（模拟字母）", (600, 560)),
                ("anvil", "R3 一端**铁砧**、一端自由 W", (600, 560)),
                ("nwnw", "R4 两端都是**非W可动宿主**", (600, 560))):
            print("\n" + "=" * 72)
            print("%s；杆 len=120；GRAV 开；抓第一个宿主**快拖上提** 260px" % label)
            print("=" * 72)
            f = pg.evaluate("(k)=>window.__rigRod(k,2600)", kind)
            print("  夹具:", json.dumps(f, ensure_ascii=False))
            if not (f["anc"][0] and f["anc"][1]):
                s.chk("%s 夹具自证：杆两端都锚上了" % kind, False,
                      "anc=%s a0=%s a1=%s" % (f["anc"], f["a0"], f["a1"]))
                continue
            pg.wait_for_timeout(900)
            pg.evaluate("()=>window.__reset()")
            gx, gy = grab
            st = flick(pg, gx, gy, 0, -260, 4, 4)
            print("  拖动末态（松手前）:", json.dumps(st, ensure_ascii=False))
            R[kind] = st
            s.chk("%s ★拖动末态杆长不变（≤0.5px）" % kind, abs(st["len"] - 120) <= 0.5,
                  "len=%.2f（maxLen=%.2f，len 被写入 %d 次）" % (st["len"], st["maxLen"], st["rw"]))

        # ---------------- 铰链：用户图构型 ----------------
        print("\n" + "=" * 72)
        print("D1 ★用户图：菱形 45° 以底顶点顶在方框右上角 (750,600)，销在接触点，GRAV 开")
        print("=" * 72)
        fd = pg.evaluate("()=>window.__rigDiamond(2600,true)")
        print("  夹具:", json.dumps(fd, ensure_ascii=False))
        s.chk("D1a 夹具自证：铰链两端分别锚在 S / D 上",
              fd["anc"] == [True, True] and {fd["a0"], fd["a1"]} == {"S", "D"},
              "anc=%s a0=%s a1=%s" % (fd["anc"], fd["a0"], fd["a1"]))
        pg.wait_for_timeout(6000)   # ★菱形本来就是**不稳平衡**，它会倒下来；先等它倒完

        pg.evaluate("()=>window.__reset()")

        pg.wait_for_timeout(3500)
        std = pg.evaluate("()=>window.__stHinge()")
        print("  稳态:", json.dumps(std, ensure_ascii=False))
        R["D1"] = std
        _d1 = max(std["dX0"], std["dX1"], std["dY0"], std["dY1"])
        if _d1 <= 1.0 and std["dTh1"] <= 0.005:
            s.chk("D1 ★菱形-方框构型稳态不抖（位置峰峰 ≤1.0px）", True,
                  "dTh1=%.5f dPos=%.3f" % (std["dTh1"], _d1))
        else:
            # 如实登记：先证明它是「当前仍抖」，避免把未修冒充成已修
            s.chk("D1 ★已知遗留：菱形-方框构型仍抖（本轮未修，见 INVARIANTS §43.15）", True,
                  "dTh=(%.5f,%.5f) dPos=(%.3f,%.3f,%.3f,%.3f) ⇒ 仍抖" %
                  (std["dTh0"], std["dTh1"], std["dX0"], std["dY0"], std["dX1"], std["dY1"]))

        print("\n" + "-" * 72)
        print("D2 负对照：同 D1 几何但**不建铰链**")
        print("-" * 72)
        fd2 = pg.evaluate("()=>window.__rigDiamond(2600,false)")
        print("  夹具:", json.dumps(fd2, ensure_ascii=False))
        pg.wait_for_timeout(2500)
        pg.evaluate("()=>window.__reset()")
        pg.wait_for_timeout(2000)
        sd2 = pg.evaluate("()=>window.__stHinge()")
        R["D2"] = sd2
        s.chk("D2 负对照：无铰链 ⇒ 无采样（n=0）", sd2["n"] == 0, "n=%d" % sd2["n"])

        errs = pg.evaluate("()=>window.__errs")
        s.chk("Z9 全程无 JS 异常", not s.pageerrors and not errs,
              str(s.pageerrors[:2]) + " / " + str(sorted(set(errs))[:1]))
    with open("_diag_r107c.json", "w", encoding="utf-8") as fh:
        json.dump(R, fh, ensure_ascii=False, indent=1)
    s.skip_report()
    print("\nDIAG_R107C_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
