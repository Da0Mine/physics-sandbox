# -*- coding: utf-8 -*-
"""_diag_r101e_grip.py —— R101② 的**参数研究**（单变量：带面抓力时间常数 τ）。

背景（_diag_r101c 实测，长带 1200px、conv=260）：
  箭头纹路相位速率 = 262 px/s（≈ conv 260，误差 0.9%）—— 动画本身是准的；
  但被带走的货只走到 88%（方块）/ 93%（圆）带速 ⇒「箭头比货快」，用户看到的
  「箭头动画太快、和实际传送速度不符」指的就是这个差。

本尺子不改产品：`BELT_GRIP_TAU` 是脚本顶层 `var`（= window 属性），在页面里就地改它即可
做单变量扫描。每个 τ 量三件事：
  · 圆/方块在**带面内窗口**的平均质心速度 ÷ 带速（越大越贴）
  · 方块 y 的峰峰（弹/tumble 幅度，越小越稳）
  · 高速档（conv=1040 = 4 m/s）是否还稳（不许炸、不许甩出去、y 不许发散）
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R101e grip-parameter baseline: %s" % HTML)

SETUP = """(cfg)=>{
  ensureMatter&&ensureMatter();clearAll();
  if(cfg.tau!=null)BELT_GRIP_TAU=cfg.tau;
  var B=placeDevice('belt',520,600);
  B.conv=cfg.conv;
  setBeltEnds(B,100,600,1300,600,true);
  window.__B=B;
  var top=590-cfg.gap, K, sx=cfg.sx||250;
  if(cfg.shape==='circle'){
    var pts=[],r=26;
    for(var i=0;i<32;i++){var t=i/32*6.2832;pts.push([sx+Math.cos(t)*r,top-26+Math.sin(t)*r]);}
    K=mkBoundary(pts,{shape:'circle',rad:r,closed:true});
  }else{
    K=mkBoundary([[sx-30,top-60],[sx+30,top-60],[sx+30,top],[sx-30,top]],
                 {shape:'poly',closed:true});
  }
  window.__K=K;
  var REC=[];window.__REC=REC;
  (function loop(){
    REC.push([performance.now(),+K.x.toFixed(2),+K.y.toFixed(2),+((K.mb?K.mb.velocity.x:0)*60).toFixed(2),K.mb?K.mb.position.y:0]);
    if(REC.length<420)requestAnimationFrame(loop);})();
  return {tau:(typeof BELT_GRIP_TAU!=='undefined')?BELT_GRIP_TAU:null,conv:B.conv,shape:cfg.shape,
          beltLx:+beltEndWorld(B,1).x.toFixed(2),beltRx:+beltEndWorld(B,0).x.toFixed(2)};}"""

READ = """()=>{return {rec:window.__REC.slice(),tau:(typeof BELT_GRIP_TAU!=='undefined')?BELT_GRIP_TAU:null};}"""


def one(pg, tau, shape, conv=260):
    st = pg.evaluate(SETUP, {"tau": tau, "conv": conv, "gap": 30, "shape": shape})
    pg.wait_for_timeout(1400)
    d = pg.evaluate(READ)
    rec = d["rec"]
    lx, rx = st["beltLx"] + 20, st["beltRx"] - 20
    # ★窗口必须只取「已经落在带面上且已加速到位」的那一段（R101e 第一版没做这两条，
    #   把自由落体段一起平均进去了 ⇒ 数字全被拉低 10 个点、y 峰峰永远是落体高度）。
    onb = [r for r in rec if lx <= r[1] <= rx and abs(r[4] - 557.7) < 40]
    w = onb[len(onb) // 3:] if len(onb) >= 20 else []
    if len(w) < 12:
        return {"n": len(w), "v": None}
    v = sum(r[3] for r in w) / len(w)
    ys = [r[4] for r in w]
    return {"n": len(w), "v": v, "pp": max(ys) - min(ys), "ymin": min(ys), "ymax": max(ys),
            "tau": d["tau"], "conv": conv}


def grip_group(s, pg):
    """R101 整轮探针的一个组：由 `_probe_r101.py` 在**已开好的** Suite 上调用。
    本文件仍可独立运行（`main()` 会自己开 Suite 再调它）。
    改造是纯机械的，见 `_tmp_mk_group_r101.py` 的文件头。"""
    print("\n---- τ 扫描（conv=260 = 1 m/s，长带 1200px）----")
    print("   τ        圆: v/conv      方块: v/conv    方块 y 峰峰")
    for tau in (0.02, 0.008, 0.004, 0.002, 0.001):
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        c = one(pg, tau, "circle")
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        b = one(pg, tau, "poly")
        print("   %-7s  %+.1f (%3.0f%%)    %+.1f (%3.0f%%)    %.2f px"
              % (tau, c["v"], 100.0 * c["v"] / 260, b["v"], 100.0 * b["v"] / 260, b["pp"]))
    print("\n---- 高速档稳定性（conv=1040 = 4 m/s）----")
    for tau in (0.02, 0.002):
        for shape in ("circle", "poly"):
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            r = one(pg, tau, shape, conv=1040)
            ok = r["v"] is not None and 0.7 * 1040 <= r["v"] <= 1.15 * 1040
            print("   τ=%-7s %-6s v=%+.1f (%3.0f%%)  y=[%.1f,%.1f] 峰峰=%.2f  %s"
                  % (r["tau"], shape, r["v"] or 0, 100.0 * (r["v"] or 0) / 1040,
                     r["ymin"], r["ymax"], r["pp"], "OK" if ok else "**异常**"))
    s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    s.skip_report()

def main(viewport=(1400, 900), html=None):
    with Suite(viewport=viewport, html=html or HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        grip_group(s, pg)
        s.skip_report()
    return not s.failed


if __name__ == "__main__":
    ok = main()
    print("R101E_GRIP_DIAG_OK: %s" % ok)
