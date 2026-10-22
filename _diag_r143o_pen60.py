# -*- coding: utf-8 -*-
"""诊断：④ 长跑（60s）—— 杆拖着画笔形状，机械能到底会不会**缓慢增长**。

用户第九批原话：
> 「那个**越摆越快**我指的是**底下的那个形状**……越摆越快了，能量不但不减少，还增加了」

上一支 `_diag_r143o_pen.py` 跑 12s ⇒ `h_eq` 在 340~400px 等幅振荡、无增长；
录屏原始帧逐帧算 12s 也是同样结论。
但"越摆越快"极可能是**慢变**（每帧注一点点、一分钟才看出来）⇒ 本支拉长到 **60s**，每 5s 打一个窗口。

口径：真回放装载（`scnBuild(init)`）+ 页面内 rAF 采样 + 有限差分速度
  E = ½m v² + ½I ω² + m·g·(groundY − y)，报参考无关的 `h_eq = E/(m·g)`。
末行：`R143O_PEN60_MEASURED: True`
"""
import json
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

REC = r"D:/111临时文件/rec_2026-10-16-05-26-06.json"
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
VW, VH = 1400, 900

d = json.load(io.open(REC, encoding="utf-8"))
INIT = d["init"]
META = d["meta"]

LOAD = r"""(fr)=>{
  window.__FR=fr;
  TIME_SCALE=1;
  PHYS_MODE=fr.mode||'uni';
  if(typeof GRAV!=='undefined'&&fr.g)GRAV=fr.g;
  scnBuild(fr);
  /* ★★夹具说明（必须交代）：**录屏帧里没有 `stt`**（通用状态包只在 `scnFrame`(存档) 里写），
     ⇒ `scnPhys` ① 写不回 `B.fixed` ⇒ **横梁丢了「固定」、整组掉到地上**（实测 `_diag_r143o_bindchk.py`：
     杆长恒为 170 却两端一起落到地面）。这里**按录屏记录的手工补回**：
     凡 `init.bs[i].fx` 为真的体，置 `fixed=true` + `setStatic(true)` —— 逐字照抄录屏的语义。 */
  var fxF=[];
  for(var q=0;q<(fr.bs||[]).length;q++){
    var rec=fr.bs[q];
    if(rec&&rec.fx)fxF.push(rec.i);
  }
  for(var m2=0;m2<bodies.length;m2++){
    var bb=bodies[m2];
    if(bb&&!bb.dead&&fxF.indexOf(m2)>=0){
      bb.fixed=true;
      if(bb.mb)Matter.Body.setStatic(bb.mb,true);
    }
  }
  window.__FIXED=fxF;
  var B=null,best=-1;
  for(var i=0;i<bodies.length;i++){
    var b=bodies[i];
    if(b.dead||b.kind!=='W')continue;
    var n=(b.pts||[]).length;
    if(n>best){best=n;B=b;}
  }
  window.__PB=B;
  window.__SAM=[];window.__ON=false;
  var last=null;
  function tick(){
    var B2=window.__PB;
    if(window.__ON&&B2&&!B2.dead){
      var now=performance.now();
      var x=B2.x,y=B2.y,th=B2.th||0;
      if(last){
        var dtw=(now-last.t)/1000;
        if(dtw>0){
          window.__SAM.push([+(now/1000).toFixed(3),
                             +x.toFixed(3),+y.toFixed(3),+th.toFixed(5),
                             +(Math.hypot(x-last.x,y-last.y)/dtw).toFixed(2),
                             +(Math.abs(th-last.th)/dtw).toFixed(5)]);
        }
      }
      last={t:now,x:x,y:y,th:th};
    }else{last=null;}
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  return {ok:true,mass:(B&&B.mb)?B.mb.mass:null,inertia:(B&&B.mb)?B.mb.inertia:null,
          fixed:fxF, barStatic:(function(){
            for(var z=0;z<bodies.length;z++){var bz=bodies[z];
              if(bz&&!bz.dead&&bz!==B&&bz.kind==='W')return !!(bz.mb&&bz.mb.isStatic);}
            return null;})(),
          x:B&&B.x,y:B&&B.y};
}"""


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st = pg.evaluate(LOAD, INIT)
        print("  装载：fixed=%s 画笔体" % (st.get("fixed"),))
        print("  装载：fixed 体下标=%s（横梁 static=%s）｜ 画笔体 m=%.4f I=%.1f 起点 (%.1f,%.1f) ｜ GRAV=%s groundY=%s"
              % (st["fixed"], st["barStatic"], st["mass"], st["inertia"], st["x"], st["y"],
                 META["GRAV"], META["groundY"]))
        pg.evaluate("()=>{window.__SAM=[];window.__ON=true;}")
        pg.wait_for_timeout(60000)
        rows = pg.evaluate("()=>{window.__ON=false;return window.__SAM;}")
        m, I, g, gy = st["mass"], st["inertia"], META["GRAV"], META["groundY"]
        E = []
        for r in rows:
            t, x, y, th, v, w = r
            E.append((t, (0.5 * m * v * v + 0.5 * I * w * w + m * g * (gy - y)) / (m * g)))
        print("  采样 %d 帧，时长 %.1fs" % (len(E), E[-1][0] - E[0][0] if E else 0))
        print("")
        print("  %-10s %-10s %-10s %-10s %-10s" % ("窗口(s)", "h_eq均值", "h_eq最大", "h_eq最小", "速度最大"))
        W = 5.0
        t0 = E[0][0]
        win = []
        for i in range(0, 13):
            a, b = t0 + i * W, t0 + (i + 1) * W
            seg = [(e, r[4]) for e, r in zip(E, rows) if a <= e[0] < b]
            if not seg:
                continue
            hs = [e[1] for e, _ in seg]
            vs = [v for _, v in seg]
            win.append((i * W, sum(hs) / len(hs), max(hs), min(hs), max(vs)))
            print("  %-10.0f %-10.1f %-10.1f %-10.1f %-10.1f" % (i * W, win[-1][1], win[-1][2], win[-1][3], win[-1][4]))
        if len(win) >= 4:
            print("")
            print("  首窗均值 %.1f → 末窗均值 %.1f（净 %+.1f px，相对 %+.1f%%）"
                  % (win[0][1], win[-1][1], win[-1][1] - win[0][1], 100.0 * (win[-1][1] - win[0][1]) / win[0][1]))
            print("  ★判读：**首末窗均值差 > 3%% 且单调** ⇒ 真注能；否则是等幅振荡/数值噪声。")
        print("页内异常：", s.pageerrors[:3])
        print("R143O_PEN60_MEASURED: True")


if __name__ == "__main__":
    main()
