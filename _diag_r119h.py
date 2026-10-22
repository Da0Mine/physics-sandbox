# -*- coding: utf-8 -*-
"""_diag_r119h.py —— 给「人工验证清单」找一条**肉眼能看出来**的场景：低重力下的落球反弹

## 为什么非要低重力
修复的门控是**速度窗** 8..118px/s（对应 Matter `u=−_restingThresh·l=−120px/s`，
与重力无关 —— `_diag_r119d.py` 在 GRAV=0 下已逐档标定）。
速度窗 ⇒ 下落高度窗 h = v²/(2g)：
  · g=2600（默认）：h ∈ [0.012, 2.68]px —— 比球的描边还细，**肉眼无解**；
  · g= 200（滑条最小值）：h ∈ [0.16, 34.8]px —— 终于落到能看见的量级。
反弹高度 = e²·h = 0.52²·h = 0.27h ⇒ g=200 时**第一跳最高 9.4px**，这就是本场景的物理上限。

## 场景
大学模式、重力拉到底(200)、把球摆在离地 h 处松手（零初速），量**第一次落地之后的反弹高度**。
判据 = 末态绝对量「反弹顶点高度」：
  · A 臂（修前）：0px（球落地即趴住，急刹）
  · B 臂（修后）：≈0.27·h

## 取数
逐子步记球形心 y：先找 `max(y)`（触地最深点），再取其后的 `min(y)` ⇒ 反弹高度 = maxy − miny。
（球在触地瞬间会被位置求解器略微上推，所以用「触地后的最小 y」而不是末态 y。）
末行 `R119H_ALL_OK` = 两臂都取到轨迹。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900
GROUND_Y = 720
G_LOW = 200          # 重力滑条最小值（PARAM_DEFS.grav.min）
DROP_H = 34.0        # 落点离地高度（px）：v_impact = sqrt(2·200·34) = 116.6px/s，正好卡在窗内

SETUP = r"""(arg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i++){var B=bodies[i];}}
  function clear(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  clear();
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  GRAV=arg.g;                                    // 与滑条同一条通路（index.html:6185 GRAV=clamp(val,0,1e7)）
  if(typeof applyParam==='function'){/* 滑条状态留默认，物理只认 GRAV */ }
  MW.engine.gravity.y=GRAV/1000;
  window.__L={restFix:!!arg.fix,ys:[],hooked:false,ball:null};
  return {mw:!!MW,g:GRAV,gy:MW.engine.gravity.y};
}"""

DRAW = r"""()=>{TOOL.mode='shape';TOOL.shape='circle';TOOL.armedKey='shape:circle';}"""

PLACE = r"""(arg)=>{
  var B=null;
  for(var i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];
  }
  if(!B)return {err:'no-ball'};
  window.__L.ball=B;
  var r=B.rad||12, x=arg.x, y=arg.groundY-arg.h-r;
  Matter.Body.setPosition(B.mb,{x:x,y:y});       // ★必须走 setPosition：直写 position 不动 vertices/bounds
  Matter.Body.setAngle(B.mb,0);
  B.mb.positionPrev.x=x;B.mb.positionPrev.y=y;
  B.mb.anglePrev=0;B.mb.angularVelocity=0;
  B.mb.velocity.x=0;B.mb.velocity.y=0;
  B.mb.force.x=0;B.mb.force.y=0;
  Matter.Sleeping.set(B.mb,false);
  if(!window.__L.hooked){
    window.__L.hooked=true;
    Matter.Events.on(MW.engine,'beforeUpdate',function(){
      var b=window.__L.ball;
      if(b&&b.mb)window.__L.ys.push([+b.mb.position.y.toFixed(3),
                                     +((b.mb.position.y-b.mb.positionPrev.y)*240).toFixed(2)]);
    });
  }
  window.__L.ys.length=0;
  return {r:+r.toFixed(2),y0:+y.toFixed(2),groundContactAt:+(arg.groundY-r).toFixed(2)};
}"""


def run_arm(pg, fix):
    pg.goto(URL)
    pg.wait_for_timeout(900)
    info = pg.evaluate(SETUP, {"fix": fix, "g": G_LOW})
    pg.evaluate(DRAW)
    pg.mouse.move(300, 400)
    pg.mouse.down()
    pg.mouse.move(300, 420, steps=5)
    pg.mouse.up()
    pg.wait_for_timeout(500)
    p = pg.evaluate(PLACE, {"x": 300, "h": DROP_H, "groundY": GROUND_Y})
    pg.wait_for_timeout(1600)
    ys = pg.evaluate("()=>window.__L.ys")
    return info, p, ys


def bounce(ys, contact_at):
    """★第一跳口径（原子）：找**第一次** vy 由「向下(+)」翻「向上(−)」的子步。
    返回 (v_imp, v_up, 首跳顶点高度, 弹跳次数)。
    为什么要改：先前用「全轨迹最深处」当触地，会把**第二次**触地当首跳（第一次弹起后
    球从 8.6px 高处再落），于是首跳高度被低报成 3.2px（实测值，见 _diag_r119h 早期跑）。
    首跳的反弹速度 v_up/v_imp 才是与 e 直接对得上的量。"""
    if not ys:
        return None, None, None, None
    vimp = vup = None
    idx = None
    flips = 0
    for i in range(len(ys) - 1):
        if ys[i][1] > 5 and ys[i + 1][1] < -1:
            flips += 1
            if vimp is None:
                vimp, vup, idx = ys[i][1], -ys[i + 1][1], i + 1
    if vimp is None:
        return None, None, None, 0
    apex = min(r[0] for r in ys[idx:])
    ground = ys[idx][0]
    return vimp, vup, ground - apex, flips


def main():
    res = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for tag, fix in (("A(修前)", False), ("B(修后)", True)):
            info, pl, ys = run_arm(pg, fix)
            vimp, vup, apex, flips = bounce(ys, pl.get("groundContactAt", GROUND_Y - 10))
            res[tag] = (vimp, vup, apex, flips)
            print("[%s] setup=%s place=%s 子步采样=%d" % (tag, info, pl, len(ys)))
            if vimp is None:
                print("      ★ 全程 vy 没有「下→上」的翻转 ⇒ 一次都没弹")
                continue
            print("      第一跳：落地速度 vImp=%.2f px/s  反弹速度 vUp=%.2f px/s"
                  "  ⇒ vUp/vImp = %.3f（e=0.52）" % (vimp, vup, vup / vimp))
            print("      第一跳顶点高度 = %.2f px（理论 e²·h = %.1fpx）"
                  % (apex, 0.52 * 0.52 * DROP_H))
            print("      全程弹跳次数 = %d" % flips)
        br.close()

    print("\n== 结论 ==")
    for tag in ("A(修前)", "B(修后)"):
        v = res[tag]
        print("  %s：第一跳 vUp = %s px/s   顶点高度 = %s px   弹跳次数 = %s"
              % (tag, v[1], v[2], v[3]))
    A, B = res["A(修前)"], res["B(修后)"]
    # 判据 = 这轮探针存在的理由：「修前一次都不弹 / 修后按 e 弹」的对立。
    # （负对照：拿 R119 之前的基线跑，B 臂也会没有翻转 ⇒ FAIL，尺子有牙。）
    okA = A[0] is None
    okB = (B[0] is not None) and (0.45 <= B[1] / B[0] <= 0.60) and (B[2] >= 5.0)
    print("  A 臂「一次都不弹」        : %s" % okA)
    print("  B 臂「vUp/vImp∈[0.45,0.60] 且首跳≥5px」: %s" % okB)
    print("\n页面异常:", errs[:3] if errs else "无")
    ok = okA and okB and not errs
    print("R119H_ALL_OK: %s" % ok)
    return 0


if __name__ == "__main__":
    sys.exit(main())
