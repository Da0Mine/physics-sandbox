# -*- coding: utf-8 -*-
"""诊断（不入册）：**真回放**用户第三批录屏 `rec_2026-10-15-09-15-11.json` 的原始事件流。

纪律（`MEMORY.md` §四①）：录屏判据以**「真回放」**算数。`_verify_r143h2.py` 用的是
「照抄 init + 合成大拖动」——是**代理**，不是用户的真实动作。本脚本补上这一步：
  ① 从录屏的 `init.bs` **逐字**重建场景（墙 707,263.5 + 圆 587.01,390.76 r32.25 +
     地面 620.75,436.5 + 杆 647.01,331.63 a=−0.7782 len170，杆 `anc=[墙,圆]`，`ox/oy` 取录屏值）；
  ② 按录屏 `events` 的时间戳 1:1 重放 `down/move/up`（真鼠标）；
  ③ 每帧记 **杆两端 ↔ 锚点** 的分离量、球的位置、杆的转角。

输出：拖动段（有 btn=0 按住的区间）的**最大分离量**与**球的位移**。
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

REC = sys.argv[1] if len(sys.argv) > 1 else r"D:\111临时文件\rec_2026-10-15-09-15-11.json"

FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  PHYS_MODE='uni';
  function rect(cx,cy,hw,hh){
    return mkBoundary([[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]],
                      {shape:'poly',closed:true});
  }
  function circ(cx,cy,R,n){
    var a=[];n=n||32;
    for(var i=0;i<n;i++){var t=i*2*Math.PI/n;a.push([cx+R*Math.cos(t),cy+R*Math.sin(t)]);}
    return mkBoundary(a,{shape:'circle',closed:true});
  }
  /* —— 逐字照抄 rec_2026-10-15-09-15-11.json 的 init.bs —— */
  var WALL=rect(707,263.5,130,9);
  if(!WALL)return {err:'wall'};
  WALL.th=Math.PI; try{Matter.Body.setAngle(WALL.mb,Math.PI);}catch(e){}
  WALL.fixed=true; try{Matter.Body.setStatic(WALL.mb,true);}catch(e){}
  var GND=rect(620.75,436.5,128.25,9);
  if(GND){GND.fixed=true; try{Matter.Body.setStatic(GND.mb,true);}catch(e){}}
  var BALL=circ(587.01,390.76,32.25,32);
  if(!BALL)return {err:'ball'};
  BALL.wshape='circle'; BALL.rad=32.25;
  var T=makeRod(647.01,331.63,0,0);
  if(!T)return {err:'rod'};
  T.len=170;
  try{Matter.Body.setAngle(T.mb,-0.7782);}catch(e){}
  T.th=-0.7782;
  /* ★`anc` 偏移逐字照抄录屏：`ox:[0,0]` / `oy:[-9,0]` ⇒ **anc[0].oy = −9、anc[1].oy = 0**
     （第一版写成 anc[0].oy=0 / anc[1].oy=−9，位置差 9px 就足以让 `rodSyncAnchors` 把球整段搬走）。 */
  T.anc[0]={B:WALL,ox:0,oy:-9,_noRot:false};
  T.anc[1]={B:BALL,ox:0,oy:0,_noRot:false};
  if(typeof rodSyncAnchors==='function')rodSyncAnchors(T,1/240);
  window.__WALL=WALL;window.__BALL=BALL;window.__T=T;
  if(typeof refreshAllPairs==='function')refreshAllPairs();

  /* ★★采样点必须是**真正渲染的那一刻**：rAF 里读到的球还停在指针处（拖动期的权威摆放
     在 frame() 内部、渲染之前才把它钳回约束上）⇒ 帧间读会读出 21px 的**假间隙**。
     这正是「判据要量产品真正用来画的那个量」那条纪律的第二次应用。 */
  window.__SMP=[];
  function endW(I,i){
    /* ★与产品 `rodEndWorld` 同款：`s=(i?-1:1)` —— 索引 0 取 **+u** 那一侧。 */
    var hl=(I.len||170)/2,c=Math.cos(I.th||0),s=Math.sin(I.th||0);
    var sg=(i?-1:1);
    return {x:I.x+c*hl*sg, y:I.y+s*hl*sg};
  }
  function record(){
    try{
      var sep=[];
      for(var i=0;i<2;i++){
        var a=T.anc[i];
        if(!a||!a.B){sep.push(-1);continue;}
        var e=endW(T,i),p=springAnchoredWorld(T,i);
        sep.push((e&&p)?+Math.hypot(e.x-p.x,e.y-p.y).toFixed(3):-1);
      }
      window.__SMP.push({sep:sep, ball:[+BALL.x.toFixed(1),+BALL.y.toFixed(1)],
                         rod:[+T.x.toFixed(1),+T.y.toFixed(1),+(T.th||0).toFixed(4)],
                         anc:[!!T.anc[0],!!T.anc[1]], grab:String((window.grab&&grab.kind)||''),
                         who:((window.grab&&grab.obj===BALL)?'BALL'
                              :((window.grab&&grab.obj===T)?'ROD':'other'))});
    }catch(e){}
  }
  if(typeof render==='function'){
    var _or=render;
    window.render=function(){ record(); return _or(); };
    window.__SMP_AT='render';
  }else{
    window.__SMP_AT='raf';
    (function loop(){ record(); requestAnimationFrame(loop); })();
  }
  /* —— 给拖动期的约束钳位打点（只读产品，不改行为）—— */
  window.__CDC=[];
  if(typeof conDragConstrain==='function'){
    var _oc=conDragConstrain;
    window.conDragConstrain=function(B){
      var r=null,e=null;
      try{r=_oc(B);}catch(err){e=String(err&&err.message||err);}
      try{
        /* ★用**产品自己的口径**在钳位出口量一次：两个锚点的真实距离 d
           （`springAnchoredWorld`），以及杆端↔锚点的分离量。 */
        var _p=springAnchoredWorld(T,1), _q=springAnchoredWorld(T,0);
        var _d=(_p&&_q)?Math.hypot(_p.x-_q.x,_p.y-_q.y):null;
        window.__CDC.push({who:(B===BALL?'BALL':(B===T?'ROD':'other')),
          res:!!r, err:e, d:_d?+_d.toFixed(2):null,
          sep:function(){
            try{
              var hl=(T.len||170)/2,c=Math.cos(T.th||0),s=Math.sin(T.th||0);
              var e0={x:T.x+c*hl,y:T.y+s*hl}, e1={x:T.x-c*hl,y:T.y-s*hl};
              var a0=springAnchoredWorld(T,0), a1=springAnchoredWorld(T,1);
              return [+Math.hypot(e0.x-a0.x,e0.y-a0.y).toFixed(2),
                      +Math.hypot(e1.x-a1.x,e1.y-a1.y).toFixed(2)];
            }catch(_){return null;}
          }()});
      }catch(_){}
      return r;
    };
  }
  /* 诊断开关：把链式放松打桩（只影响本探针，不动产品）—— 用来判定它是不是元凶 */
  if(window.__STUB_CHAIN&&typeof rodDragPinChain==='function')window.rodDragPinChain=function(){return false;};
  /* —— 杆的锚点同步：进出口处球在哪、锚距多少 —— */
  window.__RSA=[];
  if(typeof rodSyncAnchors==='function'){
    var _rsa=rodSyncAnchors;
    window.rodSyncAnchors=function(B,dt){
      var a1=null,b1=null,r=null;
      try{var p1=springAnchoredWorld(B,1),q1=springAnchoredWorld(B,0);
        a1=(p1&&q1)?+Math.hypot(p1.x-q1.x,p1.y-q1.y).toFixed(2):null;}catch(_){}
      try{r=_rsa(B,dt);}catch(err){}
      try{var p2=springAnchoredWorld(B,1),q2=springAnchoredWorld(B,0);
        b1=(p2&&q2)?+Math.hypot(p2.x-q2.x,p2.y-q2.y).toFixed(2):null;}catch(_){}
      try{window.__RSA.push({dIn:a1,dOut:b1,ballX:+BALL.x.toFixed(1),
        isT:(B===window.__T)});}catch(_){}
      return r;
    };
  }
  /* 铁砧判定打点：墙到底算不算「铁砧」 */
  window.__ANV={wall:null,wallFix:null,wallStatic:null,rodL:null,len:null};
  try{
    window.__ANV.wall=(typeof hostIsAnvil==='function')?hostIsAnvil(WALL):'n/a';
    window.__ANV.wallFix=!!WALL.fixed;
    window.__ANV.wallStatic=!!(WALL.mb&&WALL.mb.isStatic);
    window.__ANV.rodL=T._rodL; window.__ANV.len=T.len;
  }catch(e){}
  return {ok:true,len:T.len,anv:window.__ANV};
}"""


def main():
    d = json.load(io.open(REC, encoding="utf-8"))
    ev = d["events"]
    print("录屏 %s  events=%d  frames=%d" % (os.path.basename(REC), len(ev), len(d["frames"])))
    with Suite(html="index.html", viewport=(1432, 751)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        if os.environ.get("STUB_CHAIN"):
            pg.evaluate("()=>{window.__STUB_CHAIN=1;}")
        print("场景:", pg.evaluate(FIX))
        pg.wait_for_timeout(150)
        pg.evaluate("()=>{window.__SMP=[];}")

        down = False
        t0 = None
        import time as _t
        for e in ev:
            ty, t = e.get("ty"), e.get("t", 0) / 1000.0
            if ty == "start":
                continue
            if t0 is None:
                t0 = _t.time() + t
            dt = t0 + t - _t.time()
            if dt > 0:
                _t.sleep(dt)
            x, y = e.get("x"), e.get("y")
            if x is None:
                continue
            try:
                if ty == "move":
                    pg.mouse.move(x, y)
                elif ty == "down":
                    pg.mouse.move(x, y)
                    pg.mouse.down(); down = True
                elif ty == "up":
                    pg.mouse.up(); down = False
            except Exception as ex:
                print("  事件异常(已捕获):", ty, ex)
        if down:
            pg.mouse.up()
        pg.wait_for_timeout(400)
        smp = pg.evaluate("()=>window.__SMP")
        w = [r for r in smp if r["sep"][0] >= 0 and r["sep"][1] >= 0]
        s0 = max(r["sep"][0] for r in w)
        s1 = max(r["sep"][1] for r in w)
        print("样本 %d 帧" % len(w))
        from collections import Counter
        print("抓取对象分布:", Counter(r["who"] for r in w))
        cdc = pg.evaluate("()=>window.__CDC")
        print("conDragConstrain 调用 %d 次；对象分布 %s；有返回值的 %d"
              % (len(cdc), Counter(c["who"] for c in cdc), sum(1 for c in cdc if c["res"])))
        errs = [c for c in cdc if c["err"]]
        if errs: print("  异常:", errs[:2])
        dd = [c["d"] for c in cdc if c["d"] is not None]
        if dd:
            print("  【钳位出口】锚距 d：min=%.2f max=%.2f（杆长 170）" % (min(dd), max(dd)))
            off = [abs(v-170.0) for v in dd]
            print("    |d-170| > 1px 的次数 = %d / %d" % (sum(1 for v in off if v > 1.0), len(off)))
        rsa = pg.evaluate("()=>window.__RSA")
        rod = [c for c in rsa if c["isT"]]
        print("rodSyncAnchors 调用 %d 次（其中杆 %d 次）" % (len(rsa), len(rod)))
        if rod:
            print("  杆同步：入口 d 范围 %.1f~%.1f；出口 d 范围 %.1f~%.1f"
                  % (min(x["dIn"] for x in rod), max(x["dIn"] for x in rod),
                     min(x["dOut"] for x in rod), max(x["dOut"] for x in rod)))
            bad=[x for x in rod if x["dOut"] is not None and abs(x["dOut"]-170)>1]
            print("  出口 |d-170|>1 的次数 = %d / %d" % (len(bad), len(rod)))
            if bad: print("  样本:", bad[:3])
        ss = [max(c["sep"]) for c in cdc if c.get("sep")]
        if ss:
            print("  【钳位出口】杆端↔锚点分离：max=%.2f（>1px 的次数 %d / %d）"
                  % (max(ss), sum(1 for v in ss if v > 1.0), len(ss)))
        print("杆端0（→墙）最大分离 = %.2f px；杆端1（→球）最大分离 = %.2f px" % (s0, s1))
        print("球位置 首=%s 末=%s" % (w[0]["ball"], w[-1]["ball"]))
        print("杆中心 首=%s 末=%s ； 末态 anc=%s" % (w[0]["rod"], w[-1]["rod"], w[-1]["anc"]))
        import statistics as st
        sp=[max(r["sep"]) for r in w]
        print("渲染时刻分离量：>1px %d 帧 / >5px %d / >10px %d / >15px %d  （共 %d）"
              % (sum(1 for v in sp if v>1), sum(1 for v in sp if v>5),
                 sum(1 for v in sp if v>10), sum(1 for v in sp if v>15), len(sp)))
        print("  中位数 %.2f  均值 %.2f" % (st.median(sp), sum(sp)/len(sp)))
        worst = sorted(w, key=lambda r: -max(r["sep"]))[:5]
        print("最差 5 帧:")
        for r in worst:
            print("   sep=%s ball=%s rod=%s grab=%s" % (r["sep"], r["ball"], r["rod"], r["grab"]))
        pg.screenshot(path="_diag_r143i_replay_end.png")


if __name__ == "__main__":
    main()
