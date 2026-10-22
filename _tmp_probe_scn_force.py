# -*- coding: utf-8 -*-
"""探针：把 `springForceOn` 包起来，逐帧记下**真正施加的力**与它经过的每个缩放因子。

背景：周期实测 A=395ms / A2=395ms（噪声 1ms）vs **B=1988ms** ⇒ 读档后 k_eff 只剩约 **4%**
（弱 25 倍）。周期是相位无关量，所以这一定是真的。
本探针不猜，直接记录 `springForceOn(h,fx,fy,dt,px,py,ks)` 的实参 + 宿主侧
（kind / isStatic / mass / hw / hh / wFrict），以及 `springAccGain(ks)`、`springKEff(ks)`、
`springKShare(h)`、`GRAV` —— 逐项对两臂做差。

用法：`python _tmp_probe_scn_force.py [index.html]`
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

JS_INSTALL = r"""
()=>{
  if(window.__FI)return {already:1};
  window.__FI={n:0,rows:[]};
  var orig=springForceOn;
  window.springForceOn=function(h,fx,fy,dt,px,py,ks){
    var r=null;
    try{
      if(window.__FI.n<40){
        r={k:(h&&h.kind)||null,st:!!(h&&h.mb&&h.mb.isStatic),fix:!!(h&&h.fixed),
           mass:(h&&h.mass),hw:(h&&h.hw),hh:(h&&h.hh),
           wf:(h&&h.wFrict==null?null:+h.wFrict),
           fx:+fx.toFixed(2),fy:+fy.toFixed(2),ks:ks,
           keff:(typeof springKEff==='function')?springKEff(ks):null,
           share:(typeof springKShare==='function')?springKShare(h):null,
           gain:(typeof springAccGain==='function')?springAccGain(ks):null,
           grav:GRAV,axG:(typeof SPR_AX_G!=='undefined')?SPR_AX_G:null,
           ayG:(typeof SPR_AY_G!=='undefined')?SPR_AY_G:null,
           fmax:(typeof springFMax==='function')?springFMax(ks):null};
      }
      window.__FI.n++;
    }catch(e){}
    if(r)window.__FI.rows.push(r);
    return orig.apply(this,arguments);
  };
  return {ok:1};
}
"""

JS_BUILD = r"""
()=>{
  clearAll(); GRAV=2600;
  var GY=groundY,dy=GY-601;
  var pb=mkBoundary([[496-130,529-9+dy],[496+130,529-9+dy],
                     [496+130,529+9+dy],[496-130,529+9+dy]],{shape:'poly',closed:true});
  Matter.Body.setAngle(pb.mb,Math.PI/2);pb.th=Math.PI/2;
  pb.fixed=true;Matter.Body.setStatic(pb.mb,true);Matter.Sleeping.set(pb.mb,false);
  var cy=GY-22.25-2.325;
  var rb=mkBoundary([[649.5-34.5,cy-22.25],[649.5+34.5,cy-22.25],
                     [649.5+34.5,cy+22.25],[649.5-34.5,cy+22.25]],{shape:'rect',closed:true});
  rb.wFrict=0;if(typeof applyWFrict==='function')applyWFrict(rb);
  var sp=makeSpring(505,575.5+dy,615,575.5+dy);
  sp.anc[0]={B:pb};springAnchorOffset(sp,0);
  sp.anc[1]={B:rb};springAnchorOffset(sp,1);
  refreshSpringGeom(sp);
  window.__P=pb;window.__R=rb;window.__S=sp;
  return {ok:true};
}
"""

JS_SAVELOAD = r"""
()=>{
  var sv=scnSave('__probe_force');
  var r=scnLoadScene(sv.id);
  if(!r||!r.ok)return {err:'load-failed'};
  var pb=null,rb=null,sp=null,i;
  for(i=0;i<bodies.length;i++){var B=bodies[i];
    if(!B||B.dead)continue;
    if(B.kind==='S'&&B.ks!=null&&!sp)sp=B;
    else if(B.kind==='W'&&B.wshape==='rect'&&!rb)rb=B;
    else if(B.kind==='W'&&B.wshape==='poly'&&!pb)pb=B;}
  window.__P=pb;window.__R=rb;window.__S=sp;
  return {ok:true,anc:[sp.anc[0]?{k:sp.anc[0].B&&sp.anc[0].B.kind,ox:sp.anc[0].ox,oy:sp.anc[0].oy,noRot:!!sp.anc[0]._noRot}:null,
                       sp.anc[1]?{k:sp.anc[1].B&&sp.anc[1].B.kind,ox:sp.anc[1].ox,oy:sp.anc[1].oy,noRot:!!sp.anc[1]._noRot}:null],
          sp:{ks:sp.ks,len:sp.len,cur:+sp.cur.toFixed(1),dl:!!sp.dirLock,
              e0:[+sp.e0.x.toFixed(1),+sp.e0.y.toFixed(1)],e1:[+sp.e1.x.toFixed(1),+sp.e1.y.toFixed(1)]}};
}
"""

# 把块**按住不动**在某个体外位移上（拖拽期间 product 用位置驱动 ⇒ 力才是我们要读的）
JS_HOLD = r"""(dx)=>{
  var b=__R.mb;
  Matter.Sleeping.set(b,false);
  Matter.Body.setVelocity(b,{x:0,y:0});
  Matter.Body.setPosition(b,{x:649.5+dx,y:__R.y});
  __R.vx=0;__R.vy=0;
  return {x:+__R.x.toFixed(2),cur:+__S.cur.toFixed(2),
          e0:[+__S.e0.x.toFixed(1),+__S.e0.y.toFixed(1)],
          e1:[+__S.e1.x.toFixed(1),+__S.e1.y.toFixed(1)]};
}"""

JS_RESET = r"""()=>{window.__FI.n=0;window.__FI.rows.length=0;return true;}"""
JS_ROWS = r"""()=>window.__FI.rows"""

with Suite(viewport=(1500, 1000), html=HTML) as s:
    pg = s.page
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(s.url)
    pg.wait_for_function("typeof springForceOn === 'function'", timeout=30000)
    pg.wait_for_timeout(600)
    print("装钩子:", pg.evaluate(JS_INSTALL))

    res = {}
    for arm in ("A", "B"):
        print("\n=== 臂 %s ===" % arm)
        print("  建:", pg.evaluate(JS_BUILD))
        pg.wait_for_timeout(400)
        if arm == "B":
            print("  读档:", pg.evaluate(JS_SAVELOAD))
            pg.wait_for_timeout(600)
        # 按住不动 30px（同一形变），看**施加的力**
        print("  按住:", pg.evaluate(JS_HOLD, 30.0))
        pg.evaluate(JS_RESET)
        # 拖住不放：真鼠标按在块右缘、移到 +30px，保持 400ms
        rb = pg.evaluate("()=>({x:__R.x,y:__R.y})")
        gx = rb["x"] + 34.5
        pg.mouse.move(round(gx), round(rb["y"]))
        pg.wait_for_timeout(150)
        pg.mouse.down()
        for i in range(1, 11):
            pg.mouse.move(round(gx + 30 * i / 10.0), round(rb["y"]))
            pg.wait_for_timeout(20)
        pg.wait_for_timeout(400)
        rows = pg.evaluate(JS_ROWS)
        pg.mouse.up()
        pg.wait_for_timeout(300)
        print("  springForceOn 调用数（本窗口）:", pg.evaluate("()=>window.__FI.n"))
        res[arm] = rows
        for r in rows[:6]:
            print("   ", r)

    print()
    print("=" * 84)
    print("【两臂逐项对差】")
    if not res["A"] or not res["B"]:
        print("  ★有一臂没有采到 springForceOn 调用（A=%d B=%d）" % (len(res["A"]), len(res["B"])))
    else:
        a = res["A"][0]
        b = res["B"][0]
        for k in a:
            same = (a[k] == b[k])
            print("  %-6s A=%-18s B=%-18s %s" % (k, a[k], b[k], "" if same else "  <<< 不同"))
    print("pageerrors:", errs[:3])
