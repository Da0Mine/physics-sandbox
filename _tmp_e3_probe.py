# -*- coding: utf-8 -*-
"""_tmp_e3_probe.py —— E③ 一次性侦察：单端锚定弹簧对宿主到底施了多少力？

跑法：python _tmp_e3_probe.py <html> [uni|high]
输出：三个臂的「宿主位移/末速」+ 单帧内 springForceOn 实际写入量 + springGuideForce 的 off。
用完即弃（_tmp_*）。
"""
import os
import sys
import json
from playwright.sync_api import sync_playwright

VW, VH = 1400, 900


def url_of(p):
    return "file:///" + os.path.abspath(p).replace("\\", "/")


# 造「自由方块 + 单端锚定弹簧」，返回一帧内的施力证据；随后给初速跑 60 帧看漂移。
SETUP = r"""(arg)=>{
  clearAll(); GRAV=arg.grav||0;
  if(typeof ensureMatter==='function')ensureMatter();
  PHYS_MODE=arg.mode;
  var o=shapeOutline('rect',370,260,430,320);
  var B=mkBoundary(o.pts,{shape:'rect',closed:true});
  if(!B||!B.mb)return {err:'no-block'};
  Matter.Sleeping.set(B.mb,false);
  B.mb.frictionAir=0; B.mb.friction=0; B.mb.restitution=0;
  /* drag=1 ⇒ 水平弹簧 + 水平导轨 + 「弹簧本体正被拖」——springRailFollow 单端分支在
     grab.obj===S 时**提前 return，不更新 Lk.mx/my** ⇒ 宿主一动，锚点就偏离导轨 ⇒ off>0
     ⇒ 这才是 springGuideForce 门控唯一可能露头的通道。 */
  var S=arg.drag?makeSpring(400,300,560,300):makeSpring(400,300,400,470);
  S.len=170;
  if(arg.dirlock){
    S.dirLock=arg.drag?{mx:400,my:300,ux:1,uy:0,auto:false}
                      :{mx:S.x,my:S.y,ux:0,uy:1,auto:false};
  }
  if(arg.anchored){ S.anc[0]={B:B}; springAnchorOffset(S,0); }
  S.anc[1]=null;
  refreshSpringGeom(S);
  if(arg.drag)grab={kind:'body',obj:S};
  window.__B=B; window.__S=S;
  /* ---- 单帧取证：stepSprings 之后、stepMatter 之前读宿主速度变化 ---- */
  var v0={x:B.mb.velocity.x,y:B.mb.velocity.y};
  var p0={x:B.mb.position.x,y:B.mb.position.y};
  var na=0; for(var k=0;k<2;k++){var a=S.anc[k]; if(a&&a.B&&!a.B.dead)na++;}
  var off0=null,off1=null;
  if(S.dirLock){
    for(var i=0;i<2;i++){
      var a2=S.anc[i]; if(!a2||!a2.B||a2.B.dead)continue;
      var p=springAnchoredWorld(S,i), e=(i===0)?S.e0:S.e1;
      var oo=Math.hypot(p.x-e.x,p.y-e.y);
      if(i===0)off0=+oo.toFixed(3); else off1=+oo.toFixed(3);
    }
  }
  stepSprings(1/60);
  var v1={x:B.mb.velocity.x,y:B.mb.velocity.y};
  var dpx=(B.mb.position.x-p0.x), dpy=(B.mb.position.y-p0.y);
  return {ok:true,mode:PHYS_MODE,na:na,dirlock:!!S.dirLock,
          e0:[+S.e0.x.toFixed(2),+S.e0.y.toFixed(2)],
          e1:[+S.e1.x.toFixed(2),+S.e1.y.toFixed(2)],
          rail:[+((S.dirLock&&S.dirLock.mx)||0).toFixed(2),+((S.dirLock&&S.dirLock.my)||0).toFixed(2)],
          off0:off0,off1:off1,
          v0:[+v0.x.toFixed(6),+v0.y.toFixed(6)],
          v1:[+v1.x.toFixed(6),+v1.y.toFixed(6)],
          dv:+Math.hypot(v1.x-v0.x,v1.y-v0.y).toFixed(6),
          dp:+Math.hypot(dpx,dpy).toFixed(6)};
}"""

# 给宿主一个初速（或让它自由落体），跑 60 帧，看速度/位置漂移 + 末态 off
RUN = r"""(arg)=>{
  var B=window.__B,S=window.__S;
  var vx=arg.vx||0, vy=arg.vy||0;
  Matter.Body.setVelocity(B.mb,{x:vx/60,y:vy/60});
  var x0=B.mb.position.x,y0=B.mb.position.y;
  var offMax=0;
  for(var s=0;s<60;s++){
    stepPhysics(1/60);stepMatter(1/60);stepSprings(1/60);collideBodies();
    if(S.dirLock){
      for(var i=0;i<2;i++){
        var a2=S.anc[i]; if(!a2||!a2.B||a2.B.dead)continue;
        var p=springAnchoredWorld(S,i), e=(i===0)?S.e0:S.e1;
        var oo=Math.hypot(p.x-e.x,p.y-e.y);
        if(oo>offMax)offMax=oo;
      }
    }
  }
  return {v:[+B.mb.velocity.x.toFixed(6),+B.mb.velocity.y.toFixed(6)],
          d:+Math.hypot(B.mb.position.x-x0,B.mb.position.y-y0).toFixed(3),
          sgnv:+Math.hypot(B.mb.velocity.x,B.mb.velocity.y).toFixed(6),
          offMax:+offMax.toFixed(3)};
}"""


# 单元级驱动 springGuideForce：手工造出 off>0 的单端锚定状态，看它是否给宿主施力
GUIDE = r"""(arg)=>{
  clearAll(); GRAV=0;
  if(typeof ensureMatter==='function')ensureMatter();
  PHYS_MODE=arg.mode;
  var o=shapeOutline('rect',370,260,430,320);
  var B=mkBoundary(o.pts,{shape:'rect',closed:true});
  if(!B||!B.mb)return {err:'no-block'};
  Matter.Sleeping.set(B.mb,false);
  B.mb.frictionAir=0;B.mb.friction=0;B.mb.restitution=0;
  var S=makeSpring(400,300,400,470); S.len=170;
  S.anc[0]={B:B}; springAnchorOffset(S,0); S.anc[1]=null;
  S.dirLock={mx:400,my:300,ux:0,uy:1,auto:false};   // 竖直导轨 x=400
  Matter.Body.setPosition(B.mb,{x:460,y:300});      // 宿主横移 60px ⇒ 锚点离开导轨
  B.x=460;B.y=300;
  refreshSpringGeom(S);
  var p=springAnchoredWorld(S,0);
  var off=Math.hypot(p.x-S.e0.x,p.y-S.e0.y);
  var v0={x:B.mb.velocity.x,y:B.mb.velocity.y};
  springGuideForce(S,1/60);
  var v1={x:B.mb.velocity.x,y:B.mb.velocity.y};
  return {off:+off.toFixed(3),
          dv:+Math.hypot(v1.x-v0.x,v1.y-v0.y).toFixed(6)};
}"""


def run_guide(html):
    out = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url_of(html))
        pg.wait_for_timeout(900)
        for mode in ("uni", "high"):
            try:
                out[mode] = pg.evaluate(GUIDE, {"mode": mode})
            except Exception as ex:
                out[mode] = {"PROBE_EXC": str(ex)[:200]}
        out["_pageerrors"] = errs[:5]
        br.close()
    return out


def run(html):
    out = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url_of(html))
        pg.wait_for_timeout(900)
        cases = []
        for mode in ("uni", "high"):
            for dl in (True, False):
                for an in (True, False):
                    cases.append((mode, dl, an, False, 0, 260))
            # 导向力臂：水平导轨 + 拖弹簧本体 + 垂直初速（off 唯一会长起来的通道）
            cases.append((mode, True, True, True, 0, 200))
        for (mode, dl, an, drag, grav, vy) in cases:
            key = "%s|dl=%d|anc=%d%s" % (mode, dl, an, "|DRAG" if drag else "")
            try:
                d = pg.evaluate(SETUP, {"mode": mode, "dirlock": dl, "anchored": an,
                                        "drag": drag, "grav": grav})
                r = pg.evaluate(RUN, {"vx": 0, "vy": vy})
                out[key] = {"setup": d, "run": r}
            except Exception as ex:
                out[key] = {"PROBE_EXC": str(ex)[:200]}
        out["_pageerrors"] = errs[:5]
        br.close()
    return out


if __name__ == "__main__":
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("== E3 侦察：%s ==" % os.path.basename(html))
    res = run(html)
    hdr = ("%-24s %3s %6s %8s %9s %10s %9s %9s"
           % ("key", "na", "off0", "dv(1帧)", "dp(1帧)", "v_end", "d(60帧)", "offMax"))
    print(hdr); print("-" * len(hdr))
    for k, v in res.items():
        if k.startswith("_"):
            continue
        d, r = v.get("setup", {}), v.get("run", {})
        if "ok" not in d:
            print("%-24s %s" % (k, d.get("PROBE_EXC", d.get("err")))); continue
        print("%-24s %3s %6s %9s %9s %10s %9s %9s"
              % (k, d["na"], d["off0"], d["dv"], d["dp"],
                 r.get("sgnv"), r.get("d"), r.get("offMax")))
    print("pageerrors:", res.get("_pageerrors"))
    g = run_guide(html)
    print("-- 单元级 springGuideForce（单端 + off>0）--")
    for m in ("uni", "high"):
        print("   %-5s %s" % (m, g.get(m)))
    print("   pageerrors:", g.get("_pageerrors"))
