# -*- coding: utf-8 -*-
"""R79：解析通道对**真实模拟**的影响到底有多大 —— 多发射点统计，避免拿单次运行下结论。

量三个与相位无关的量：
  · 每条圆接触的力臂 max（判据在 _probe_r79.py，这里复核）
  · 12s 内「圆接触记录总数」（pre 的多边形面接触会被多个 part 对反复生成 ⇒ 显著更多）
  · 「每帧接触数」的 P50/P95/max（谁在长时间贴合、谁只在瞬时碰撞）
口径：同一次会话内 A/B 切换，但**每次会话只测一个模式**（重新 clearAll + 重建夹具），
两次运行各自独立，不做跨会话数值比对 —— 只用于回答「差异是不是稳健的」。
"""
import os, statistics
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = open(os.path.join(HERE, "_diag_r75_live.py"), encoding="utf-8").read()
SETUP = LIVE.split('JS_SETUP = r"""', 1)[1].split('"""', 1)[0]

HOOK = r"""()=>{
  var _cc=Matter.Collision.collides;
  function isCir(x){return !!x&&((x._circleR>0)||(x.circleRadius>0));}
  window.__P={lev:0,nc:0,tot:0,per:[]};
  Matter.Collision.collides=function(a,b,p){
    var c=_cc(a,b,p);
    if(c){
      var cir=isCir(a)?a:(isCir(b)?b:null);
      if(cir){
        window.__P.nc++;
        if(c.supports&&c.supports[0]&&c.normal){
          var q=c.supports[0];
          var lv=Math.abs((q.x-cir.position.x)*c.normal.y-(q.y-cir.position.y)*c.normal.x);
          if(lv>window.__P.lev)window.__P.lev=lv;
        }
      }
    }
    return c;
  };
  var _sm=window.stepMatter;
  window.stepMatter=function(dt){
    var b0=window.__P.nc; _sm(dt);
    window.__P.per.push(window.__P.nc-b0); window.__P.tot++;
  };
  return true;}"""

LAUNCHES = [(440, 320), (520, 330), (900, 330)]

def pct(v, q):
    s = sorted(v)
    return s[min(len(s) - 1, int(q * len(s)))]

with sync_playwright() as p:
    br = p.chromium.launch()
    for tag, url, ana in (("ON ", "index.html", True),
                          ("OFF", "backups/index_20260916_R79_pre.html", False)):
        for (lx, ly) in LAUNCHES:
            pg = br.new_page(viewport={"width": 1400, "height": 900})
            pg.goto("file:///" + os.path.abspath(url).replace("\\", "/"))
            pg.wait_for_timeout(700)
            if pg.evaluate("()=>typeof CIRCLE_ANALYTIC!=='undefined'"):
                pg.evaluate("(v)=>{CIRCLE_ANALYTIC=v;}", ana)
            pg.evaluate("(a)=>{window.__LX=a[0];window.__LY=a[1];}", [float(lx), float(ly)])
            st = pg.evaluate(SETUP)
            if "err" in st:
                print("%s launch(%d,%d) 夹具失败 %s" % (tag, lx, ly, st)); pg.close(); continue
            pg.evaluate(HOOK)
            pg.wait_for_timeout(12000)
            H = pg.evaluate("()=>window.__P")
            per = H["per"]
            print("%s launch(%4d,%3d)  圆接触总数 %4d  力臂max %.3e  每帧 P50=%.0f P95=%.0f max=%d  有接触帧占比 %.1f%%"
                  % (tag, lx, ly, H["nc"], H["lev"], pct(per, .50), pct(per, .95), max(per),
                     100.0 * sum(1 for v in per if v > 0) / max(1, len(per))))
            pg.close()
    br.close()
