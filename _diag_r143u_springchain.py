# -*- coding: utf-8 -*-
"""_diag_r143u_springchain.py —— 用户：'弹簧的伸长量不对吧，怎么两个只伸长这么一点，
   三个直接就直直的往下掉了'。先量：把录屏那一帧装进产品，读**产品自己的**刚度账本、
   质量、弹簧当前长度与力，看静力平衡到底差多少。

录屏：D:/111临时文件/rec_2026-10-17-15-48-47.json（167 帧，起手就已经是终态）
场景：天花板(体0, fixed) + 三组：
  A 组：spring1(len110,ks250) → 圆3                        （1 个圆）
  B 组：spring5 → 圆4 —hinge7— 圆2                         （2 个圆）
  C 组：spring6 → 圆8 —hinge10— 圆9 —hinge12— 圆11          （3 个圆）
"""
import io
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REC = r"D:/111临时文件/rec_2026-10-17-15-48-47.json"

rec = json.load(io.open(REC, encoding="utf-8"))
meta = rec["meta"]
init = rec["init"]

pagehtml = io.open(os.path.join(HERE, "index.html"), encoding="utf-8").read() \
    + "\n<script>\n" + io.open(os.path.join(HERE, "_repro_loader.js"), encoding="utf-8").read() \
    + "\n</script>\n"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": int(meta["W"]), "height": int(meta["H"])})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.set_content(pagehtml, wait_until="domcontentloaded")
    pg.wait_for_function("() => !!(window.__repro && window.__repro.buildFrame)", timeout=60000)
    pg.evaluate("()=>{SB=window.__repro;SB.pause();try{SB.setUIMode('desktop')}catch(e){}}")

    out = pg.evaluate("""(rec)=>{
      SB.buildFrame({meta:rec.meta}, rec.init);
      /* 产品自己的刚度账本（唯一真源） */
      try{ springKBook(); }catch(e){}
      var rows=[];
      for(var i=0;i<bodies.length;i++){
        var B=bodies[i];
        if(B.dead) continue;
        var mb=B.mb;
        var o={i:i,kind:B.kind,fixed:!!B.fixed,
               x:+(B.x||0).toFixed(1),y:+(B.y||0).toFixed(1),
               mass:(typeof B.mass==='number')?B.mass:null,
               mmass:(mb&&mb.mass)?+mb.mass.toFixed(3):null,
               kS:(typeof B._kS==='number')?B._kS:null};
        if(B.kind==='S'){
          o.len=B.len; o.ks=B.ks; o.hinge=!!B.hinge;
          o.cur=+(Math.hypot(B.e1.x-B.e0.x,B.e1.y-B.e0.y)).toFixed(2);
          var ke=(typeof springKEff==='function')?springKEff(B.ks):null;
          var h0=B.anc[0]?B.anc[0].B:null,h1=B.anc[1]?B.anc[1].B:null;
          var sh=1;
          try{
            var s0=springKShare(h0),s1=springKShare(h1);
            sh=Math.min(s0,s1);
            o.share=[+s0.toFixed(3),+s1.toFixed(3)];
            o.kS0=h0?h0._kS:null; o.kS1=h1?h1._kS:null;
          }catch(e){}
          o.keff=+(ke*sh).toFixed(2);
          o.f=+(o.keff*(o.cur-(B.len||0))).toFixed(1);   // 只算弹性项（阻尼项静场为 0）
        }
        rows.push(o);
      }
      return {rows:rows, GRAV:(typeof GRAV!=='undefined')?GRAV:null,
              SPR_K_MAX:(typeof SPR_K_MAX!=='undefined')?SPR_K_MAX:null,
              groundY:(typeof groundY!=='undefined')?groundY:null,
              MWg: (typeof MW!=='undefined'&&MW&&MW.ground)?'yes':'no'};
    }""", {"meta": meta, "init": init})

    print("GRAV=%s SPR_K_MAX=%s groundY=%s MW.ground=%s" %
          (out["GRAV"], out["SPR_K_MAX"], out["groundY"], out["MWg"]))
    print("%-3s %-2s %-6s %7s %7s %8s %8s %8s %9s" %
          ("i", "k", "fixed", "x", "y", "mb.mass", "_kS", "keff", "f"))
    for r in out["rows"]:
        print("%-3d %-2s %-6s %7.1f %7.1f %8s %8s %8s %9s" % (
            r["i"], r["kind"], r["fixed"], r["x"], r["y"],
            r["mmass"], r["kS"], r.get("keff", ""), r.get("f", "")))
        if r["kind"] == "S":
            print("      ↳ len=%s cur=%s hinge=%s share=%s kS0=%s kS1=%s" %
                  (r.get("len"), r.get("cur"), r.get("hinge"),
                   r.get("share"), r.get("kS0"), r.get("kS1")))
    print("页内错误：", errs[:3])
    b.close()
