# -*- coding: utf-8 -*-
"""_diag_r119c.py —— 给「人工验证清单」找一条**肉眼看得出来**的场景（A/B 双臂）

## 为什么要这一轮
`_diag_r119.py` 证明了修法在**接触层面**成立（撞击瞬间 80.02 → −41.61 = −0.52×80，ni 恒 [0,0]）。
但那用的是**滚动的球撞静止墙**：法向冲量过球心、对自转零力矩 ⇒ 自转不变 ⇒ 地面摩擦
立刻把「倒着走、正着转」的球搓回正转（滚动圆盘解析解 v_f = ((1/2)−e)/1.5·v₀ ≈ 0）。
⇒ **滚球撞墙的末态前后差不多**，肉眼看不出差别，不能拿来当用户的验证场景。

## 本轮要找的场景
被撞的一方是**自由体**（不贴地的滚动语义、自转从 0 开始）：
球的低速撞击冲量应当**整个传出去**（修前被 clawback 吃掉 ⇒ 对方几乎不动）。
用「球低速滚向自由方块」量**方块的位移**——这是末态绝对量，且不受球自转影响。

## 判据（唯一变量 window.__L.restFix）
- A 臂（restFix=false，修前）：方块位移应 ≈ 0（冲量被追回）
- B 臂（默认，修后）：方块位移应显著 > 0
两臂之差就是用户能看见的差别。**先把数拿出来，再写清单**（不许把「理论上」写进清单）。

末行 R119C_ALL_OK: True（双臂都取到样本即 True；结论看打印）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900
FLOOR_Y = 720

SETUP = r"""(arg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  window.__L={restFix:!!arg.fix,blk:null};
  // 自由方块（**不** setStatic）：坐在地面上，中心 (600,700)，半尺寸 30×20
  var bx=mkBoundary([[570,680],[630,680],[630,720],[570,720]],{shape:'rect',closed:true});
  window.__L.blk=bx;
  return {mw:!!MW,block:!!(bx&&bx.mb),staticByDefault:!!(bx&&bx.mb&&bx.mb.isStatic)};
}"""

KICK = r"""(arg)=>{
  var B=null;
  for(var i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];
  }
  if(!B)return {err:'no-ball'};
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:arg.vx/60,y:0});
  return {kicked:true,pos:[+B.mb.position.x.toFixed(1),+B.mb.position.y.toFixed(1)],
          blockX:+window.__L.blk.mb.position.x.toFixed(1)};
}"""

SAMPLE = r"""()=>{
  var B=null;
  for(var i=bodies.length-1;i>=0;i--){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')B=bodies[i];
  }
  var blk=window.__L.blk&&window.__L.blk.mb;
  return {bx:+(B?(B.mb.position.x):0).toFixed(2),
          bvx:+(B?(B.mb.position.x-B.mb.positionPrev.x)*240:0).toFixed(2),
          kx:+(blk?blk.position.x:0).toFixed(2),
          kvx:+(blk?(blk.position.x-blk.positionPrev.x)*240:0).toFixed(2)};
}"""


def run(pg, fix, wait_ms=7000):
    pg.goto(URL)
    pg.wait_for_timeout(900)
    info = pg.evaluate(SETUP, {"fix": fix})
    pg.evaluate("()=>{TOOL.mode='shape';TOOL.shape='circle';TOOL.armedKey='shape:circle';}")
    pg.mouse.move(300, FLOOR_Y - 42)
    pg.mouse.down()
    pg.mouse.move(300, FLOOR_Y - 18, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(1200)
    k = pg.evaluate(KICK, {"vx": 240})
    kx0 = pg.evaluate(SAMPLE)["kx"]
    minbvx = 0.0
    maxkvx = 0.0
    n = int(wait_ms / 50)
    for _ in range(n):
        pg.wait_for_timeout(50)
        s = pg.evaluate(SAMPLE)
        minbvx = min(minbvx, s["bvx"])
        maxkvx = max(maxkvx, s["kvx"])
    e = pg.evaluate(SAMPLE)
    return info, k, kx0, e, minbvx, maxkvx


def main():
    out = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for tag, fix in (("A(restFix=false,修前)", False), ("B(默认,修后)", True)):
            info, k, kx0, e, minbvx, maxkvx = run(pg, fix)
            d = e["kx"] - kx0
            out[tag] = d
            print("[%s] setup=%s" % (tag, info))
            print("     方块 x: %.2f → %.2f  ★位移 %+.2fpx（峰值 kvx=%.1f px/s）"
                  % (kx0, e["kx"], d, maxkvx))
            print("     球 末 x=%.2f  撞击后最小 bvx=%+.2f px/s" % (e["bx"], minbvx))
        br.close()

    a = out["A(restFix=false,修前)"]
    b = out["B(默认,修后)"]
    print("\n== 结论 ==")
    print("  修前方块位移 %+.2fpx  修后 %+.2fpx  ⇒ 差 %.1f 倍" % (a, b, (b / a) if a else float("inf")))
    print("\n页面异常:", errs[:3] if errs else "无")
    print("R119C_ALL_OK: %s" % (not errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
