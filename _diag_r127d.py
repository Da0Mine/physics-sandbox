# -*- coding: utf-8 -*-
"""_diag_r127d.py —— **定位仪器（不入册）**：R127 后「弧自由落体停稳吸附」（r72-G）到底怎么了

## 现象（`_core_r127.log` vs `_core_r126.log`）
`_probe_r72.py` 的 G 组由 PASS 转 FAIL：

    pre   : _snapped=**True**  倾角 **0.002** rad  墨迹下缘 719.90（地面 720）⇒ 吸附成功
    R127 后: _snapped=**False** 倾角 **-3.142** rad 墨迹下缘 721.09 ⇒ 没吸附，且**整个翻过来了**

R127 只改**复合体**（`segCompound`：arc/trough/tub/ring + 开链笔画）的惯量。G 组夹具用的正是
**arc**，它的 `lam` 由 **0.0434 → 1.0** ⇒ 惯量**放大 23 倍**。所以先要问清：

## 本文件回答三个问题（都不是「怎么改绿」，而是「到底发生了什么」）
  Q1 时间线：弧落地后怎么从 0.35 rad 走到 −π？什么时候慢到够资格被吸附（`|v|<0.5px/子步`）？
     那一刻 `snapWToGround` 的三道门（**够近 gap≤20px / 够平 局部切线≤9° / 仅开链**）卡在哪道？
  Q2 **正对照**：把弧**不倾斜**放到离地 15px（两道门都满足）⇒ 吸附**还灵不灵**？
     —— 灵 ⇒ **功能本身没坏**，变的只是「高空斜落」这一个场景的落点；
        不灵 ⇒ 那才是功能回归。
  Q3 直接**单测那道门**：同样 gap，把倾角从 0 换到 0.35 rad ⇒ 返回值必须从 True 变 False
     （证明「够平」门还有分辨力，不是被 R127 顺手弄哑了）。

★本文件**不入册**：末行只报 `R127D_DONE`（**不带** `ALL_OK`，避免被 `_reg_all.sh` 的 `verdict()`
  当成守卫 —— 它是来「取证」的，不是来「判绿」的）。按纪律：定位仪器不入册但**不许删**。

用法：D:/python3.12.1/python.exe _diag_r127d.py [基线.html]
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


# ---- 采样器：每 12 个子步（0.05 模拟秒）一行，含「三道门」的输入量 ----
ARM = r"""(arg)=>{
  if(!window.__D){
    window.__D={rows:[],on:false};
    Matter.Events.on(MW.engine,'afterUpdate',function(){
      var D=window.__D;
      if(!D||!D.on||!D.B||D.B.dead)return;
      if((D.k=(D.k||0)+1)%12)return;                 // 抽稀：每 12 子步一行
      var B=D.B,m=B.mb; if(!m)return;
      var wp=bndPts(B),n=wp.length,i,lo=-1e9,li=0;
      for(i=0;i<n;i++)if(wp[i][1]>lo){lo=wp[i][1];li=i;}
      // ★与 snapWToGround 逐字同款地算「最低点处局部切线折到 (-90,90] 之后」的角度
      var pa,pb;
      if(li===0){pa=wp[0];pb=wp[1];}
      else if(li===n-1){pa=wp[n-2];pb=wp[n-1];}
      else {pa=wp[li-1];pb=wp[li+1];}
      var d=Math.atan2(pb[1]-pa[1],pb[0]-pa[0]);
      while(d>Math.PI/2)d-=Math.PI;
      while(d<=-Math.PI/2)d+=Math.PI;
      D.rows.push({t:+((performance.now()-D.t0)/1000).toFixed(3),
        th:+m.angle.toFixed(3),
        sp:+Math.hypot(m.velocity.x,m.velocity.y).toFixed(3),   // px/子步（吸附门是 <0.5）
        gap:+(groundY-(lo+BND_INK)).toFixed(2),
        ddeg:+(d*180/Math.PI).toFixed(1),
        sn:B._snapped?1:0});
    });
  }
  clearAll(); GRAV=2600;
  var r=shapeArcPts(700,200,140,90,0.35,Math.PI-0.35);
  var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
  if(!B||!B.mb)return {err:'no-body'};
  if(arg.mode==='drop'){
    Matter.Body.setAngle(B.mb,0.35); B.th=0.35;
  }else{
    // 摆到「墨迹下缘 = 地面 − arg.h」并清零速度（角度 = arg.tilt）
    var wp=bndPts(B),i,lo=-1e9;
    for(i=0;i<wp.length;i++)if(wp[i][1]>lo)lo=wp[i][1];
    Matter.Body.setAngle(B.mb,arg.tilt);
    Matter.Body.setPosition(B.mb,{x:B.mb.position.x,y:B.mb.position.y+((groundY-arg.h)-(lo+BND_INK))});
    B.th=arg.tilt;
    Matter.Body.setVelocity(B.mb,{x:0,y:0});
    Matter.Body.setAngularVelocity(B.mb,0);
  }
  Matter.Sleeping.set(B.mb,false);
  var D=window.__D;
  D.B=B; D.rows=[]; D.t0=performance.now(); D.on=true; D.k=0;
  return {ok:true,mode:arg.mode,tilt:arg.tilt,h:arg.h,
          parts:B.mb.parts?B.mb.parts.length:1,
          I:+(+B.mb.inertia).toFixed(3)};
}"""

DUMP = r"""()=>{
  var D=window.__D; if(!D)return {err:'no-diag'};
  D.on=false;
  return {n:D.rows.length,rows:D.rows,
          snapped:!!(D.B&&D.B._snapped),th:D.B?+D.B.mb.angle.toFixed(3):null};
}"""


def run(pg, mode, tilt, h, wait_ms):
    info = pg.evaluate(ARM, {"mode": mode, "tilt": tilt, "h": h})
    pg.wait_for_timeout(wait_ms)
    dump = pg.evaluate(DUMP)
    return info, dump


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    tag = os.path.basename(html)
    print("== R127D 弧吸附取证 —— 基线：%s ==" % tag)
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(1000)
        pg.evaluate(A.SETUP, {"scn": "R127D"})
        pg.wait_for_timeout(300)

        # ---------------- Q1/A：r72-G 复刻（0.35 rad、高空）----------------
        print("\n--- A 臂：r72-G 复刻（倾角 0.35 rad、从默认高空释放、看 8s）---")
        iA, dA = run(pg, "drop", 0.0, 0.0, 8000)
        print("    体：parts=%s  I=%s" % (iA.get("parts"), iA.get("I")))
        rows = dA["rows"]
        print("    采样 %d 行。t/th/sp/gap/ddeg/sn 时间线（每 0.5s 一格）：" % len(rows))
        for t0 in [x * 0.5 for x in range(16)]:
            seg = [r for r in rows if abs(r["t"] - t0) < 0.06]
            if not seg:
                continue
            r = seg[0]
            print("      t=%4.1f  th=%+7.3f  |v|=%7.3f  gap=%+7.2f  切线=%+6.1f°  snapped=%d"
                  % (r["t"], r["th"], r["sp"], r["gap"], r["ddeg"], r["sn"]))
        lo = [r for r in rows if r["sp"] < 0.5]
        print("    首次 |v|<0.5px/子步 的 t = %s"
              % (("%.2fs" % lo[0]["t"]) if lo else "**从未**"))
        sn = [r for r in rows if r["sn"] == 1]
        print("    _snapped 首次置位 t = %s；末态 snapped=%s th=%+.3f"
              % (("%.2fs" % sn[0]["t"]) if sn else "**从未**", dA["snapped"], dA["th"]))
        if rows:
            r = rows[-1]
            gate = []
            if abs(r["gap"]) > 20:
                gate.append("够近(20px)")
            if abs(r["ddeg"]) > 9:
                gate.append("够平(9°)")
            print("    末行：gap=%+.2f 切线=%+.1f° ⇒ 卡住的门 = %s"
                  % (r["gap"], r["ddeg"], ("+".join(gate) if gate else "都没卡（应已吸附）")))

        # ---------------- Q2/B：正对照（不倾斜、离地 15px）----------------
        print("\n--- B 臂（正对照）：倾角 0、墨迹下缘离地 15px ⇒ 两道门都满足 ---")
        iB, dB = run(pg, "near", 0.0, 15.0, 1200)
        print("    parts=%s  I=%s  ⇒ 1.2s 后 snapped=%s th=%+.3f"
              % (iB.get("parts"), iB.get("I"), dB["snapped"], dB["th"]))
        if dB["rows"]:
            print("    行数 %d；末行 gap=%+.2f 切线=%+.1f°"
                  % (len(dB["rows"]), dB["rows"][-1]["gap"], dB["rows"][-1]["ddeg"]))

        # ---------------- Q3/C：负对照（同 gap、倾角 20°）----------------
        print("\n--- C 臂（负对照）：倾角 0.35 rad(20°) 、同样离地 15px ⇒ 「够平」门该拒绝 ---")
        iC, dC = run(pg, "near", 0.35, 15.0, 1200)
        print("    parts=%s  I=%s  ⇒ 1.2s 后 snapped=%s th=%+.3f"
              % (iC.get("parts"), iC.get("I"), dC["snapped"], dC["th"]))

        br.close()

    print("\n== 页面异常 ==")
    print(errs[:5] if errs else "无")
    print("\nR127D_DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
