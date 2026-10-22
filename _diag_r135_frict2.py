# -*- coding: utf-8 -*-
"""诊断（只报 DONE，不入册）：公式体在地面上滑动的摩擦实测。
动机：1791354654888「滑动（公式体）没有摩擦」。

口径：
  每个预设单独 reload（避免状态泄漏）→ 召唤 → 用 Matter 通道把体放到地面正上方
  → 设 vx=900（内部单位同 product 口径）→ 步进 1.2s → 读 vx。
  判据：有摩擦 ⇒ 速率显著下降；无摩擦 ⇒ 几乎不变（< 3%）。
"""
import os, json
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

SUMMON = """(ix)=>{
  openFormulaMenu();
  return true;
}"""

INFO = """()=>{
  var B=bodies[bodies.length-1];
  if(!B)return {none:true};
  var fk=[];
  for(var k in B){ if(/fric|mu|Frict|muW|wFric/i.test(k) && typeof B[k]!=='object') fk.push([k,B[k]]); }
  var mb=B.mb?{friction:B.mb.friction,frictionStatic:B.mb.frictionStatic,frictionAir:B.mb.frictionAir,
              mass:+B.mb.mass.toFixed(4),isStatic:B.mb.isStatic,label:B.mb.label,
              pos:{x:Math.round(B.mb.position.x),y:Math.round(B.mb.position.y)},
              vel:{x:+B.mb.velocity.x.toFixed(3),y:+B.mb.velocity.y.toFixed(3)}}:null;
  return {kind:B.kind,frac:!!B.frac,mem:(B.mem||[]).join(''),x:Math.round(B.x),y:Math.round(B.y),
          hw:Math.round(B.hw),hh:Math.round(B.hh),vx:B.vx,vy:B.vy,hasMb:!!B.mb,mb:mb,bodyFricKeys:fk};
}"""

# 放到地面上并给水平初速；W 体走 Matter 通道（裸写 B.y 会被 mb.position 覆盖）
LAUNCH = """()=>{
  var B=bodies[bodies.length-1];
  if(!B)return {none:true};
  var gy=(typeof groundY!=='undefined')?groundY:720;
  var ny=(B.hh!=null?gy-B.hh-2:(gy-30));
  if(B.mb){
    Matter.Body.setPosition(B.mb,{x:300,y:ny});
    Matter.Body.setVelocity(B.mb,{x:15,y:0});          // 15 px/step ×60 = 900 px/s
    Matter.Body.setAngularVelocity(B.mb,0);
    Matter.Sleeping.set(B.mb,false);
    B.vx=900;B.vy=0;
  } else { B.x=300;B.y=ny;B.vx=900;B.vy=0; }
  return {ok:true,y:ny};
}"""

READ = """()=>{
  var B=bodies[bodies.length-1];
  if(!B)return {none:true};
  var v=(B.mb)?(Math.hypot(B.mb.velocity.x,B.mb.velocity.y)*60):Math.hypot(B.vx,B.vy);
  return {speed:+v.toFixed(1),x:Math.round(B.x),y:Math.round(B.y),
          onGround:(B.y>=((typeof groundY!=='undefined')?groundY:720)-Math.max(6,B.hh||10))};
}"""

def main():
    names = None
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for ix in (0, 1, 2, 6, 9):     # mg / ma / mv / GMm/r² / m(g+gμ)
            pg = b.new_page(viewport={"width": 1260, "height": 900})
            pg.add_init_script("try{localStorage.setItem('sandbox_ui_mode','desktop')}catch(e){}")
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(URL)
            pg.wait_for_function("typeof openFormulaMenu === 'function'", timeout=30000)
            pg.wait_for_timeout(500)
            if names is None:
                names = pg.evaluate("()=>WHOLE_PRESETS.map(p=>p.name)")
            pg.evaluate(SUMMON, ix)
            pg.wait_for_timeout(200)
            pg.click('.fmitem[data-ix="%d"]' % ix)
            pg.wait_for_timeout(900)
            info = pg.evaluate(INFO)
            print("=== ix=%d  %s ===" % (ix, names[ix]))
            print("   召唤后:", json.dumps(info, ensure_ascii=False))
            l = pg.evaluate(LAUNCH)
            if l.get("none"):
                print("   发射失败：场上无物体"); pg.close(); continue
            pg.wait_for_timeout(120)
            v0 = pg.evaluate(READ)
            pg.wait_for_timeout(1400)
            v1 = pg.evaluate(READ)
            keep = (v1["speed"] / v0["speed"] * 100.0) if v0["speed"] else 0
            print("   发射:", json.dumps(l, ensure_ascii=False))
            print("   t=0.12s:", json.dumps(v0, ensure_ascii=False))
            print("   t=1.52s:", json.dumps(v1, ensure_ascii=False))
            print("   >>> 末速/初速 = %.1f%%  判定=%s" % (
                keep, "无摩擦(几乎不减速)" if keep > 97 else ("有摩擦（降 %.1f%%）" % (100 - keep))))
            print("   pageerror:", errs)
            pg.close()
        b.close()
    print("DIAG_R135_FRICT2 DONE")

main()
