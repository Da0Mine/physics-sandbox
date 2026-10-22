# -*- coding: utf-8 -*-
"""_diag_r143p_shape.py —— ④「越摆越快」第三次测量：**只看那个形状自己的运动**。

用户第十批第三次追问（逐字）：
> 「那个越摆越快**你别光看摆啊，你得看下面的那个形状的运动啊**，
>   它运动的**越来越明显**啊」

⇒ 前两次我量的是「摆」（杆/系统的机械能），这次**照用户指定的量法来**：
   量**画笔形状自己**的运动幅度包络 —— 它每摆一个周期的**折返点**（离摆动中心的距离极值）
   与**转角逐**。

口径（可复现，不是口述）：
  1. **真回放**：拿用户录屏 `rec_2026-10-16-05-26-06.json` 的 `init` 喂给产品自己的 `scnBuild`；
     ★录屏帧里**没有 `stt`** ⇒ 按 `init.bs[i].fx` 手工补回 `fixed` + `setStatic(true)`
       （逐字照抄录屏语义；不补的话横梁会掉下来，整组落地）。
  2. 页面内 **rAF** 采样 `(t, x, y, th)`，采样与物理同帧，不留帧缝。
  3. Python 侧取半径 `r = |pos − 时间平均中心|` 的**局部极大**（折返点，带最小间距去抖），
     报每个折返点的 `r`；再报 `th` 的每周期峰峰幅度。
  4. ★★**阳性对照（这条才有资格让"没增长"这句话成立）**：同一个量法再跑一遍**故意注能**的
     那一次（每帧把画笔体速度乘 `1.001`），如果包络**不涨**，说明是**尺子瞎了**、不是产品没问题。
     只有「注能那次涨、原样那次不涨」，才叫量出结论。

用法：`python _diag_r143p_shape.py [html] [秒数]`
末行：`R143P_SHAPE_MEASURED: True`
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

REC = r"D:/111临时文件/rec_2026-10-16-05-26-06.json"
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
SECS = int(sys.argv[2]) if len(sys.argv) > 2 else 20

if not os.path.exists(REC):
    print("!! 找不到录屏 %s" % REC)
    print("R143P_SHAPE_MEASURED: False")
    sys.exit(1)

d = json.load(io.open(REC, encoding="utf-8"))
INIT = d["init"]
META = d.get("meta") or {}

# ★★R143-p 保真修正：录屏的 `meta` 里有 `W/H`（**用户当时的画布尺寸**）—— 我要用它，
#   不能用我自己的默认视口。第一版我用了 1400×900，而录屏是 **1432×751**：
#   画布尺寸决定**世界边界（墙）的位置**，而「摆到多大」正是被墙限制的
#   ⇒ 那等于**换了个世界**去量同一个现象。实测线索：同一段录屏，我的世界量出
#   `摆动中心 (685.4, 364.7)`、和录屏里物体自身的尺度对不上（画笔体 hw=181/hh=134.5）。
_VW = int(META.get("W") or 1400)
_VH = int(META.get("H") or 900)

# `boost` = 阳性对照用：每帧把画笔体速度乘这个数（1.0 = 原样）
LOAD = r"""([fr,boost])=>{
  window.__FR=fr;window.__BOOST=boost;
  TIME_SCALE=1;
  PHYS_MODE=fr.mode||'uni';
  if(typeof GRAV!=='undefined'&&fr.g)GRAV=fr.g;
  scnBuild(fr);
  /* ★夹具说明：录屏帧没有 `stt`（通用状态包只在存档帧里写）⇒ `scnPhys` 写不回 `B.fixed`
     ⇒ 横梁丢「固定」、整组掉地。按录屏记录手工补回。 */
  var fxF=[];
  for(var q=0;q<(fr.bs||[]).length;q++){var rc=fr.bs[q];if(rc&&rc.fx)fxF.push(rc.i);}
  for(var m2=0;m2<bodies.length;m2++){
    var bb=bodies[m2];
    if(bb&&!bb.dead&&fxF.indexOf(m2)>=0){bb.fixed=true;if(bb.mb)Matter.Body.setStatic(bb.mb,true);}
  }
  /* 画笔形状 = 顶点最多的那个 W 体 */
  var B=null,best=-1;
  for(var i=0;i<bodies.length;i++){
    var b=bodies[i];
    if(b.dead||b.kind!=='W')continue;
    var n=(b.pts||[]).length;
    if(n>best){best=n;B=b;}
  }
  window.__PB=B;window.__SAM=[];window.__ON=false;
  function tick(){
    var B2=window.__PB;
    if(window.__ON&&B2&&!B2.dead){
      if(window.__BOOST>1&&B2.mb){
        /* ★★阳性对照必须**真的注能** —— 这条我改了三版，如实记下来：
           ① 只用 `Body.setVelocity(v*k)`（k=1.001）⇒ 读数 -0.6%（**持平**，不涨）。
           ② 加「位置沿运动方向外推」，但用 `Body.setPosition(pos)`（**默认 `updateVelocity=false`**）
              ⇒ 读数 0.953（还是持平）。★真因就在这个默认值上：Matter 0.20 的 `setPosition` 在
              `updateVelocity=false` 时会把 `positionPrev` **一起搬**，于是 `velocity = position − positionPrev`
              **一点没变** —— 我等于只是把整个体平移了一下，约束求解器当场拉回去。
           ③ 正确写法 = `Body.setPosition(mb, target, true)`（`updateVelocity=true`）⇒ 外推量才真的
              变成速度。本支就是 ③。
           ★这一步是「**代理动作 ≠ 用户动作**」的近亲：我以为我在注能，其实我什么都没做。 */
        var mb=B2.mb;
        Matter.Body.setVelocity(mb,{x:mb.velocity.x*window.__BOOST,y:mb.velocity.y*window.__BOOST});
        Matter.Body.setAngularVelocity(mb,mb.angularVelocity*window.__BOOST);
        if(mb.positionPrev&&mb.position){
          var dx=mb.position.x-mb.positionPrev.x, dy=mb.position.y-mb.positionPrev.y;
          var f=window.__BOOST-1;
          Matter.Body.setPosition(mb,{x:mb.position.x+dx*f,y:mb.position.y+dy*f},true);
        }
      }
      window.__SAM.push([+(performance.now()/1000).toFixed(3),
                         +B2.x.toFixed(3),+B2.y.toFixed(3),+(B2.th||0).toFixed(5)]);
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  return {ok:true,nv:(B&&B.pts)?B.pts.length:0,mass:(B&&B.mb)?B.mb.mass:null,
          fixed:fxF, x:B&&B.x, y:B&&B.y,
          nbody:bodies.filter(function(z){return z&&!z.dead;}).length};
}"""


def peaks(ts, ys, min_gap_s=0.5):
    """局部极大（折返点）。min_gap_s 去抖，避免数值毛刺被当成折返。"""
    out = []
    for i in range(1, len(ys) - 1):
        if ys[i] >= ys[i - 1] and ys[i] > ys[i + 1]:
            if out and (ts[i] - out[-1][0]) < min_gap_s:
                if ys[i] > out[-1][1]:
                    out[-1] = (ts[i], ys[i])
                continue
            out.append((ts[i], ys[i]))
    return out


def analyse(rows):
    if len(rows) < 30:
        return None
    ts = [r[0] for r in rows]
    xs = [r[1] for r in rows]
    ys = [r[2] for r in rows]
    th = [r[3] for r in rows]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    rr = [((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 for x, y in zip(xs, ys)]
    pk = peaks(ts, rr)
    # 转角每周期峰峰：按折返点把时间切成段，段内取 th 的峰峰
    thamp = []
    bounds = [t for t, _ in pk]
    for i in range(len(bounds) - 1):
        seg = [th[k] for k in range(len(ts)) if bounds[i] <= ts[k] < bounds[i + 1]]
        if len(seg) >= 4:
            thamp.append(max(seg) - min(seg))
    return {"dur": ts[-1] - ts[0], "cx": cx, "cy": cy,
            "peaks": pk, "thamp": thamp, "n": len(rows)}


def show(tag, a):
    print("  ── %s ──" % tag)
    if not a:
        print("     采样不足")
        return None, None, None
    print("     时长 %.1fs ｜ %d 帧 ｜ 摆动中心 (%.1f, %.1f)" % (a["dur"], a["n"], a["cx"], a["cy"]))
    pv = [round(p[1], 1) for p in a["peaks"]]
    print("     折返点幅度序列（%d 个）：%s" % (len(pv), pv))
    ta = [x for x in a["thamp"]]
    print("     每周期转角逐峰峰（rad，%d 个）：%s" % (len(ta), [round(x, 4) for x in ta]))
    q_pv = quarter_ratio(pv)
    q_th = quarter_ratio(ta)
    if q_pv:
        print("     ★方向性趋势比：折返幅度 %.3f（前 1/4 ÷ 后 1/4）｜ 转角幅度 %s"
              % (q_pv, ("%.3f" % q_th) if q_th else "n/a"))
    return pv, ta, q_pv


def quarter_ratio(vals):
    """★方向性趋势口径：**前四分之一均值 ÷ 后四分之一均值**。

    ★为什么不能再用 `max/min`：我第一版就是这个口径，**原样（明明在衰减 -25%）也读到 1.66** ——
      因为序列开头有一个起始瞬态（振幅还没建立），`max/min` 把"衰减"和"增长"混成同一个读数。
      ⇒ 判"涨/跌"只能看**方向**，不能看极值比。这是本探针第二次自己骗自己。
    """
    n = len(vals)
    if n < 8:
        return None
    k = max(2, n // 4)
    a = sum(vals[:k]) / k
    b = sum(vals[-k:]) / k
    if a <= 0:
        return None
    return b / a


def synth_check():
    """★量法自证（**不开浏览器**）：喂一条「折返幅度按固定比例增长」的合成位移序列，
    看 `analyse()` 认不认得出增长。这是「尺子的数学部分有没有牙」的独立证据，
    与页面内那条阳性对照互补（一条查数学、一条查采样通道）。"""
    import math
    rows = []
    for i in range(2400):
        t = i / 120.0
        # 每秒振幅 ×1.05（12 秒后约 1.05^12 = 1.80 倍），摆频 1Hz
        amp = 200.0 * (1.05 ** t)
        rows.append([t, 700 + amp * math.sin(2 * math.pi * t), 400.0, 0.0])
    a = analyse(rows)
    pv = [p[1] for p in a["peaks"]] if a else []
    if len(pv) < 8:
        return None
    return {"n": len(pv), "ratio": quarter_ratio(pv),
            "maxmin": max(pv) / max(1e-9, min(pv))}


def main():
    print("=" * 78)
    print(" ④ 只量「那个形状自己」的运动包络 ｜ 产品=%s ｜ 录屏=%s" % (HTML, os.path.basename(REC)))
    print("=" * 78)

    # ── 先做「量法自证」（纯数学，不用浏览器）────────────────────────────
    syn = synth_check()
    print("  ── 量法自证（合成信号：振幅每秒 ×1.05）──")
    if syn:
        print("     折返点 %d 个 ｜ ★方向性趋势比（前 1/4 ÷ 后 1/4）= %.2f（≥1.15 才算认得出增长）"
              % (syn["n"], syn["ratio"]))
        print("     （顺带报 max/min = %.2f —— 这个口径遇到衰减也会给 >1，别拿它判涨跌）"
              % syn["maxmin"])
    else:
        print("     合成信号都没认出折返点 ⇒ 量法本身有问题")

    with Suite(html=HTML, viewport=(_VW, _VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        # ── 原样跑 ────────────────────────────────────────────────────
        st = pg.evaluate(LOAD, [INIT, 1.0])
        print("  装载：物体 %s 个 ｜ 画笔形状顶点 %s ｜ m=%.4f ｜ 补回的 fixed 下标=%s ｜ 起点 (%.1f,%.1f)"
              % (st["nbody"], st["nv"], st["mass"] or 0, st["fixed"], st["x"], st["y"]))
        pg.evaluate("()=>{window.__SAM=[];window.__ON=true;}")
        pg.wait_for_timeout(SECS * 1000)
        base = pg.evaluate("()=>{window.__ON=false;return window.__SAM;}")
        a0 = analyse(base)
        pv0, ta0, q0 = show("原样（产品的真实行为）", a0)

        # ── 阳性对照：剂量-响应扫描 ──────────────────────────────────
        #   为什么要扫而不是挑一个数：**注能量的大小必须是"我能控制的已知量"**，
        #   然后看"读数有没有跟着动"。扫出来若"注入越大 ⇒ 趋势比越大"，才算证明了尺子对能量有响应。
        #   ★单支对照曾两次做成**假持平**（setPosition 漏了 updateVelocity=true，见 LOAD 那段），
        #     所以这里一次扫三档，任何一档涨起来就说明通道通了。
        ctrl = {}
        for k in (1.002, 1.006, 1.015):
            pg.evaluate(LOAD, [INIT, k])
            pg.evaluate("()=>{window.__SAM=[];window.__ON=true;}")
            pg.wait_for_timeout(int(SECS * 1000 * 0.7))
            z = pg.evaluate("()=>{window.__ON=false;return window.__SAM;}")
            az = analyse(z)
            pvz, _, qz = show("阳性对照 k=%.3f（每帧速度 ×k + 位置外推）" % k, az)
            ctrl[k] = qz

        best_k = max(ctrl, key=lambda k: (ctrl[k] if ctrl[k] else 0)) if ctrl else None
        q1 = ctrl.get(best_k) if best_k else None

        print("")
        if not (q0 and q1 and syn):
            print("  ★★判读：采样不足 ⇒ 不做结论")
        else:
            syn_ok = syn["ratio"] >= 1.15
            ctrl_growth = q1 >= 1.15
            plain_decay = q0 <= 0.90
            print("  ★★判读（这三条才是结论的牙；口径 = **方向性趋势比**，不是 max/min）：")
            print("     ① 数学部分：合成增长信号 ⇒ 趋势比 %.2f（≥1.15 才算认得出）→ %s"
                  % (syn["ratio"], "OK" if syn_ok else "×"))
            print("     ② 采样通道：剂量-响应 ｜ %s"
                  % (" ｜ ".join("k=%.3f→%s" % (k, ("%.3f" % ctrl[k]) if ctrl[k] else "n/a")
                                for k in sorted(ctrl))))
            print("        最好那档 k=%.3f ⇒ 趋势比 %.3f（≥1.15 才算认得出）→ %s"
                  % (best_k, q1, "OK" if ctrl_growth else "×"))
            print("     ③ 原样（产品的真实行为）⇒ 折返幅度趋势比 %.3f ｜ 转角幅度趋势比 %.3f"
                  % (q0, quarter_ratio(ta0) or 0))
            if syn_ok and ctrl_growth and plain_decay:
                print("     ⇒ 量法**有判别力**（①②都认得出上涨）且原样是**下跌**（%.3f < 0.90）"
                      % q0)
                print("       ⇒「那个形状的运动不但在衰减、而且是单调衰减」这句话**成立**。")
            else:
                print("     ⇒ ★★量法**没通过自证**（数学部分 %s ｜ 采样通道 %s）"
                      % ("OK" if syn_ok else "×", "OK" if ctrl_growth else "×"))
                print("        ⇒「原样在衰减」这句只能作参考、不能当结论。（如实标注，不假装它灵。）")
        print("\n  页内异常：%s" % (s.pageerrors[:3] or "无"))
        print("R143P_SHAPE_MEASURED: True")


if __name__ == "__main__":
    main()
