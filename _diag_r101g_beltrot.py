# -*- coding: utf-8 -*-
"""_diag_r101g_beltrot.py —— R101③ 传送带**角度**的尺子（旋转手柄 + 45° 吸附 + 参数行）。

用户原话：「传送带两端端点只能调节长度，不能改变传送带的角度，角度调节是鼠标悬浮出现旋转按钮
（在每45度的倍数的角度有吸附功能），也可以在里面的参数设置中调节」。

★第一版夹具的教训（已修）：目标方位用了 60/135/270/-45 —— 这几个**天然就是 45 的整数倍**，
于是「完全没有吸附」的实现也能全绿（夹具把自己的结论喂给了自己）。现在目标故意取
30/100/200/-70，判据是「落点 = 目标方向最近的 45° 倍数」。

量法：
  H 手柄：真指针移到带子墨线上 → handle.on / handleBody / 手柄屏幕矩形 vs 产品自己的摆位公式。
  R 拖拽：真按下手柄 → 拖到目标方位 → 松手，读数 B.th / 带长 / 中心 / 镜像板 AABB
    （期望值由产品自己的 hw/hh/BND_INK 与 th 推出，不抄常数）。
  P 参数行：paramDef 里有没有 beltangle、applyParam 写 37° 后 th / 回读 / 镜像板 / 中心。
"""
import sys
import os
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R101g belt-rotate baseline: %s" % HTML)

SETUP = """()=>{
  ensureMatter&&ensureMatter();clearAll();
  var B=placeDevice('belt',500,450);
  window.__B=B;
  var r=cv.getBoundingClientRect();
  return {bx:B.x,by:B.y,hw:B.hw,hh:B.hh,len:(B.len!=null?B.len:2*B.hw),th:B.th||0,conv:B.conv,
          cvLeft:r.left,cvTop:r.top,
          bnd:(typeof BND_INK!=='undefined')?BND_INK:null,
          paramKeys:(typeof paramDef==='function')?paramDef(B).slice():null,
          hasAngleKey:(typeof PARAM_DEFS!=='undefined')&&!!PARAM_DEFS.beltangle,
          snap45:(typeof BELT_ANG_SNAP!=='undefined')?BELT_ANG_SNAP:null};}"""

READ = """()=>{var B=window.__B,mb=B.mb;
  var ptsW=[];
  if(B.pts){var c=Math.cos(B.th||0),s=Math.sin(B.th||0);
    for(var i=0;i<B.pts.length;i++){var p=B.pts[i];
      ptsW.push([+(B.x+p[0]*c-p[1]*s).toFixed(2),+(B.y+p[0]*s+p[1]*c).toFixed(2)]);}}
  return {thDeg:+((B.th||0)*180/Math.PI).toFixed(3),th:+(B.th||0).toFixed(6),
          len:+((B.len!=null?B.len:2*B.hw)).toFixed(3),hw:+B.hw.toFixed(2),
          bx:+B.x.toFixed(2),by:+B.y.toFixed(2),
          e0:(typeof beltEndWorld==='function')?[+beltEndWorld(B,0).x.toFixed(2),+beltEndWorld(B,0).y.toFixed(2)]:null,
          e1:(typeof beltEndWorld==='function')?[+beltEndWorld(B,1).x.toFixed(2),+beltEndWorld(B,1).y.toFixed(2)]:null,
          mbW:mb?+(mb.bounds.max.x-mb.bounds.min.x).toFixed(2):null,
          mbH:mb?+(mb.bounds.max.y-mb.bounds.min.y).toFixed(2):null,
          mbAng:mb?+(mb.angle*180/Math.PI).toFixed(3):null,
          ptsW:ptsW,
          handleOn:handle.classList.contains('on'),
          handleBodySame:handleBody===B,
          handleRect:(function(){var r=handle.getBoundingClientRect();
            return [+r.left.toFixed(1),+r.top.toFixed(1),+r.width.toFixed(1),+r.height.toFixed(1)];})()};}"""


def page_pt(st, wx, wy):
    return (st["cvLeft"] + wx, st["cvTop"] + wy)


def beltrot_group(s, pg):
    """R101 整轮探针的一个组：由 `_probe_r101.py` 在**已开好的** Suite 上调用。
    本文件仍可独立运行（`main()` 会自己开 Suite 再调它）。
    改造是纯机械的，见 `_tmp_mk_group_r101.py` 的文件头。"""
    st = pg.evaluate(SETUP)
    ink = float(st["bnd"]) if st["bnd"] is not None else 2.325
    print("  SETUP 带子 c=(%.0f,%.0f) hw=%s hh=%s len=%s conv=%s BND_INK=%s"
          % (st["bx"], st["by"], st["hw"], st["hh"], st["len"], st["conv"], st["bnd"]))
    print("  paramDef(belt)=%s  PARAM_DEFS.beltangle=%s  BELT_ANG_SNAP=%s"
          % (st["paramKeys"], st["hasAngleKey"], st["snap45"]))

    # ---- H：悬浮是否出手柄 ----
    print("\n---- H 悬浮带子是否出现旋转按钮 ----")
    px, py = page_pt(st, st["bx"], st["by"] - st["hh"])
    pg.mouse.move(px, py)
    pg.wait_for_timeout(250)
    d = pg.evaluate(READ)
    knob = max(30.0, st["hh"]) + 26
    want = page_pt(st, st["bx"] + math.sin(st["th"]) * knob,
                   st["by"] - math.cos(st["th"]) * knob)
    got_c = (d["handleRect"][0] + d["handleRect"][2] / 2,
             d["handleRect"][1] + d["handleRect"][3] / 2)
    print("  指针在带子上：handle.on=%s 宿主是带子=%s 手柄矩形=%s（中心 %.1f,%.1f；公式 %.1f,%.1f）"
          % (d["handleOn"], d["handleBodySame"], d["handleRect"],
             got_c[0], got_c[1], want[0], want[1]))
    s.chk("H1 悬浮带子时旋转手柄出现且宿主是带子",
          d["handleOn"] and d["handleBodySame"],
          "on=%s same=%s" % (d["handleOn"], d["handleBodySame"]))
    s.chk("H2 手柄位置 = 产品自己的摆位公式（±2px）",
          math.hypot(got_c[0] - want[0], got_c[1] - want[1]) < 2.0,
          "差 %.2fpx" % math.hypot(got_c[0] - want[0], got_c[1] - want[1]))

    # ---- R：真拖手柄改角度 ----
    print("\n---- R 真鼠标拖旋转手柄（目标故意取 30/100/200/-70，不是 45 的倍数）----")
    for deg, name in [(30, "30"), (100, "100"), (200, "200"), (-70, "-70"), (45, "45")]:
        pg.goto(s.url)
        pg.wait_for_timeout(700)
        stt = pg.evaluate(SETUP)
        pg.mouse.move(*page_pt(stt, stt["bx"], stt["by"] - stt["hh"]))
        pg.wait_for_timeout(200)
        dd = pg.evaluate(READ)
        hx = dd["handleRect"][0] + dd["handleRect"][2] / 2
        hy = dd["handleRect"][1] + dd["handleRect"][3] / 2
        a = math.radians(deg)
        Rr = max(30.0, stt["hh"]) + 26 + 40
        tx = stt["cvLeft"] + stt["bx"] + math.sin(a) * Rr
        ty = stt["cvTop"] + stt["by"] - math.cos(a) * Rr
        pg.mouse.move(hx, hy)
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(40)
        for k in range(1, 9):
            pg.mouse.move(hx + (tx - hx) * k / 8.0, hy + (ty - hy) * k / 8.0)
            pg.wait_for_timeout(18)
        pg.wait_for_timeout(60)
        pg.mouse.up()
        pg.wait_for_timeout(250)
        rr = pg.evaluate(READ)
        th = float(rr["th"])
        m = math.degrees(th)
        want_deg = round(deg / 45.0) * 45.0
        ct, stn = abs(math.cos(th)), abs(math.sin(th))
        wAABB = 2 * stt["hw"] * ct + 2 * stt["hh"] * stn + 2 * ink
        hAABB = 2 * stt["hw"] * stn + 2 * stt["hh"] * ct + 2 * ink
        # R102（用户规格）：角度改「**附近吸附**」—— ±BELT_SNAP_DEG(8°) 带内才吸到 45° 倍数，
        # 带外保持（30°→30°、100°→100°；旧口径是永远取整：30°→45°、100°→90°，被用户否掉）。
        # 期望值就地按同一算法算，别写死：将来调 BELT_SNAP_DEG 时这条自动跟上。
        near = round(deg / 45.0) * 45.0
        want_deg = near if abs(deg - near) <= 8.0 else deg
        print("  目标 %-5s => th=%+9.3f°（带内吸附期望 %+.1f°；最近 45 倍 = %+.1f°） len=%.1f c=(%.1f,%.1f)  "
              "镜像 AABB=%.1f×%.1f（期望 %.1f×%.1f） mbAng=%s"
              % (name, m, want_deg, want_deg, rr["len"], rr["bx"], rr["by"],
                 rr["mbW"] or 0, rr["mbH"] or 0, wAABB, hAABB, rr["mbAng"]))
        print("        两端 e0=%s e1=%s" % (rr["e0"], rr["e1"]))
        s.chk("R1 拖到 %s° => 带内(±8°)吸 45° 倍数、带外保持 %+.1f°（R102）" % (name, want_deg),
              min(abs(m - want_deg), abs(abs(m - want_deg) - 360)) < 0.6, "实测 %.3f°" % m)
        s.chk("R2 旋转不改带长（len 仍 = %s）" % st["len"],
              abs(rr["len"] - st["len"]) < 1.0, "len=%.1f" % rr["len"])
        s.chk("R3 镜像板跟着转到 th（AABB 期望 %.1f×%.1f）" % (wAABB, hAABB),
              abs((rr["mbW"] or 0) - wAABB) < 3.0 and abs((rr["mbH"] or 0) - hAABB) < 3.0,
              "实测 %.1f×%.1f mbAng=%s" % (rr["mbW"] or 0, rr["mbH"] or 0, rr["mbAng"]))

    # ---- P：参数面板的角度行 ----
    print("\n---- P 参数面板的角度行 ----")
    pg.goto(s.url)
    pg.wait_for_timeout(700)
    p0 = pg.evaluate(SETUP)
    print("  paramDef(belt)=%s  PARAM_DEFS.beltangle=%s  BELT_ANG_SNAP=%s"
          % (p0["paramKeys"], p0["hasAngleKey"], p0["snap45"]))
    s.chk("P1 参数面板里有角度行（beltangle）", "beltangle" in (p0["paramKeys"] or []),
          "paramDef=%s" % p0["paramKeys"])
    s.chk("P2 45° 吸附格常量存在（BELT_ANG_SNAP=45）", p0["snap45"] == 45,
          "BELT_ANG_SNAP=%s" % p0["snap45"])
    pa = pg.evaluate("""()=>{var B=window.__B;
      var before=+((B.th||0)*180/Math.PI).toFixed(3);
      applyParam(B,PARAM_DEFS.beltangle,+37*(Math.PI/180));
      var after=+((B.th||0)*180/Math.PI).toFixed(3);
      var again=+((paramV(B,'beltangle')*180/Math.PI)).toFixed(3);
      var mbAng=B.mb?+(B.mb.angle*180/Math.PI).toFixed(3):null;
      return {before:before,after:after,readback:again,mbAng:mbAng,
              len:+(B.len!=null?B.len:2*B.hw).toFixed(2),
              bx:+B.x.toFixed(2),by:+B.y.toFixed(2)};}""")
    print("  面板写 37°：th %s -> %s（回读 %s）镜像 mbAng=%s 中心=(%s,%s) len=%s"
          % (pa["before"], pa["after"], pa["readback"], pa["mbAng"],
             pa["bx"], pa["by"], pa["len"]))
    s.chk("P3 面板写 37° => B.th 真是 37°（面板是自由角度，不被 45 吸附改写）",
          abs(pa["after"] - 37.0) < 0.6, "after=%s" % pa["after"])
    s.chk("P4 面板回读 = 37°（paramV 与 th 同源）",
          abs(pa["readback"] - 37.0) < 0.6, "readback=%s" % pa["readback"])
    s.chk("P5 面板改角度后镜像板跟着转（mbAng ≈ 37）",
          pa["mbAng"] is not None and abs(pa["mbAng"] - 37.0) < 1.0, "mbAng=%s" % pa["mbAng"])
    s.chk("P6 面板改角度不搬中心（仍 500,450）",
          abs(pa["bx"] - 500) < 1 and abs(pa["by"] - 450) < 1, "c=(%s,%s)" % (pa["bx"], pa["by"]))
    s.chk("P7 面板改角度不改带长",
          abs(pa["len"] - st["len"]) < 1.0, "len=%s vs %s" % (pa["len"], st["len"]))

    s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
    s.skip_report()

def main(viewport=(1400, 900), html=None):
    with Suite(viewport=viewport, html=html or HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)
        beltrot_group(s, pg)
        s.skip_report()
    return not s.failed


if __name__ == "__main__":
    ok = main()
    print("R101G_BELTROT_DIAG_OK: %s" % ok)
