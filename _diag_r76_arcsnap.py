# -*- coding: utf-8 -*-
"""_diag_r76_arcsnap.py —— 只量不改：弧端点手柄的 90° 吸附落在哪（干净夹具版）。

用户 R74 需求 6：「弧画出来后好像那个每 90 度倍数的角度吸附好像现在偏移了」。

夹具修正（上一版被自由旋转污染 —— 新建的弧 400ms 内 th 就漂到 82.9°）：
  · 画完立刻冻结：B.fixed=true + Matter.Body.setStatic(mb,true) + vx/vy/om 归零；
  · 显式把 th 设成指定值，分别测 th=0 与 th=30°；
  · 端点手柄是 DOM 元素 #ark0/#ark1（left/top = 端点世界坐标 - 9），
    先让指针悬停到弧上把 arcHov 挂上（否则 handle 不响应 pointerdown），
    再抓 #ark1 的真实 bounding rect 拖拽。
量什么：吸附后端点相对**椭圆圆心**的「世界方向角」是否恰好落在 90° 整数倍上。
"""
import math
import sys
from _harness import Suite

JS_ARC = """()=>{
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(B.kind==='W'&&B.ell&&!B.dead){
      var e=B.ell,c=Math.cos(B.th||0),s=Math.sin(B.th||0);
      var wcx=B.x+e.lcx*c-e.lcy*s, wcy=B.y+e.lcx*s+e.lcy*c;
      var mk=function(a){
        var ex=e.lcx+Math.cos(a)*e.rx, ey=e.lcy+Math.sin(a)*e.ry;
        return {a:a, wx:B.x+ex*c-ey*s, wy:B.y+ex*s+ey*c};
      };
      return {bx:B.x,by:B.y,th:B.th||0,lcx:e.lcx,lcy:e.lcy,rx:e.rx,ry:e.ry,
              a0:e.a0,a1:e.a1,wcx:wcx,wcy:wcy,p0:mk(e.a0),p1:mk(e.a1)};
    }
  }
  return null;
}"""

JS_FREEZE = """(th)=>{
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(B.kind==='W'&&B.ell&&!B.dead){
      B.fixed=true;B.vx=0;B.vy=0;B.om=0;
      if(B.mb)Matter.Body.setStatic(B.mb,true);
      // 每个用例都先把扫过角复位成规范 0..90°。不复位时，把 end1 拖过一整圈
      // （目标世界角 0° 时必然发生 —— arcSetAngle 的 MIN=0.15rad 让 a1 到不了 0）
      // 会让弧变成「a1-a0=2π 的整圆」，污染后续所有用例的读数。
      B.ell.a0=0;B.ell.a1=Math.PI/2;
      if(th!=null){
        // 绕**椭圆圆心**转，不要绕质心 —— 直接 setAngle 会让圆心在世界里画个弧，
        // 夹具就量不到东西了（上一版 26px 漂移的真因，非产品 bug）。
        var bc=arcWorldCenter(B);
        B.th=th;if(B.mb)Matter.Body.setAngle(B.mb,th);
        var ac=arcWorldCenter(B);
        B.x+=bc.x-ac.x;B.y+=bc.y-ac.y;
        if(B.mb)Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
      }
      arcResample(B);
      return true;
    }
  }
  return false;
}"""


def wrap_deg(x):
    return x % 360.0


def signed_off(a, b):
    """a-b 折到 (-180,180]，单位度。"""
    d = (a - b + 180.0) % 360.0 - 180.0
    return d


def report(rec, tag):
    if rec is None:
        print("  [%s] 没有弧" % tag)
        return
    wcx, wcy = rec["wcx"], rec["wcy"]
    thd = math.degrees(rec["th"])
    print("  [%s] th=%.3f°  椭圆圆心=(%.2f,%.2f)  rx=%.2f ry=%.2f" %
          (tag, thd, wcx, wcy, rec["rx"], rec["ry"]))
    print("        a0=%.3f°  a1=%.3f°" % (math.degrees(rec["a0"]), math.degrees(rec["a1"])))
    for nm, p in (("end0", rec["p0"]), ("end1", rec["p1"])):
        dx, dy = p["wx"] - wcx, p["wy"] - wcy
        wa = wrap_deg(math.degrees(math.atan2(dy, dx)))
        par = wrap_deg(math.degrees(p["a"]))
        print("        %s: 世界角(相对圆心)=%9.3f°  参数角=%9.3f°  世界角-参数角=%8.3f°"
              % (nm, wa, par, signed_off(wa, par)))
    return None


def drag_handle(pg, idx, tx, ty):
    """抓 #ark{idx} 拖到 (tx,ty)。返回是否拿到 handle rect。"""
    h = pg.evaluate("(i)=>{var e=document.getElementById('ark'+i);"
                    "if(!e)return null;var r=e.getBoundingClientRect();"
                    "return {x:r.x+r.width/2,y:r.y+r.height/2,w:r.width,on:e.classList.contains('on')};}", idx)
    if h is None or not h["on"]:
        return None
    pg.mouse.move(h["x"], h["y"])
    pg.wait_for_timeout(70)
    pg.mouse.down()
    pg.wait_for_timeout(70)
    pg.mouse.move((h["x"] + tx) / 2, (h["y"] + ty) / 2, steps=8)
    pg.mouse.move(tx, ty, steps=8)
    pg.wait_for_timeout(90)
    pg.mouse.up()
    pg.wait_for_timeout(200)
    return h


def one_case(pg, th_rad, want_deg, label):
    """把弧固定成 th_rad，然后把 end1 往「相对椭圆圆心的 want_deg 世界方向」拖，读回结果。"""
    pg.evaluate(JS_FREEZE, th_rad)
    pg.wait_for_timeout(120)
    rec = pg.evaluate(JS_ARC)
    if rec is None:
        print("  没有弧"); return None
    # 先把指针挪到弧身上，让 arcHov 挂上（否则端点手柄不响应）
    mid = rec["p1"]
    pg.mouse.move((rec["wcx"] + rec["bx"]) / 2, (rec["wcy"] + rec["by"]) / 2)
    pg.wait_for_timeout(60)
    pg.mouse.move(rec["p1"]["wx"], rec["p1"]["wy"])
    pg.wait_for_timeout(120)
    rec = pg.evaluate(JS_ARC)
    rr = (rec["rx"] + rec["ry"]) / 2.0
    ang = math.radians(want_deg)
    tx = rec["wcx"] + math.cos(ang) * rr
    ty = rec["wcy"] + math.sin(ang) * rr
    got = drag_handle(pg, 1, tx, ty)
    if got is None:
        print("  [%s] !! handle 未显示，抓不到" % label)
        return None
    rec2 = pg.evaluate(JS_ARC)
    report(rec2, label)
    p = rec2["p1"]
    wa = wrap_deg(math.degrees(math.atan2(p["wy"] - rec2["wcy"], p["wx"] - rec2["wcx"])))
    off = signed_off(wa, want_deg)
    print("        >>> 目标世界角 %8.3f°  实到 %9.3f°  偏差 %+8.3f°  (th=%6.2f°)"
          % (want_deg, wa, off, math.degrees(rec2["th"])))
    return off


def main():
    with Suite(viewport=(1400, 900)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        pg.click('#ttoggle')
        pg.wait_for_timeout(250)
        pg.click('[data-tool="shape"]')
        pg.wait_for_timeout(300)
        pg.click('[data-shape="arc"]')
        pg.wait_for_timeout(300)

        cx, cy, R = 520.0, 430.0, 160.0
        pg.mouse.move(cx, cy)
        pg.mouse.down()
        pg.mouse.move(cx + R * 0.5, cy, steps=6)
        pg.mouse.move(cx + R, cy, steps=6)
        pg.wait_for_timeout(80)
        pg.mouse.up()
        pg.wait_for_timeout(300)

        print("=== 冻结前 ===")
        report(pg.evaluate(JS_ARC), "raw")
        print("freeze th=0:", pg.evaluate(JS_FREEZE, 0.0))
        pg.wait_for_timeout(150)
        report(pg.evaluate(JS_ARC), "冻结 th=0")

        print("\n=== 用例 A：th=0，依次吸附到 3 个可达世界方向 ===")
        # 目标 0° 不可达：arcSetAngle 的 MIN=0.15rad（弧不能短于 8.6°），end1 拖到 0° 只能
        # 停在 8.6°，且拖拽过程中会绕整圈把 a1-a0 撑成 2π。夹具缺陷，不是产品问题，剔除。
        for want in (90.0, 180.0, 270.0):
            one_case(pg, 0.0, want, "th=0 -> %g°" % want)

        print("\n=== 用例 B：th=30°，依次吸附到 3 个可达世界方向 ===")
        for want in (90.0, 180.0, 270.0):
            one_case(pg, math.radians(30.0), want, "th=30° -> %g°" % want)

        print("\n=== 用例 C：th=217°，依次吸附到 3 个可达世界方向 ===")
        for want in (90.0, 180.0, 270.0):
            one_case(pg, math.radians(217.0), want, "th=217° -> %g°" % want)

        print("\npageerrors:", s.pageerrors[:3])
        print("R76_DIAG_DONE")


if __name__ == "__main__":
    sys.exit(main())
