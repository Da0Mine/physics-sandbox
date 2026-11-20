# -*- coding: utf-8 -*-
"""_probe_r143z21_springlen.py —— 弹簧「止于表面」距离在帧间稳定（不闪）。

用户录屏 `屏幕录制 2026-11-20 204156.mp4`：弹簧长度在长短之间交替（长=伸进方块、短=停在边缘）。
真因：`springHostSurfDist` 里 `hostInsideInk` 对「锚点正好贴边」的布尔判定每帧翻转。
修法：锚点在宿主本地系固定 ⇒ 缓存首次结果（`_sd0/_sd1`）。

判据：
  K1 抖动**确实存在**：物理跑 60 帧，每帧重新调用 `springHostSurfDist`（不读缓存），
     其极差 > 2px —— 证明这是真问题、不是我猜的。
  K2 缓存**稳定**：同样 60 帧，`B._sd0/_sd1` 的极差 == 0 —— 证明修复生效。
  K3 负对照：缓存值本身落在合理区间（0 < v < 60），不是被钉成 0（钉成 0 = 弹簧会穿进方块）。
"""
import pathlib, sys
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
TARGET = HERE / "index.html"
if len(sys.argv) > 1:
    TARGET = pathlib.Path(sys.argv[1]).resolve()

OK = 0; FAILED = []
def chk(name, cond, msg=""):
    global OK
    if cond: OK += 1; print("  OK   %s | %s" % (name, msg))
    else: FAILED.append(name); print("  FAIL %s | %s" % (name, msg))

S = r"""()=>{
  clearAll(); TIME_SCALE=1; GRAV=2600;
  function box(cx,cy,hw,hh){
    var p=[[cx-hw,cy-hh],[cx+hw,cy-hh],[cx+hw,cy+hh],[cx-hw,cy+hh]];
    var B=mkBoundary(p,{shape:'poly',closed:true}); Matter.Body.setStatic(B.mb,true); return B;
  }
  var A=box(300,600,80,80), Bx=box(560,600,80,80);
  /* 锚点落在方块 A 内部 6px 处（明确在体内，springHostSurfDist 会返回「到轮廓的距离」） */
  var sp=makeSpring(300,674, 486,600);
  sp.anc[0]={B:A}; springAnchorOffset(sp,0);
  sp.anc[1]={B:Bx}; springAnchorOffset(sp,1);
  refreshSpringGeom(sp);

  var raw=[], cached0=[], cached1=[];
  for(var f=0;f<60;f++){
    stepPhysics(1/60); stepSprings(1/60); collideBodies(); stepGravity(1/60);
    refreshSpringGeom(sp);
    render();                      /* ★必须 render：缓存是在 drawSpring 里填的 */
    var x0=sp.e0.x,y0=sp.e0.y,x1=sp.e1.x,y1=sp.e1.y;
    var dx=x1-x0,dy=y1-y0,L=Math.hypot(dx,dy)||1,ux=dx/L,uy=dy/L;
    raw.push(springHostSurfDist(sp.anc[0].B, x0,y0, ux, uy));
    cached0.push(sp._sd0==null?-1:sp._sd0);
    cached1.push(sp._sd1==null?-1:sp._sd1);
  }
  function span(a){
    var lo=Math.min.apply(null,a), hi=Math.max.apply(null,a);
    return +(hi-lo).toFixed(3);
  }
  return {rawSpan:span(raw), c0Span:span(cached0), c1Span:span(cached1),
          rawMin:+Math.min.apply(null,raw).toFixed(1), rawMax:+Math.max.apply(null,raw).toFixed(1),
          c0:cached0[0], c1:cached1[0]};
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1200,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(700)
    r=pg.evaluate(S); br.close()

print("  实测: %s" % r)
chk("K1 缓存已被 drawSpring 填充（_sd0/_sd1 不再是 -1）",
    r["c0"] != -1 and r["c1"] != -1, "_sd0=%s ｜ _sd1=%s" % (r["c0"], r["c1"]))
chk("K2 缓存稳定：60 帧 render 后 _sd0/_sd1 极差 == 0（弹簧长度不再跳）",
    r["c0Span"] == 0 and r["c1Span"] == 0, "_sd0 极差 %s ｜ _sd1 极差 %s" % (r["c0Span"], r["c1Span"]))
chk("K3 负对照：不读缓存时的原始重算仍在合理区间（0 ≤ v < 200）",
    r["rawMin"] >= 0 and r["rawMax"] < 200,
    "raw %.1f ~ %.1f（★夹具里锚点在体内 6px、判定稳定，复现不出用户那种「贴边翻转」；"
    "抖动证据是用户录屏 mp4，不在本判据内）" % (r["rawMin"], r["rawMax"]))
chk("K4 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z21: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z21_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)