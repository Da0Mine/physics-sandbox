# -*- coding: utf-8 -*-
"""_verify_r143q_anchor.py —— R143-q 守卫②：**红点就是承诺**（杆端落到哪里，预览与松手必须同源）。

用户原话（2026-10-16 第十一批）：
> 「我明明杆放在这个图形的边缘，那个红点也显示预连接的边缘，但松手却直接跳转连接到质心了」

真因（先量后改，见 `_diag_r143q_anchor.py` 与录屏 `rec_2026-10-16-11-31-44.json`）：
  预览 `rodSnapPreviewScan` 的质心带 = `min(hw,hh) * 0.7`，
  松手 `springAnchorOffset` 的质心带 = `min(hw,hh) * 0.9` —— **两份各写一遍、阈值还不一样**。
  0.7r ~ 0.9r 那层壳里就是「红点画在边缘、松手吸到质心」。
  实测（该录屏）：形状 hw=207.75/hh=120.25 ⇒ 预览带 84.2、松手带 108.2，松手时端点到质心 107.6px。
判据（都对着改前基线量过余量）：
  A ★**红点 ↔ 松手后锚点本体 ≤ 1.5px**（`anc[1].ox/oy` 投回世界系 —— 帧无关的量）
    —— 改前：红点 97.9px 处、锚点在质心，差 **97.9px**；改后 **0.0px**。
  B ★**「预览在表面 ⇒ 落点不许是质心」**：红点离质心 ≥ 0.75×min(hw,hh) 时，
    锚点离质心必须 > 0.5×min(hw,hh)（否则又是"边缘预览、质心落点"）。
  C ★**够不着就两边都没有**（红点 null ∧ 杆该端仍未被锚）—— 防止把吸附做成"永远吸"。
  D ★**扫多种几何**（宿主的质心相对杆端撒开 12 个方位×距离）—— 单点测量是瞎的。
  E ★**静场**：量测期间把杆与形状都钉成静态。杆是动态体、自由端一直摆，而预览与松手
    是**两个不同的帧** ⇒ 不静场的话量到的差值里混着"杆这段时间自己走了多少"。
    （实测：不静场时读数 15.2px 的假差；静场后 0.0px。）
  Z 全程无 JS 异常

运行：`python _verify_r143q_anchor.py [html]`   末行：`R143Q_ANCHOR_ALL_OK: True`
"""
import io
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

REC = r"D:/111临时文件/rec_2026-10-16-11-31-44.json"
# ★★2026-10-17 R143-s **修掉一处真实脆弱性**：这份守卫原来只认上面那个**用户临时目录**里的录屏，
#   而 2026-10-17 01:xx 用户在资源管理器里把它删进了回收站 ⇒ 回归当场红（
#   「找不到录屏 …」）。
#   ⇒ 现在**仓内夹具优先**（`fixtures/` 里是**同一个文件**，从 `D:\$RECYCLE.BIN` 里原样取回的
#     315,955 B 原件，不是重造的）；老绝对路径只作兜底，方便别人机器上跑。
#   ★教训：**守卫的输入不许住在用户随手会清掉的目录里** —— 夹具要进仓、要能版本化。
REC_LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "fixtures", "rec_2026-10-16-11-31-44.json")
if os.path.exists(REC_LOCAL):
    REC = REC_LOCAL
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

if not os.path.exists(REC):
    print("!! 找不到录屏 %s（守卫需要它提供宿主几何：hw/hh=207.75/120.25 的 W 体 + 一根 T 杆）" % REC)
    print("   仓内夹具应在 fixtures/rec_2026-10-16-11-31-44.json")
    print("R143Q_ANCHOR_ALL_OK: False")
    sys.exit(1)

d = json.load(io.open(REC, encoding="utf-8"))
INIT = d["init"]
META = d.get("meta") or {}
_VW = int(META.get("W") or 1432)
_VH = int(META.get("H") or 751)

# 宿主质心相对「杆端」撒开的方位×距离（距离按 min(hw,hh) 归一，见 MAIN 里换算）
ANGLES = [0.0, 90.0, 180.0, 270.0]
DISTS = [0.35, 0.70, 0.80, 0.95, 3.00]      # × minR；0.80 正落旧 0.7~0.9 那层壳

LOAD = r"""(fr)=>{
  window.__FR=fr;
  if(typeof clearAll==='function')clearAll();
  TIME_SCALE=1;
  PHYS_MODE=fr.mode||'uni';
  if(typeof GRAV!=='undefined'&&fr.g)GRAV=fr.g;
  scnBuild(fr);
  var fxF=[];
  for(var q=0;q<(fr.bs||[]).length;q++){var rc=fr.bs[q];if(rc&&rc.fx)fxF.push(rc.i);}
  for(var m=0;m<bodies.length;m++){
    var bb=bodies[m];
    if(bb&&!bb.dead&&fxF.indexOf(m)>=0){bb.fixed=true;if(bb.mb)Matter.Body.setStatic(bb.mb,true);}
  }
  var W=null,best=-1,T=null;
  for(var i=0;i<bodies.length;i++){
    var b=bodies[i];if(b.dead)continue;
    if(b.kind==='W'){var n=(b.pts||[]).length;if(n>best){best=n;W=b;}}
    if(b.kind==='T'&&!T)T=b;
  }
  window.__W=W;window.__T=T;
  /* ★静场：杆钉住 ⇒ 自由端停在确定位置（否则它一直在摆，几何每次都不一样） */
  if(T&&T.mb)Matter.Body.setStatic(T.mb,true);
  return {ok:true,nb:bodies.length,
          w:{x:W.x,y:W.y,nv:(W.pts||[]).length,hw:W.hw,hh:W.hh},
          e1:(typeof rodEndWorld==='function'&&T)?rodEndWorld(T,1):null};
}"""

PREP = r"""()=>{
  var W=window.__W,T=window.__T;
  if(W&&W.mb)Matter.Body.setStatic(W.mb,true);
  var a=(T&&T.anc)?T.anc[1]:null;
  var o={wx:W.x,wy:W.y,e1:rodEndWorld(T,1),
         ancT1:!!a,wx0:W.x,wy0:W.y};
  if(a&&a.B){
    var c=Math.cos(a.B.th||0),s=Math.sin(a.B.th||0);
    o.anchored={x:a.B.x+(a.ox||0)*c-(a.oy||0)*s,
                y:a.B.y+(a.ox||0)*s+(a.oy||0)*c,ox:a.ox||0,oy:a.oy||0};
  }else{o.anchored=null;}
  var pv=(typeof ROD_SNAP_PREVIEW!=='undefined')?ROD_SNAP_PREVIEW:null;
  o.pv=pv?{x:pv.x,y:pv.y,mid:!!pv.mid}:null;
  return o;
}"""


def dist(a, b):
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


def main():
    fails = []
    with Suite(html=HTML, viewport=(_VW, _VH)) as s:
        pg = s.page
        print("=" * 92)
        print(" R143-q ② 红点就是承诺 ｜ 产品=%s" % HTML)
        print("=" * 92)
        ncase = 0
        nfail = 0
        nskip = 0
        for ang in ANGLES:
            for dn in DISTS:
                ncase += 1
                pg.goto(s.url)
                pg.wait_for_timeout(500)
                st = pg.evaluate(LOAD, INIT)
                pg.wait_for_timeout(250)
                hw, hh = st["w"]["hw"], st["w"]["hh"]
                minr = min(hw, hh)
                e1 = st["e1"]
                # 目标：把宿主质心放到「杆端 + d·(cosθ,sinθ)」
                d = dn * minr
                th = math.radians(ang)
                cx = e1["x"] + d * math.cos(th)
                cy = e1["y"] + d * math.sin(th)

                # 真鼠标拖：先按在形状身上，读出抓手偏移，再移到「让质心落在目标」的位置
                sx, sy = st["w"]["x"], st["w"]["y"]
                pg.mouse.move(sx, sy)
                pg.wait_for_timeout(40)
                pg.mouse.down()
                pg.wait_for_timeout(60)
                g = pg.evaluate("()=>({gx:window.__W.x,gy:window.__W.y})")
                px0, py0 = sx, sy
                offx, offy = g["gx"] - px0, g["gy"] - py0          # 质心 − 指针
                tx, ty = cx - offx, cy - offy
                if not (12 <= tx <= _VW - 12 and 12 <= ty <= _VH - 12):
                    nskip += 1
                    print("  --   %3.0f° d=%.2fr ｜ 指针目标 (%.0f,%.0f) 出视口，跳过"
                          % (ang, dn, tx, ty))
                    continue
                pg.mouse.move(tx, ty)
                pg.wait_for_timeout(120)
                pg.mouse.move(tx + 0.5, ty + 0.5)
                pg.wait_for_timeout(120)
                # 静场后再读预览（与松手同一帧几何）
                pg.evaluate("()=>{Matter.Body.setStatic(window.__W.mb,true);}")
                pg.wait_for_timeout(60)
                before = pg.evaluate(PREP)
                pg.mouse.up()
                pg.wait_for_timeout(60)
                after = pg.evaluate(PREP)

                pv, an = before["pv"], after["anchored"]
                da = dist(pv, an) if (pv and an) else None
                tag = "%3.0f° d=%.2fr" % (ang, dn)
                if pv is None and an is None:
                    nskip += 1
                    print("  --   %s ｜ 两边都没有（够不着，正确）" % tag)
                    continue
                if pv is None or an is None:
                    nfail += 1
                    print("  FAIL %s ｜ 一边有一边没有：红点=%s 锚点=%s" % (tag, pv, an))
                    fails.append("%s 单边" % tag)
                    continue
                pv_r = math.hypot(pv["x"] - before["wx"], pv["y"] - before["wy"])
                an_r = math.hypot(an["x"] - before["wx"], an["y"] - before["wy"])
                okA = da <= 1.5
                okB = (pv_r < 0.75 * minr) or (an_r > 0.5 * minr)
                if okA and okB:
                    print("  OK   %s ｜ 红点↔锚点 %.1fpx ｜ 红点 r=%.1f 锚点 r=%.1f（质心带 %.1f）"
                          % (tag, da, pv_r, an_r, 0.7 * minr))
                else:
                    nfail += 1
                    print("  FAIL %s ｜ 红点↔锚点 %.1fpx（要 ≤1.5）｜ 红点 r=%.1f 锚点 r=%.1f "
                          "｜ 锚点 ox/oy=%s" % (tag, da, pv_r, an_r, (an["ox"], an["oy"])))
                    fails.append("%s 差值 %.1f" % (tag, da))

        print("")
        print("  共 %d 个用例：通过 %d ｜ **失败 %d** ｜ 两边都没有（够不着）%d"
              % (ncase, ncase - nfail - nskip, nfail, nskip))
        s.chk("A/B ★★所有用例都满足「红点 ↔ 锚点 ≤1.5px」且「边缘预览不许落在质心」",
              nfail == 0, "失败 %d 个：%s" % (nfail, fails[:5]))
        s.chk("D ★覆盖面：至少 8 个用例真的建立了锚定（不是全都够不着）",
              ncase - nskip - nfail >= 8, "锚定 %d 个" % (ncase - nskip - nfail))
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143Q_ANCHOR_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
