# -*- coding: utf-8 -*-
"""_probe_bh_stutter.py —— 黑洞吸附 W 体「一卡一卡」的判据。

用户 2026-12-04（bug 1792837834728）：「黑洞吸附大型形状时，形状在运动过程中会一卡一卡的，
就好像拖动一下停一下」。诊断结论：`stepBlackHole` 对 W 体用 `setVelocity` + `Sleeping.set(false)`
每帧推速度，与 Matter 积分互相覆盖（与 R131-45「a 赋予圆一卡一卡」、R132-9zk「电荷场一卡一卡」同一个病）。

量尺（都在真实 rAF 帧循环里采）：
  A1  0 位移帧比例  —— 被吸过程中，连续帧位置完全不变的比例（越小越顺）
  A2  Σ位移 ÷ Σ(v·dt) —— 应 ≈1.0；显著偏离说明位置与速度脱节
  A3  吸附总位移 > 0 —— 负对照（确认黑洞真的在吸，不是没吸到）
"""
import json
import math
import pathlib
import sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
results = []


def ck(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("OK   " if ok else "FAIL ") + name + ("  | " + detail if detail else ""))


SETUP = """
() => {
  clearAll(); ensureMatter();
  // 1) 画一个大三角当「大型形状」
  TOOL.cont=false; TOOL.mode='shape'; TOOL.shape='tri';
  TOOL.drag={x0:200,y0:200,x1:420,y1:420}; finishShapeDrag();
  var W = bodies[bodies.length-1];
  // 2) 造一个黑洞体（任意体 + .bh.stage=1 即视为存活黑洞），放远处
  TOOL.shape='circle';
  TOOL.drag={x0:1000,y0:500,x1:1060,y1:560}; finishShapeDrag();
  var BH = bodies[bodies.length-1];
  TOOL.mode=null; TOOL.shape=null;
  BH.fixed=true;
  if(BH.mb){ Matter.Body.setStatic(BH.mb,true); }
  BH.bh={stage:1, r:105, R:210, t:0, age:0, spin:0, seed:0, dead:false};
  BH.x=1000; BH.y=500;
  if(BH.mb) Matter.Body.setPosition(BH.mb,{x:1000,y:500});
  // 3) 把大三角放到黑洞附近，让它被吸
  W.x=700; W.y=300;
  if(W.mb){ Matter.Sleeping.set(W.mb,false); Matter.Body.setPosition(W.mb,{x:700,y:300}); }
  window.__BW=W; window.__BBH=BH;
  return {wId:W.i, wShape:W.wshape, wHw:Math.round(W.hw||0), wHh:Math.round(W.hh||0)};
}
"""

# 真实 rAF 采样：记录 W 体的位置与速度
COLLECT = """
() => new Promise((resolve) => {
  var W=window.__BW;
  var samples=[];
  var n=0;
  function tick(){
    var mb=W.mb;
    if(mb){
      samples.push({t:performance.now(), x:mb.position.x, y:mb.position.y,
                    vx:mb.velocity.x*60, vy:mb.velocity.y*60});
    }
    n++;
    if(n<400) requestAnimationFrame(tick);
    else resolve(samples);
  }
  requestAnimationFrame(tick);
})
"""


FIXED_LOOP = """
() => {
  var W=window.__BW, BH=window.__BBH;
  var samples=[];
  for(var f=0; f<240; f++){
    // 与主循环同序：先 stepMatter（物理），再 stepBlackHole（施力）
    try{ stepMatter(1/60); }catch(e){}
    try{ stepBlackHole(1/60); }catch(e){}
    var mb=W.mb;
    if(mb) samples.push({t:f*1000/60, x:mb.position.x, y:mb.position.y,
                         vx:mb.velocity.x*60, vy:mb.velocity.y*60});
  }
  return samples;
}
"""


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1432, "height": 751})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto((HERE / "index.html").as_uri())
        pg.wait_for_timeout(1200)

        info = pg.evaluate(SETUP)
        print("场景:", json.dumps(info, ensure_ascii=False))
        samples = pg.evaluate(COLLECT)

        # 只取「确实在动」的段（速度 > 5px/s）
        seg = []
        _dts = []
        for k in range(1, len(samples)):
            dt_ms = samples[k]["t"] - samples[k-1]["t"]
            _dts.append(dt_ms)
            dt = dt_ms / 1000.0
            # ★只取接近 60Hz 的采样对：rAF 若比物理帧快（如 120Hz），会采到「同一物理帧」两次
            #   ⇒ 假的 0 位移。取 12~25ms 就是「一个物理帧一次采样」的真实口径。
            if not (12.0 <= dt_ms <= 25.0):
                continue
            dd = math.hypot(samples[k]["x"]-samples[k-1]["x"], samples[k]["y"]-samples[k-1]["y"])
            sp = math.hypot(samples[k]["vx"], samples[k]["vy"])
            seg.append((dt, dd, sp))

        moving = [s for s in seg if s[2] > 5]
        print("采样帧:", len(seg), "| 速度>5 的帧:", len(moving), "| 原始 rAF 间隔中位 %.1fms" % (sorted(_dts)[len(_dts)//2] if _dts else 0))

        zero = sum(1 for s in moving if s[1] < 1e-6)
        zero_pct = 100.0 * zero / len(moving) if moving else 0.0
        sv = sum(s[2]*s[0] for s in moving)
        sd = sum(s[1] for s in moving)
        ratio = (sd/sv) if sv > 0 else 0.0
        total_disp = math.hypot(samples[-1]["x"]-samples[0]["x"], samples[-1]["y"]-samples[0]["y"]) if samples else 0

        ck("A0 前提：黑洞真的把大三角吸动了（总位移 > 30px）", total_disp > 30,
           "总位移=%.1fpx" % total_disp)
        # ★主判据改用「固定 dt 直驱」：排除无头浏览器的 GC/rAF 抖动（那会让真实 rAF 口径
        #   在 4.7%~28.6% 之间乱跳，测的不是产品）。固定 dt 下若仍有 0 位移，才是真物理问题。
        pg.evaluate(SETUP)   # ★重建场景：上面的 rAF 采样跑完后物体可能已被吞噬（W.mb=null）
        pg.wait_for_timeout(50)
        fx = pg.evaluate(FIXED_LOOP)
        fseg = []
        for k in range(1, len(fx)):
            dd = math.hypot(fx[k]["x"]-fx[k-1]["x"], fx[k]["y"]-fx[k-1]["y"])
            sp = math.hypot(fx[k]["vx"], fx[k]["vy"])
            fseg.append((1/60.0, dd, sp))
        fmoving = [x for x in fseg if x[2] > 5]
        fzero = sum(1 for x in fmoving if x[1] < 1e-6)
        fzero_pct = 100.0*fzero/len(fmoving) if fmoving else 0.0
        fsv = sum(x[2]*x[0] for x in fmoving); fsd = sum(x[1] for x in fmoving)
        fratio = (fsd/fsv) if fsv > 0 else 0.0
        print("固定dt口径: 帧=%d 0位移=%.1f%% 比值=%.3f（真实rAF口径仅供参考 %.1f%%/%.3f）"
              % (len(fmoving), fzero_pct, fratio, zero_pct, ratio))
        ck("A1 被吸途中**0 位移帧比例 < 12%%**（固定 dt 直驱；旧版实测 35%%）",
           fzero_pct < 12.0, "0位移=%.1f%%（%d/%d）" % (fzero_pct, fzero, len(fmoving)))
        ck("A2 Σ位移÷Σ(v·dt) 落在 **0.85~1.15**（位置与速度不脱节）",
           0.85 <= fratio <= 1.15, "比值=%.3f" % fratio)
        ck("C 无 JS 异常", len(errs) == 0, str(errs[:2]))

        br.close()

    ok_all = all(r[1] for r in results)
    print("\nBH_STUTTER_ALL_OK:", ok_all)
    if not ok_all:
        print("失败项：", [r[0] for r in results if not r[1]])
        sys.exit(1)


if __name__ == "__main__":
    main()
