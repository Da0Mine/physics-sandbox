# -*- coding: utf-8 -*-
"""_diag_r105z.py —— 量「探针 D1 的陈旧坐标 vs 铰链端点实际漂移」。

背景：裸跑 `_probe_r102.py` 三次 = 绿/红/红 ⇒ D1 本身 **flaky**，此前「单次绿 vs 单次红」
推出的「回归在 R105 窗口」不成立（方法错：对 flaky 判据单次 A/B 无效）。
真探针的 D1 时序（_probe_r102.py 第 320 行附近）逐字是：
    hp = C_READ["pos"]            ← 立刻读（无等待、无 refresh）
    mouse.move(hp); down; up; wait 120
    mouse.move(hp); down; up; wait 400
两次点击**都用这个陈旧 hp**。而 `springDisconnectAtPoint` 要求落点在**当前**已锚端点
SPR_PAD=15px 内。所以只要铰链端点在「读 hp」到「第二次抬手」之间漂出 15px，D1 必红。

本文件只做一件事：把 e0/e1/anc/以及 dmin=|hp−已锚端点| 逐帧打出来，看漂移速度与量级，
并对比 R105 前后基线 —— 判定 D1 是「产品回归」还是「探针用了陈旧坐标（仪器缺陷）」。

用法：D:/python3.12.1/python.exe _diag_r105z.py [基线.html]
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _probe_r102 as P          # ★逐字复用它的 C_SETUP / C_STEP / C_READ
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R105z 老化量测（D1 陈旧坐标）   基线 = %s" % HTML)

# 逐帧采样：记录 e0/e1/anc/cur/睡没睡，以及 hp 到每个已锚端点的距离。
# ★anyEndPoint(i) 是 product 的「端点世界坐标」取法（springDisconnectAtPoint 用的同一个），
#   不是 e0/e1 字段本身 —— 这样量到的就是判据真正看的那个东西。
SAMP_START = r"""(hp)=>{
  window.__samp=[];
  var t0=performance.now();
  function tick(){
    var H=window.__R102.H;
    if(!H){window.__samp.push({gone:1});return;}
    var d=[null,null],ends=[null,null];
    for(var i=0;i<2;i++){
      if(!H.anc[i])continue;
      var e=anyEndPoint(H,i);
      ends[i]=[+e.x.toFixed(3),+e.y.toFixed(3)];
      d[i]=+Math.hypot(e.x-hp[0],e.y-hp[1]).toFixed(3);
    }
    var dm=null;
    if(d[0]!=null&&d[1]!=null)dm=Math.min(d[0],d[1]);
    else if(d[0]!=null)dm=d[0]; else if(d[1]!=null)dm=d[1];
    window.__samp.push({t:+(performance.now()-t0).toFixed(1),
      e0:[+H.e0.x.toFixed(2),+H.e0.y.toFixed(2)],
      e1:[+H.e1.x.toFixed(2),+H.e1.y.toFixed(2)],
      cur:(H.cur==null?null:+H.cur.toFixed(2)),
      ends:ends,dm:dm,
      anc:[!!H.anc[0],!!H.anc[1]],
      slp:!!(H.mb&&H.mb.isSleeping),
      hx:+H.x.toFixed(2),hy:+H.y.toFixed(2)});
    if(window.__samp.length<160)requestAnimationFrame(tick);
    else window.__sampDone=1;
  }
  requestAnimationFrame(tick);
  return 'sampling';}"""


def dump(samp, label, every=10):
    print("\n---- %s（%d 帧）----" % (label, len(samp)))
    print("   %-7s %-16s %-16s %-8s %-7s %-6s %-6s" %
          ("t(ms)", "e0", "e1", "cur", "dmin", "anc", "slp"))
    for i, r in enumerate(samp):
        if i % every and i != len(samp) - 1:
            continue
        print("   %-7s %-16s %-16s %-8s %-7s %-6s %-6s" %
              (r.get("t"), str(r.get("e0")), str(r.get("e1")), r.get("cur"),
               r.get("dm"), "".join("1" if a else "0" for a in r.get("anc", [])),
               "S" if r.get("slp") else "-"))


def main():
    s = Suite(viewport=(1400, 900), html=HTML)
    with s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        # ---- 逐字重放探针 D1 的夹具（C_SETUP → C_STEP(A) → C_STEP(B)）----
        pg.evaluate(P.C_SETUP, dict(ax=500, ay=400, ah=30, bx=700, by=400, bh=30))
        r1 = pg.evaluate(P.C_STEP, dict(onto="A"))
        r2 = pg.evaluate(P.C_STEP, dict(onto="B"))
        read = pg.evaluate(P.C_READ)
        hp = read["pos"]
        print("C1=%s C2=%s" % (r1, r2))
        print("★ hp（探针就是在这个时刻读的，之后再不更新）= %s   同步读数=%s" % (hp, read))

        # 立刻开始逐帧采样（下一帧起，尽量贴近探针的「立刻点击」）
        pg.evaluate(SAMP_START, hp)

        # 探针时序：立刻两次点击（每次 down/up + 120ms）
        import time
        t0 = time.time()
        pg.mouse.move(hp[0], hp[1]); pg.mouse.down(); pg.mouse.up()
        pg.wait_for_timeout(120)
        t_mid = (time.time() - t0) * 1000
        pg.mouse.move(hp[0], hp[1]); pg.mouse.down(); pg.mouse.up()
        t_end = (time.time() - t0) * 1000
        pg.wait_for_timeout(400)
        print("   墙钟：第一次抬手后 %.0fms，第二次抬手后 %.0fms（探针从此处读 C_READ）"
              % (t_mid, t_end))

        after = pg.evaluate(P.C_READ)
        print("   末读数 = %s   （D1 判据：至少一端 null）" % after)

        # 等采样跑完（160 帧 ≈ 2.7s）
        for _ in range(60):
            if pg.evaluate("()=>!!window.__sampDone"):
                break
            pg.wait_for_timeout(100)
        samp = pg.evaluate("()=>window.__samp||[]")
        dump(samp, "逐帧老化（每 10 帧一行，末帧必打）")

        dms = [r["dm"] for r in samp if r.get("dm") is not None]
        if dms:
            print("\n★ dmin 起点=%.2fpx  最小=%.2fpx  最大=%.2fpx  （SPR_PAD=15px）"
                  % (dms[0], min(dms), max(dms)))
            # 第一次越过 15px 的时刻（探针需要它一直 <=15 才能解）
            over = next((r["t"] for r in samp if r.get("dm") is not None and r["dm"] > 15), None)
            print("★ 首次 dmin > 15px 的帧时刻 = %s ms" % over)
        else:
            print("\n★ 无已锚端点读数 —— anc 全空？")

        s.chk("Z1 夹具建成（C1 吸 A、C2 吸 B）",
              r1.get("anc0") == "A" and r2.get("anc1") == "B", "%s %s" % (r1, r2))
        s.chk("Z2 页面无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))

    print("\nDIAG_R105Z_ALL_OK:", not s.failed, "| failed =", s.failed)


if __name__ == "__main__":
    main()
