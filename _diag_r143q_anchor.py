# -*- coding: utf-8 -*-
"""_diag_r143q_anchor.py —— ② 复现：**红点在边缘、松手却吸到质心**。

用户原话：「我明明杆放在这个图形的边缘，那个红点也显示预连接的边缘，但松手却直接跳转连接到质心了」

录屏 `rec_2026-10-16-11-31-44.json` 已经说清一半（先量后改的第一步）：
  · 被拖的是 **bs[2] 那个 68 点的形状**（`bs[1]` 杆全程没动）—— 用户把形状拖到杆的自由端旁边松手；
  · 松手那一帧（t=2078.3）形状质心从 **(850.6, 318.0)** 瞬移到 **(815.1, 232.0)**，之后
    `bs[2].x,y` **恒等于** `bs[1].e1` ⇒ 形状的**质心被钉在杆端上**。

代码侧的嫌疑（两条各写一遍的判定）：
  · 预览 `rodSnapPreviewScan`（13989/13996）：质心带 = `min(hw,hh) * 0.7`
  · 松手 `springAnchorOffset`（2845/2849）：质心带 = `min(hw,hh) * 0.9`
  本录屏：hw=207.75 hh=120.25 ⇒ 预览带 **84.2**、松手带 **108.2**；松手时端点到质心 **107.6px**
  ⇒ 正好落在 0.7r~0.9r 那层壳里（>84.2 所以红点画边缘；≤108.2 所以吸质心）。

本探针做的是**真动作**复现（不是直接调内部函数）：
  1. 真回放录屏 `init`（并按 `bs[i].fx` 手工补 `fixed` —— 录屏帧没有 `stt`）；
  2. 把录屏里 t=1223..2078 的**指针轨迹原样重放**（真 `mouse.move`），最后真 `mouse.up`；
  3. 松手**前一帧**读 `ROD_SNAP_PREVIEW`（红点位置）、松手**后**读杆的自由端与形状质心。
判读：`|松手后杆端 − 松手前红点|` 应当 ≈ 0（红点就是承诺）。

用法：`python _diag_r143q_anchor.py [html]`
末行：`R143Q_ANCHOR_MEASURED: True`
"""
import io
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

REC = r"D:/111临时文件/rec_2026-10-16-11-31-44.json"
# ★2026-10-17：仓内夹具优先（同一份文件的原件，见 `_verify_r143q_anchor.py` 里那段说明）。
REC_LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "fixtures", "rec_2026-10-16-11-31-44.json")
if os.path.exists(REC_LOCAL):
    REC = REC_LOCAL
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

if not os.path.exists(REC):
    print("!! 找不到录屏 %s" % REC)
    print("R143Q_ANCHOR_MEASURED: False")
    sys.exit(1)

d = json.load(io.open(REC, encoding="utf-8"))
INIT = d["init"]
META = d.get("meta") or {}
EV = d.get("events") or []
_VW = int(META.get("W") or 1432)
_VH = int(META.get("H") or 751)

LOAD = r"""(fr)=>{
  window.__FR=fr;
  if(typeof clearAll==='function')clearAll();
  TIME_SCALE=1;
  PHYS_MODE=fr.mode||'uni';
  if(typeof GRAV!=='undefined'&&fr.g)GRAV=fr.g;
  scnBuild(fr);
  /* ★录屏帧没有 `stt`（通用状态包只写在存档帧里）⇒ `scnPhys` 写不回 `B.fixed`
     ⇒ 顶上的横梁会掉。按录屏记录的 `fx` 手工补回。 */
  var fxF=[];
  for(var q=0;q<(fr.bs||[]).length;q++){var rc=fr.bs[q];if(rc&&rc.fx)fxF.push(rc.i);}
  for(var m=0;m<bodies.length;m++){
    var bb=bodies[m];
    if(bb&&!bb.dead&&fxF.indexOf(m)>=0){bb.fixed=true;if(bb.mb)Matter.Body.setStatic(bb.mb,true);}
  }
  window.__FIXED=fxF;
  /* 形状 = 顶点最多的 W 体；杆 = 唯一的 T */
  var W=null,best=-1,T=null;
  for(var i=0;i<bodies.length;i++){
    var b=bodies[i];if(b.dead)continue;
    if(b.kind==='W'){var n=(b.pts||[]).length;if(n>best){best=n;W=b;}}
    if(b.kind==='T'&&!T)T=b;
  }
  window.__W=W;window.__T=T;
  return {ok:true,nb:bodies.length,fixed:fxF,
          w:W?{x:W.x,y:W.y,nv:(W.pts||[]).length,hw:W.hw,hh:W.hh}:null,
          t:T?{x:T.x,y:T.y,anc:T.anc?T.anc.map(function(a){return !!a;}):null}:null};
}"""

# 松手前后各取一次现场（**同一次 evaluate 里读几何** —— 原子取数）
SNAP = r"""()=>{
  var W=window.__W,T=window.__T,o={};
  o.wx=W.x;o.wy=W.y;o.wth=W.th||0;
  o.e1=(typeof rodEndWorld==='function'&&T)?rodEndWorld(T,1):null;
  o.ancW=W.anc?W.anc.map(function(a){return !!a;}):null;
  o.ancT=T.anc?T.anc.map(function(a){return !!a;}):null;
  /* ★锚点本身（帧无关的量）：`anc[i]` 上记着 ox/oy（宿主本地系偏移）⇒ 投回世界系就是
     「松手把杆端钉到了宿主的哪个点」。用它比「松手后若干毫秒再读端点位置」可靠得多 ——
     后者包含着物理已经跑过的位移。 */
  var a=(T&&T.anc)?T.anc[1]:null;
  if(a&&a.B){
    var c=Math.cos(a.B.th||0),s=Math.sin(a.B.th||0);
    o.anchored={x:a.B.x+(a.ox||0)*c-(a.oy||0)*s, y:a.B.y+(a.ox||0)*s+(a.oy||0)*c,
                ox:a.ox||0, oy:a.oy||0, hostIsW:(a.B.kind==='W'),
                noRot:!!a._noRot};
  }else{o.anchored=null;}
  var pv=(typeof ROD_SNAP_PREVIEW!=='undefined')?ROD_SNAP_PREVIEW:null;
  o.pv=pv?{x:pv.x,y:pv.y,mid:!!pv.mid}:null;
  return o;
}"""


def dist(a, b):
    if not a or not b:
        return None
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


def main():
    print("=" * 84)
    print(" ② 红点在边缘 / 松手吸到质心 ｜ 产品=%s ｜ 录屏=%s" % (HTML, os.path.basename(REC)))
    print("=" * 84)
    with Suite(html=HTML, viewport=(_VW, _VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        st = pg.evaluate(LOAD, INIT)
        print("  装载：物体 %s 个 ｜ 补 fixed 下标=%s ｜ 形状 nv=%s hw=%s hh=%s 起点 (%.1f,%.1f)"
              % (st["nb"], st["fixed"], st["w"]["nv"], st["w"]["hw"], st["w"]["hh"],
                 st["w"]["x"], st["w"]["y"]))
        print("  杆 anc=%s" % (st["t"]["anc"],))
        pg.wait_for_timeout(600)

        # 从录屏里抠出那一段拖拽
        seg = [e for e in EV if 1223.0 <= e["t"] <= 2078.4 and e.get("ty") in ("move", "down", "up")]
        down = [e for e in seg if e["ty"] == "down"]
        up = [e for e in seg if e["ty"] == "up"]
        moves = [e for e in seg if e["ty"] == "move"]
        print("  重放：down %d 个 ｜ move %d 个 ｜ up %d 个" % (len(down), len(moves), len(up)))
        if not down or not up:
            print("!! 录屏里没找到完整的 down/up")
            print("R143Q_ANCHOR_MEASURED: False")
            return

        d0 = down[0]
        pre = pg.evaluate(SNAP)
        print("  松手前（未按）：形状 (%.1f,%.1f) ｜ 杆端 e1=%s ｜ 红点=%s"
              % (pre["wx"], pre["wy"], pre["e1"], pre["pv"]))

        pg.mouse.move(d0["x"], d0["y"])
        pg.wait_for_timeout(30)
        pg.mouse.down()
        pg.wait_for_timeout(30)
        for i, m in enumerate(moves):
            pg.mouse.move(m["x"], m["y"])
            if i % 4 == 0:
                pg.wait_for_timeout(16)          # 让产品跑几帧，忠实复刻"边移边抖"
        pg.wait_for_timeout(60)

        # ★静场（本项目既有纪律：DOM/机制类量测的可靠前置）——把**杆**也钉成静态。
        #   为什么必须：杆是动态体、自由端一直在摆（录屏里 e1 从 815 摆到 713），
        #   而「预览」和「松手」是**两个不同的帧**（中间隔着一次真 mouse.up 往返）。
        #   不静场的话，量到的差值里混着"杆这段时间自己走了多少"，不是产品的口径差。
        pg.evaluate("""()=>{
          var T=window.__T,W=window.__W;
          try{Matter.Body.setStatic(T.mb,true);}catch(e){}
          try{Matter.Body.setStatic(W.mb,true);}catch(e){}
          return true;
        }""")
        pg.wait_for_timeout(80)
        before = pg.evaluate(SNAP)
        print("")
        print("  ── 松手**前**那一帧 ──")
        print("     形状质心 (%.1f,%.1f) ｜ 杆端 e1=(%.1f,%.1f) ｜ 红点(预览)= %s"
              % (before["wx"], before["wy"], before["e1"]["x"], before["e1"]["y"], before["pv"]))
        print("     端点到质心 = %.1f px ｜ 红点到质心 = %s"
              % (math.hypot(before["e1"]["x"] - before["wx"], before["e1"]["y"] - before["wy"]),
                 ("%.1f px" % math.hypot(before["pv"]["x"] - before["wx"],
                                         before["pv"]["y"] - before["wy"])) if before["pv"] else "无"))

        pg.mouse.up()
        pg.wait_for_timeout(40)
        after = pg.evaluate(SNAP)
        print("")
        print("  ── 松手**后** ──")
        print("     形状质心 (%.1f,%.1f) ｜ 杆端 e1=(%.1f,%.1f) ｜ 红点=%s"
              % (after["wx"], after["wy"], after["e1"]["x"], after["e1"]["y"], after["pv"]))
        print("     形状 anc=%s ｜ 杆 anc=%s" % (after["ancW"], after["ancT"]))
        print("     ★**锚点本体**（anc[1] 投回世界系）= %s" % after["anchored"])

        jump = dist({"x": before["wx"], "y": before["wy"]}, {"x": after["wx"], "y": after["wy"]})
        pv2e = dist(before["pv"], after["e1"]) if before["pv"] else None
        e2w = math.hypot(after["e1"]["x"] - after["wx"], after["e1"]["y"] - after["wy"])
        anch = after["anchored"]
        pv2a = dist(before["pv"], anch) if (before["pv"] and anch) else None
        a2c = (math.hypot(anch["x"] - before["wx"], anch["y"] - before["wy"])
               if anch else None)
        print("")
        print("  ★形状质心**位移**（松手前→后 40ms）= %.1f px（>50 就是「瞬移」那类）" % (jump or -1))
        print("  ★松手后杆端 ↔ 质心距离 = %.1f px（≈0 就说明钉在了质心上）" % e2w)
        print("  ★★**松手前红点 ↔ 锚点本体 = %s px**（≈0 才说明「红点就是承诺」）"
              % ("%.1f" % pv2a if pv2a is not None else "n/a"))
        print("  ★锚点到（松手前）质心 = %s px ｜ 红点到质心 = %s px"
              % (("%.1f" % a2c) if a2c is not None else "n/a",
                 ("%.1f" % math.hypot(before["pv"]["x"] - before["wx"],
                                      before["pv"]["y"] - before["wy"])) if before["pv"] else "无"))
        print("\n  页内异常：%s" % (s.pageerrors[:3] or "无"))
        print("R143Q_ANCHOR_MEASURED: True")


if __name__ == "__main__":
    main()
