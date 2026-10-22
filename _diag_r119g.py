# -*- coding: utf-8 -*-
"""_diag_r119g.py —— 找一条**自然手势**就能分辨的验证场景：滚球撞静止球（球-球对）

## 动机
`_diag_r119d.py` 已经拿到干净曲线（A 臂 8..110px/s 完全无反弹、≥130 正常；B 臂全区间 0.52），
但那是**撞静态墙**的隔离台，用户手动做不出来。要写「人工验证清单」就得找一条**用户能复现**的：
  · 不需要改重力/不需要控制速度到某个数值；
  · 差别是**末态、绝对量**（被撞球滚出去多远），不是瞬时读数。

## 场景
两枚圆并排躺在地面上（默认重力、默认 μ=0.08），球1 以低速滚向球2（正面、共线）。
- 修前（A 臂，e_eff≈0）：球-球对退化为**完全非弹性** ⇒ 球2 被带走的速度 ≈ 0.50·v撞击
- 修后（B 臂，e_eff=0.52）：标准弹性冲量 ⇒ 球2 ≈ **0.76·v撞击**（等质量 (1+e)/2）
并且本产品 R115 之后**删掉了滚动摩擦**（MEMORY §2.2）⇒ 被撞球会一直滚下去 ⇒
「滚出去多远」随时间的差被放大（末态绝对量，判据形态学友好）。

## 取数（原子口径）
逐子步记两球的 (position−positionPrev)×240：
- `vImp`  = 球2 起动的**前一子步**球1 的速度（= 撞击速度，原子取数，不猜）
- `vOut`  = 球2 起动后的最大速度
- 比值 `vOut/vImp` 就是这一对的等效恢复系数口径（等质量时为 (1+e)/2）
- 末态再记球2 的位移（4s 后），作为「用户肉眼比一比」的量

## 判据（唯一变量 window.__L.restFix）
- A 臂 vOut/vImp ≈ 0.50（±0.06）且 < B 臂
- B 臂 vOut/vImp ≈ 0.76（±0.06）
末行 `R119G_ALL_OK` = 两臂都取到样本。
"""
import os
import sys

from playwright.sync_api import sync_playwright

HTML = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html")
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900
FLOOR_Y = 720
KICK_V = int(sys.argv[2]) if len(sys.argv) > 2 else 175
WAIT_MS = 4200

SETUP = r"""(arg)=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  wipe();
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  window.__L={restFix:!!arg.fix,tr:[],hooked:false,b1:null,b2:null};
  return {mw:!!MW,grav:MW.engine.gravity.y*1000};
}"""

DRAW = r"""()=>{TOOL.mode='shape';TOOL.shape='circle';TOOL.armedKey='shape:circle';}"""

REG = r"""()=>{
  var cs=[];
  for(var i=0;i<bodies.length;i++){
    if(bodies[i].kind==='W'&&bodies[i].wshape==='circle')cs.push(bodies[i]);
  }
  if(cs.length<2)return {err:'need-2-circles',n:cs.length};
  window.__L.b1=cs[0];window.__L.b2=cs[1];
  if(!window.__L.hooked){
    window.__L.hooked=true;
    Matter.Events.on(MW.engine,'beforeUpdate',function(){
      var a=window.__L.b1,b=window.__L.b2;
      if(!a||!b||!a.mb||!b.mb)return;
      window.__L.tr.push([+(a.mb.position.x).toFixed(2),
                          +((a.mb.position.x-a.mb.positionPrev.x)*240).toFixed(2),
                          +(b.mb.position.x).toFixed(2),
                          +((b.mb.position.x-b.mb.positionPrev.x)*240).toFixed(2)]);
    });
  }
  window.__L.tr.length=0;
  return {n:cs.length,r1:cs[0].rad,r2:cs[1].rad,
          p1:+cs[0].mb.position.x.toFixed(1),p2:+cs[1].mb.position.x.toFixed(1),
          s1:!!cs[0].mb.isSleeping,s2:!!cs[1].mb.isSleeping};
}"""

KICK = r"""(arg)=>{
  var a=window.__L.b1,b=window.__L.b2;
  if(!a||!b)return {err:'no-pair'};
  Matter.Sleeping.set(b.mb,false);          // 唤醒靶球：修复的门控把 isSleeping 当静态（见函数头注释）
  Matter.Sleeping.set(a.mb,false);
  Matter.Body.setVelocity(a.mb,{x:arg.v/60,y:0});
  return {ok:true};
}"""


def run_arm(pg, fix):
    pg.goto(URL)
    pg.wait_for_timeout(900)
    info = pg.evaluate(SETUP, {"fix": fix})
    pg.evaluate(DRAW)
    pg.mouse.move(300, FLOOR_Y - 22)          # 球1
    pg.mouse.down()
    pg.mouse.move(300, FLOOR_Y - 2, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(400)
    pg.evaluate(DRAW)
    pg.mouse.move(560, FLOOR_Y - 22)          # 球2（静止靶）
    pg.mouse.down()
    pg.mouse.move(560, FLOOR_Y - 2, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(1500)                 # 让两球落定（也顺便检验「睡着」会不会遮掉修复）
    reg = pg.evaluate(REG)
    pg.evaluate(KICK, {"v": KICK_V})
    pg.wait_for_timeout(WAIT_MS)
    tr = pg.evaluate("()=>window.__L.tr")
    return info, reg, tr


def analyse(tr):
    """返回 (撞击速度, 出射速度, 末位移)"""
    vimp = None
    hit = None
    for i in range(len(tr) - 1):
        if tr[i][3] == 0 and tr[i + 1][3] != 0:      # 球2 起动的那个子步
            vimp = tr[i][1]
            hit = i
            break
    if vimp is None:
        return None, None, None
    vout = 0.0
    for r in tr:
        if abs(r[3]) > abs(vout):
            vout = r[3]
    x2_0 = tr[0][2]
    x2_e = tr[-1][2]
    return vimp, vout, x2_e - x2_0, hit, tr


def main():
    res = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for tag, fix in (("A(修前)", False), ("B(修后)", True)):
            info, reg, tr = run_arm(pg, fix)
            vimp, vout, d, hit, tr = analyse(tr)
            res[tag] = (vimp, vout, d)
            print("[%s] setup=%s\n      球对=%s  子步采样=%d" % (tag, info, reg, len(tr)))
            if vimp is None:
                print("      ★ 没抓到球2 起动 —— 撞击没发生（球1 没够着 / 睡着了）")
            else:
                print("      撞击速度 vImp=%.1f px/s  球2 出射 vOut=%.1f px/s"
                      "  ⇒ vOut/vImp = %.3f（等质量 (1+e)/2；e=0.52 ⇒ 0.760）"
                      % (vimp, vout, vout / vimp))
                print("      球2 末位移 = %+.1f px（%.1fs）" % (d, WAIT_MS / 1000.0))
                print("      --- 撞击窗口原始轨迹 [球1.x, 球1.vx, 球2.x, 球2.vx] ---")
                for i in range(max(0, hit - 3), min(len(tr), hit + 14)):
                    print("        #%-4d %s%s" % (i, tr[i], "   <== 起动" if i == hit + 1 else ""))
        br.close()

    a = res["A(修前)"]
    b = res["B(修后)"]
    print("\n== 结论 ==")
    if a[0] and b[0]:
        print("  修前 vOut/vImp = %.3f   修后 = %.3f  ⇒ 修后球2 被推快 %.2f 倍"
              % (a[1] / a[0], b[1] / b[0], (b[1] / b[0]) / (a[1] / a[0])))
        print("  球2 末位移：修前 %+.1fpx  修后 %+.1fpx  ⇒ 多滚 %.1fpx"
              % (a[2], b[2], b[2] - a[2]))
    print("\n页面异常:", errs[:3] if errs else "无")
    ok = (a[0] is not None) and (b[0] is not None) and not errs
    print("R119G_ALL_OK: %s" % ok)
    return 0


if __name__ == "__main__":
    sys.exit(main())
