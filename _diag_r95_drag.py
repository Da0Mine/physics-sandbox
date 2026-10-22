# -*- coding: utf-8 -*-
"""_diag_r95_drag.py —— 判决实验：**拖拽期间** springRailRelaxed(S) 到底返回什么？

背景：`_probe_r93.py` 的 A4（真鼠标拖自由方块垂直 60px、两端自由、GRAV=0）里
  · 旧基线：拖拽中 |o| = 0.000px
  · 新基线：拖拽中 |o| = 17.838px   ← 按理**不该变**（拖拽豁免应当让 relax=false）
所以要在页内**直接问产品函数的返回值**，而不是从 |o| 反推。

页内采样每帧记：relax（springRailRelaxed(S)）、grabKind、grab.obj 是否等于两端宿主、
o0/o1（锚点相对导轨的法向偏移）、导轨 y、A/B 的 y。

用法： C:/Users/.../python.exe _diag_r95_drag.py
"""
import contextlib
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_argv = sys.argv
sys.argv = ["_diag_r95_drag.py"]
with contextlib.redirect_stdout(io.StringIO()):
    import _probe_r93 as P93
sys.argv = _argv

from _harness import Suite, grab_pt_A            # noqa: E402

BASE = {"mode": "high", "ax": 500, "cy": 430, "gap": 460, "grav": 0.0}

# 页内采样：每帧记一次，**插在夹具的 rAF 循环之外另起一条**，带 grab/relaxed 状态
SAMPLER = r"""()=>{
  window.__dbg=[];
  window.__dbgOn=false;
  if(!window.__dbgLoop){
    window.__dbgLoop=true;
    (function loop(){
      if(window.__dbgOn&&window.__S){
        var S=window.__S,L=S.dirLock;
        var o0=null,o1=null;
        if(L){var nx=-L.uy,ny=L.ux,w0=springAnchoredWorld(S,0),w1=springAnchoredWorld(S,1);
          o0=(w0.x-L.mx)*nx+(w0.y-L.my)*ny;o1=(w1.x-L.mx)*nx+(w1.y-L.my)*ny;}
        var gk=(typeof grab!=='undefined'&&grab)?grab.kind:null;
        var go=(typeof grab!=='undefined'&&grab)?grab.obj:null;
        window.__dbg.push([springRailRelaxed(S)?1:0,gk,
          (go&&S.anc[0]&&go===S.anc[0].B)?1:0,(go&&S.anc[1]&&go===S.anc[1].B)?1:0,
          o0,o1,L?L.my:null,window.__A.mb.position.y,window.__B.mb.position.y,
          (typeof grab!=='undefined'&&grab&&grab.axis)?grab.axis.x:null]);
      }
      requestAnimationFrame(loop);
    })();
  }
  return true;}"""
DBGON = "()=>{window.__dbg=[];window.__dbgOn=true;return true;}"
DBGOFF = "()=>{window.__dbgOn=false;return {d:window.__dbg};}"


def run(tag, html):
    with Suite(viewport=(1500, 1000), html=html) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        st = pg.evaluate(P93.SLIDEFIX, BASE)
        if st.get("err"):
            print("夹具失败", st)
            return
        cap = pg.evaluate("()=>({r:(typeof springRailRelaxed==='function'),"
                          "r95:(typeof springRailRelaxed==='function')&&springRailRelaxed._r95===true})")
        pg.wait_for_timeout(900)
        pg.evaluate(SAMPLER)
        pg.evaluate(DBGON)

        x0, y0 = grab_pt_A(pg)
        pg.mouse.move(x0, y0)
        pg.wait_for_timeout(80)
        pg.mouse.down()
        pg.wait_for_timeout(60)
        for i in range(1, 13):
            pg.mouse.move(x0, y0 + 60 * i / 12)
            pg.wait_for_timeout(50)
        pg.wait_for_timeout(200)
        d1 = pg.evaluate(DBGOFF)["d"]
        pg.mouse.up()
        pg.wait_for_timeout(1200)
        pg.evaluate(DBGON)
        pg.wait_for_timeout(1200)
        d2 = pg.evaluate(DBGOFF)["d"]

        print("\n=== %s ｜ %s ｜ caps: springRailRelaxed=%s _r95=%s ===" % (tag, html, cap["r"], cap["r95"]))
        for nm, d in (("拖拽中", d1), ("松手后", d2)):
            if not d:
                print("  %s: 无样本" % nm)
                continue
            relax = [r[0] for r in d]
            gks = sorted(set(str(r[1]) for r in d))
            hit0 = sum(r[2] for r in d)
            hit1 = sum(r[3] for r in d)
            o0 = max(abs(r[4]) for r in d if r[4] is not None)
            o1 = max(abs(r[5]) for r in d if r[5] is not None)
            print("  %-6s %d 帧 ｜ relax=1 的帧 %d/%d ｜ grab.kind=%s ｜ grab.obj 命中 anc0 帧数=%d anc1=%d"
                  % (nm, len(d), sum(relax), len(d), gks, hit0, hit1))
            print("          |o0|峰值=%.3f |o1|峰值=%.3f ｜ railY 起%.1f→末%.1f ｜ A.y 起%.1f→末%.1f"
                  % (o0, o1, d[0][6], d[-1][6], d[0][7], d[-1][7]))
            if nm == "拖拽中":
                print("          前 6 帧 relax: %s" % [r[0] for r in d[:6]])
        if s.pageerrors:
            print("  [页内错误] %s" % s.pageerrors)


for tag, f in (("旧版R94", "backups/index_20260918_R95_pre.html"), ("新版R95", "index.html")):
    run(tag, f)
print()
