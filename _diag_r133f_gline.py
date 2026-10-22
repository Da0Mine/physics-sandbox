# -*- coding: utf-8 -*-
"""R133f 一次性诊断台：G 那条「life=0.3 却还有 2222 像素差」的**竖直条纹**到底是什么。

背景：扩展诊断显示 life=0.3 时所有轨迹持有者的**最新点**都已 5~7 秒龄（远超 0.3）
⇒ 按 `trailStrokeOne` 的 fade 分支应当一个点都不画；可像素差却有 2222，外接框
`[238,89,241,648]`（窗内坐标，原点 (60,20) ⇒ 画布 x≈298~301, y≈109~668）= 一条
**沿下落轨迹的竖直线**；而且噪声基线（轨迹 **关**）里同一条线也在。

⇒ 结论只剩两种可能：要么有个轨迹持有者**没被上面的统计覆盖**，要么这条线**根本不是轨迹**
（是别的绘制）。本诊断台直接把三张画布存成 PNG 并排比对，用眼睛结案。

产物：`_tmp_r133f_gline/base.png`、`life8.png`、`life03.png`、`off2.png`
用法：python _diag_r133f_gline.py [产品路径]
"""
import base64
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REL = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.join(HERE, "_tmp_r133f_gline")
os.makedirs(OUT, exist_ok=True)

JS_MAKE = r"""
()=>{
  makeBelt(760,300);
  var w=spawnWhole(WHOLE_PRESETS[0],300,110);
  window.__W=w;
  TRAIL_CFG.on=true;TRAIL_CFG.color='#111111';TRAIL_CFG.dash=false;
  TRAIL_CFG.fade=true;TRAIL_CFG.life=8;
  return true;}"""

JS_WHO = r"""
()=>{
  var out={trailTime:+trailTime.toFixed(2), life:TRAIL_CFG.life, on:!!TRAIL_CFG.on,
           fade:!!TRAIL_CFG.fade, retiredN:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1};
  function info(o,tag){
    var l=o&&o.trail;
    if(!l||!l.length)return null;
    var mn=1e9,mx=-1;
    for(var i=0;i<l.length;i++){var a=trailTime-l[i].t;if(a<mn)mn=a;if(a>mx)mx=a;}
    /* 按真实 filter（fade 分支）数「这次会被画出来的点」 */
    var cfg=(typeof trailCfgForDraw==='function')?trailCfgForDraw(o):trailCfgOf(o);
    var life=+cfg.life;if(!(life>0))life=1.6;
    var drawn=0;
    for(var j=0;j<l.length;j++){
      var age=trailTime-l[j].t;
      var ok = cfg.fade ? ((1-age/life)>0.02) : true;
      if(ok)drawn++;
    }
    return {n:l.length,ageMin:+mn.toFixed(2),ageMax:+mx.toFixed(2),drawn:drawn,
            cfgFade:!!cfg.fade,cfgLife:cfg.life};
  }
  out.W=info(window.__W,'W');
  out.retired=[];
  if(typeof retiredTrails!=='undefined')for(var k=0;k<retiredTrails.length;k++)out.retired.push(info(retiredTrails[k],'R'+k));
  out.free=[];
  for(var j=0;j<freeL.length;j++){
    var d=freeL[j];if(d&&!d.inBody&&!d.body)out.free.push(info(d,'F'+j));
  }
  out.bodiesTrail=[];
  for(var b=0;b<bodies.length;b++){
    var B=bodies[b];if(B&&B.trail&&B.trail.length)out.bodiesTrail.push(info(B,'B'+b));
  }
  return out;}"""


def shot(pg, name):
    d = pg.evaluate("()=>cvx.canvas.toDataURL('image/png')")   # ★toDataURL 在 canvas 元素上，不在 ctx 上
    raw = base64.b64decode(d.split(",", 1)[1])
    p = os.path.join(OUT, name + ".png")
    with open(p, "wb") as f:
        f.write(raw)
    return p


with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    url = "file:///" + os.path.join(HERE, REL).replace("\\", "/")
    pg.goto(url)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg.wait_for_timeout(600)
    pg.evaluate(JS_MAKE)
    pg.wait_for_timeout(2600)          # ≈3.2s 产品时间：落完 + 撞碎

    pg.evaluate("()=>{TRAIL_CFG.on=false;}")
    pg.wait_for_timeout(300)
    print("base(轨迹关)   %s" % shot(pg, "base"))
    print("   ", pg.evaluate(JS_WHO))

    pg.evaluate("()=>{TRAIL_CFG.on=true;TRAIL_CFG.life=8;}")
    pg.wait_for_timeout(300)
    print("life8          %s" % shot(pg, "life8"))
    print("   ", pg.evaluate(JS_WHO))

    pg.evaluate("()=>{TRAIL_CFG.life=0.3;}")
    pg.wait_for_timeout(1400)          # > life=0.3（产品时间）
    print("life03         %s" % shot(pg, "life03"))
    print("   ", pg.evaluate(JS_WHO))

    pg.evaluate("()=>{TRAIL_CFG.on=false;}")
    pg.wait_for_timeout(300)
    print("off2(轨迹关)   %s" % shot(pg, "off2"))
    print("PAGEERRORS:", errs if errs else "无")
    print("DIAG_R133F_GLINE_DONE")
    b.close()
