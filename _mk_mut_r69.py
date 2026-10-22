# -*- coding: utf-8 -*-
"""_mk_mut_r69.py —— R69 守卫 `_verify_r69.py` 的打靶变异体（四具，红集两两不重叠）

  M-A `_mut_r69_arc_even.html` —— shapeArcPts 摘掉 R70 的奇数段强制（`|1` 删掉）
      ⇒ 90° 弧段数 21→20（偶数，扫过中点落在两段接缝上）
      ⇒ 期望红：A1/A2/A3（n==nexp 且 n%2==1 两条分量断）
  M-B `_mut_r69_no_q.html` —— collideBodies 白名单摘掉 `'q'`（R69③ 的核心改动）
      ⇒ q 回到「与 B/E 场一起整段排除」，穿过用户画的轨迹
      ⇒ 期望红：Q1/Q3（q 飞到 x≈1350 右墙才反弹）；Q2（I）仍绿（只摘 q）
  M-C `_mut_r69_cont_click.html` —— 12383 连续模式单击门改 `if(false&&TOOL.cont)`
      ⇒ 连续模式单击又落默认图形（R69④ 修掉的「一路点过去叠一串」回来了）
      ⇒ 期望红：C2（连点 3 下 Δn=3）；C1/C3/C4 仍绿
  M-D `_mut_r69_spring_weak.html` —— 弹簧对 W 体 setVelocity 的竖直分量 `fy/m*dt/60` → `/75`
      ⇒ 弹力通道竖直削弱 20% ⇒ 静态伸长 ×1.25 ≈ 21.7px
      ⇒ 期望红：S3（|ext−17.333|>2）；S2（自由落体不走弹簧通道）仍绿

★变异必须打对靶：每具锚点自检命中 == 1。变异体不入册但不许删（A/B 证据）。纯 LF 读写。
★变异体也必须验证它真的生效了（M-B 类教训：改了被每帧覆盖的行 ⇒ 全绿 ≠ 有牙）。
"""
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")

MUTS = [
    ("M-A", "_mut_r69_arc_even.html", [
     ("var sw=a1-a0,n=Math.max(20,Math.min(160,Math.ceil(Math.abs(sw)/0.09)))|1,pts=[],k;",
      "/* M-A：摘 R70 奇数段强制（|1）⇒ 90° 弧 20 段偶数，中点落在接缝上 */\n"
      "  var sw=a1-a0,n=Math.max(20,Math.min(160,Math.ceil(Math.abs(sw)/0.09))),pts=[],k;")]),
    ("M-B", "_mut_r69_no_q.html",
     [("var AK=(!A.kind||A.kind==='T'||A.kind==='W'||A.kind==='S'||A.kind==='q'||A.kind==='I');",
       "/* M-B：白名单摘 'q'——A 侧（还原 R69③ 之前 q 穿过用户轨迹的行为） */\n"
       "    var AK=(!A.kind||A.kind==='T'||A.kind==='W'||A.kind==='S'||A.kind==='I');"),
      ("var BK=(!B.kind||B.kind==='T'||B.kind==='W'||B.kind==='S'||B.kind==='q'||B.kind==='I');",
       "var BK=(!B.kind||B.kind==='T'||B.kind==='W'||B.kind==='S'||B.kind==='I');")]),
    ("M-C", "_mut_r69_cont_click.html", [
     ("if(TOOL.cont){if(flashHint)flashHint('连续模式·拖出形状才落体','cont');return;}",
      "if(false&&TOOL.cont){if(flashHint)flashHint('连续模式·拖出形状才落体','cont');return;}")]),
    ("M-D", "_mut_r69_spring_weak.html", [
     ("Matter.Body.setVelocity(h.mb,{x:mv.x+fx/m*dt/60,y:mv.y+fy/m*dt/60});",
      "/* M-D：竖直弹力分量削弱 20%（/60→/75）⇒ 静态伸长 ×1.25 */\n"
      "    Matter.Body.setVelocity(h.mb,{x:mv.x+fx/m*dt/60,y:mv.y+fy/m*dt/75});")]),
]


def main():
    with open(BASE, "r", encoding="utf-8", newline="") as f:
        src = f.read()
    bad = False
    for tag, name, reps in MUTS:
        if isinstance(reps, tuple):
            reps = [reps]
        out = src
        ok = True
        for old, new in reps:
            n = out.count(old)
            if n != 1:
                print("  !! %s 锚点命中 %d 次（必须 == 1）：%r… ⇒ 该具不生成" % (tag, n, old[:60]))
                ok = False
                break
            out = out.replace(old, new)
        if not ok:
            bad = True
            continue
        p = os.path.join(os.path.dirname(BASE), name)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(out)
        print("  OK  %-28s %d 字节（%+d）"
              % (name, len(out.encode("utf-8")),
                 len(out.encode("utf-8")) - len(src.encode("utf-8"))))
    if bad:
        print("\nMUT_R69_ALL_OK: False")
        return 1
    print("\nMUT_R69_ALL_OK: True")
    return 0


if __name__ == "__main__":
    sys.exit(main())
