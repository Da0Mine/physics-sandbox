# -*- coding: utf-8 -*-
"""_diag_r98a_rodhandle.py —— 量「轻质杆两端长度手柄」的契约（R98-3 的尺子）。

本文件同时是 **_probe_r98.py 的唯一实现**（回归登记的那一把尺子就是这一把，不复制第二份）：
    python _diag_r98a_rodhandle.py      # 单跑，末行打印 R98A_ALL_OK
    python _probe_r98.py                # 回归入口，末行打印 R98_ALL_OK

量的是这六条：
  A 悬浮出现：鼠标移到杆上 ⇒ rodh0/rodh1 亮，且**钉在端点世界坐标**上（±2px）。
  B 拖端点0 水平 +100 ⇒ ①有一个端点仍在固定端原位 ②杆长 = |指针−固定端| ③质心 = 两者中点。
  C 拖端点1 反向（斜着拖、th 会翻 180°）⇒ 同样三条。
  D 负对照：鼠标移开 ⇒ 两个手柄都不亮。
  E 全程无 JS 异常。
  （B4a/B4b ★R131-63 改写：原 B4「松手后镜像板跨度 ≈ len」守的是**杆的 Matter 镜面板**，
    R131-21 用户拍板「杆没有碰撞箱，只是对物体起约束作用」后该板被删除（rebuildRodMirror
    首行 removeMatterBody(B)+return ⇒ B.mb 恒 null）⇒ 原判据结构性恒红。现拆为
    B4a＝语义守卫（span 必须仍是 None，"加回板就红"）+ B4b＝几何判据（松手后长度不回弹）。）

夹具纪律（§2）：
  · 冻结**不能**靠「SETUP 就把它悬空」来验（那验的是「它刚好没在动」）—— 拖到位后
    （指针仍按下）注入 grav=null + vy=300，再等 250ms 才读数：冻结漏了会掉 ~156px。
  · 送达自查用**产品口径**：按下后读 grab.kind==='rodlen'（送不到位重试，不许放宽阈值）。
  · 松手前读数（松手后是自由体，position 立刻不再受控）。
  · ★判据用**几何身份**不用端点编号：th 翻 180° 后 rodEndWorld(B,0) 会从左端变右端，
    按编号断言「端点1 不动」读到的是 332px 假漂移（本轮 C1 第一次就这么红的）。
  · ★前置条件要**重建**：上一组松手后杆会落地，手柄坐标随之失效 ⇒ 下一组必须先 prep() 重新悬空 + 悬浮。

━━ 实测（R98-3 落地后）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  全组绿。关键读数：固定端漂移 0.00px；质心与几何中点偏差 0.00px；len 270/332.42 与 |指针−固定端| 一致；
  松手后镜像板跨度 270（= len）。变异测试见 mut_r98_nofreeze / mut_r98_nohandle。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

STATE = """()=>{
  var B=window.__B;
  if(!B)return {err:'no __B'};
  var e0=rodEndWorld(B,0),e1=rodEndWorld(B,1);
  var mb=B.mb,span=null;
  if(mb){var xs=mb.vertices.map(function(v){return v.x;});
         var ys=mb.vertices.map(function(v){return v.y;});
         span=+Math.hypot(Math.max.apply(null,xs)-Math.min.apply(null,xs),
                          Math.max.apply(null,ys)-Math.min.apply(null,ys)).toFixed(1);}
  return {x:+B.x.toFixed(2),y:+B.y.toFixed(2),len:+B.len.toFixed(2),th:+(B.th||0).toFixed(4),
          e0x:+e0.x.toFixed(2),e0y:+e0.y.toFixed(2),e1x:+e1.x.toFixed(2),e1y:+e1.y.toFixed(2),
          span:span,
          on0:document.getElementById('rodh0').classList.contains('on'),
          on1:document.getElementById('rodh1').classList.contains('on')};
}"""

HANDLE_POS = """()=>{
  var r=[],h=[document.getElementById('rodh0'),document.getElementById('rodh1')];
  for(var i=0;i<2;i++){var b=h[i].getBoundingClientRect();
    r.push([+(b.x+b.width/2).toFixed(2),+(b.y+b.height/2).toFixed(2)]);}
  return r;
}"""

GRABKIND = "()=>({kind:grab.kind,end:(grab.end===undefined?null:grab.end)})"


def drag_end(s, pg, end_i, tx, ty, hold_ms=420):
    """把端点 end_i 的手柄拖到 (tx,ty)；返回 (送达否, 松手前那一刻的状态, grab 快照)。

    送达自查：mouse.down 之后立刻读 grab.kind==='rodlen'（产品口径）。
    没送达（点在手柄外/手柄还没亮）就抬起重试一次 —— 墙钟手势在负载下会送不到位（§2）。

    ★冻结的验法：拖到位之后（指针仍按下）**注入** grav=null（恢复重力）+ vy=300，
    再等 250ms 才读数。若冻结生效（stepPhysics 跳过重力与积分），y 一像素都不动；
    若冻结漏了，250ms 里重力就能让它掉 ~80px、外加 vy=300 再走 75px —— 信号极强。
    """
    hp = pg.evaluate(HANDLE_POS)[end_i]
    for attempt in range(2):
        pg.mouse.move(hp[0], hp[1]); pg.wait_for_timeout(80)
        pg.mouse.down(); pg.wait_for_timeout(60)
        g = pg.evaluate(GRABKIND)
        if g["kind"] == "rodlen" and g["end"] == end_i:
            break
        pg.mouse.up(); pg.wait_for_timeout(120)
    else:
        return False, None, g
    n = max(4, min(24, hold_ms // 20))
    x0, y0 = hp
    for i in range(1, n + 1):
        t = i / n
        pg.mouse.move(x0 + (tx - x0) * t, y0 + (ty - y0) * t)
        pg.wait_for_timeout(max(1, hold_ms // n))
    pg.wait_for_timeout(120)
    # 注入「想往下掉」的动机：重力恢复 + 一个不小初速度（此后不再有 pointermove 清零它）
    pg.evaluate("""()=>{var B=window.__B;if(B){B.grav=null;B.vy=300;B.vx=120;B.om=1.5;}}""")
    pg.wait_for_timeout(250)
    mid = pg.evaluate(STATE)          # ★松手之前读数（松手后是自由体）
    pg.mouse.up(); pg.wait_for_timeout(500)
    return True, mid, g


def prep(pg, y=400):
    """把杆重新按在 y 悬空 + 让鼠标落在杆上（手柄要亮才点得到）。

    ★夹具教训（本轮 C0 第一次假红）：B 组松手后杆**掉到地面**了（它本来就该掉），
    于是「上一组留在屏幕上的手柄坐标」成了陈旧的 —— 指针挪过去既不在杆上也不在手柄上，
    hover 拿不到宿主 ⇒ pointerdown 直接 return ⇒ 读成「送不到位」。
    「送达」之前必须先把**悬浮**这一前置条件重新建立起来。
    """
    pg.evaluate("(y)=>{var B=window.__B;if(B){B.grav=0;B.y=y;B.vx=0;B.vy=0;B.om=0;}}", y)
    pg.wait_for_timeout(300)
    c = pg.evaluate("()=>[window.__B.x,window.__B.y]")
    pg.mouse.move(c[0], c[1]); pg.wait_for_timeout(220)
    return pg.evaluate(STATE)


def check_drag(s, tag, mid, fixed, target):
    """拖长度手柄的三条几何判据（松手前那一瞬的状态 mid）。

    ★判据必须用**几何身份**，不能用端点编号：拖到对面去时 B.th 会翻 180°，
    rodEndWorld(B,0) 也就从「右端」变成了「左端」 —— 按编号断言「端点1 不动」会
    读到 332px 的假漂移（本轮 C1 第一次就这么红的，实测 th=3.021 ≈ π）。
    真正要守的是：①有一个端点仍在固定端原位 ②杆长 = |指针−固定端| ③质心 = 固定端与指针的中点。
    ③才是「冻结」的正解 —— 质心若比几何中点低了一截，就是重力/积分没被拦住。
    """
    fx, fy = fixed
    tx, ty = target
    d0 = ((mid["e0x"] - fx) ** 2 + (mid["e0y"] - fy) ** 2) ** 0.5
    d1 = ((mid["e1x"] - fx) ** 2 + (mid["e1y"] - fy) ** 2) ** 0.5
    far = min(d0, d1)
    s.chk("%s1 有一个端点仍在固定端原位（≤1.5px）" % tag, far <= 1.5,
          "实测最近端点离原位 %.2fpx（两个端点：%.2f / %.2f）" % (far, d0, d1))
    want = ((tx - fx) ** 2 + (ty - fy) ** 2) ** 0.5
    s.chk("%s2 杆长 = |指针−固定端| = %.1f" % (tag, want), abs(mid["len"] - want) <= 3.0,
          "实测 len=%.2f" % mid["len"])
    cx, cy = (fx + tx) / 2.0, (fy + ty) / 2.0
    dc = ((mid["x"] - cx) ** 2 + (mid["y"] - cy) ** 2) ** 0.5
    s.chk("%s3 质心 = 固定端与指针的中点（≤1.5px ⇒ 冻结生效）" % tag, dc <= 1.5,
          "实测偏离 %.2fpx（质心 %.1f,%.1f vs 几何中点 %.1f,%.1f）" % (dc, mid["x"], mid["y"], cx, cy))


def main(viewport=(1400, 900), html="index.html"):
    with Suite(viewport=viewport, html=html) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        # SETUP：用**器件入口**造杆（与用户拖出来的是同一条路径）。
        # 杆有重力（hasG=true，见 rodIntegrate 的 R80 更正）—— 直接放它会一路落到地面。
        # 这里先用产品自带的每体重力覆盖 `B.grav=0` 把它按在 y=400 悬空（唯一开关）；
        # 拖拽期间再把 grav 恢复成 null（= 用全局 GRAV）来验冻结门（见 drag_end 的说明）。
        pg.evaluate("""()=>{ensureMatter&&ensureMatter();clearAll();
          window.__B=placeDevice('rod',600,400);}""")
        pg.wait_for_timeout(300)
        pg.evaluate("""()=>{var B=window.__B;if(B){B.grav=0;B.x=600;B.y=400;B.th=0;
          B.vx=0;B.vy=0;B.om=0;}}""")
        pg.wait_for_timeout(400)
        st = pg.evaluate(STATE)
        s.chk("SETUP 杆悬停在 y=400（grav=0 覆盖生效）", abs(st["y"] - 400) <= 2.0,
              "实测 y=%.2f" % st["y"])
        print("  SETUP %s" % st)
        far0 = (st["e1x"], st["e1y"])
        near0 = (st["e0x"], st["e0y"])

        print("\n---- A 悬浮杆 ⇒ 两端手柄亮 + 钉在端点 ----")
        pg.mouse.move(600, 400); pg.wait_for_timeout(200)
        sa = pg.evaluate(STATE)
        hp = pg.evaluate(HANDLE_POS)
        s.chk("A1 两个手柄都亮", sa["on0"] and sa["on1"], "on0=%s on1=%s" % (sa["on0"], sa["on1"]))
        d0 = ((hp[0][0] - sa["e0x"]) ** 2 + (hp[0][1] - sa["e0y"]) ** 2) ** 0.5
        d1 = ((hp[1][0] - sa["e1x"]) ** 2 + (hp[1][1] - sa["e1y"]) ** 2) ** 0.5
        s.chk("A2 手柄0 钉在端点0（≤2px）", d0 <= 2.0, "实测 %.2f" % d0)
        s.chk("A3 手柄1 钉在端点1（≤2px）", d1 <= 2.0, "实测 %.2f" % d1)

        print("\n---- B 拖端点0 水平 +100：远端不动 / 变长 / 不下坠 ----")
        tg = (near0[0] + 100, near0[1])
        ok, mid, g = drag_end(s, pg, 0, tg[0], tg[1])
        s.chk("B0 按下送达（grab.kind='rodlen', end=0）", ok, str(g))
        if ok:
            print("  松手前 %s" % mid)
            check_drag(s, "B", mid, far0, tg)
            after = pg.evaluate(STATE)
            print("  松手后 %s" % after)
            # ★R131-63 改写：原判据「松手后镜像板跨度 ≈ len」守的是**杆的 Matter 镜面板**，
            #   而 R131-21 用户拍板「杆没有碰撞箱，只是对物体起约束作用」后 rebuildRodMirror
            #   首行即 removeMatterBody(B)+return ⇒ B.mb 恒 null ⇒ span 恒 None ⇒ 判据结构性恒红。
            #   按 r51_matter A2 同一先例拆成两条：①语义守卫（守的是"不许把板加回来"）
            #   ②仍有牙的几何判据（守松手后长度不回弹；若有人按旧镜面板重建长度则红）。
            s.chk("B4a ★R131-21 语义守卫：松手后杆仍**没有** Matter 镜面板（加回来就红）",
                  after["span"] is None, "span=%s（None=无板，符合 R131-21 语义）" % after["span"])
            s.chk("B4b 松手后杆长不回弹（= 拖拽末态 len，≤1.0px）",
                  abs(after["len"] - mid["len"]) <= 1.0,
                  "松手后 len=%.2f 拖拽末态 len=%.2f" % (after["len"], mid["len"]))

        print("\n---- C 拖端点1 反向（另一端同样成立）----")
        st2 = prep(pg)                      # B 松手后杆已落地 —— 重新悬空 + 重新悬浮才能点到手柄
        fixed2 = (st2["e0x"], st2["e0y"])   # 这次钉死的是「当前在右端的那一点」
        tg2 = (st2["e1x"] - 60, st2["e1y"] + 40)
        ok2, mid2, g2 = drag_end(s, pg, 1, tg2[0], tg2[1])
        s.chk("C0 按下送达（end=1）", ok2, str(g2))
        if ok2:
            print("  松手前 %s" % mid2)
            check_drag(s, "C", mid2, fixed2, tg2)

        print("\n---- D 负对照：鼠标移开 ⇒ 手柄不亮 ----")
        pg.mouse.move(200, 700); pg.wait_for_timeout(300)
        sd = pg.evaluate(STATE)
        s.chk("D1 两个手柄都不亮", not sd["on0"] and not sd["on1"],
              "on0=%s on1=%s" % (sd["on0"], sd["on1"]))

        print("\n---- E 无 JS 异常 ----")
        s.chk("E1 全程无 pageerror", not s.pageerrors, str(s.pageerrors[:2]))
        return not s.failed


if __name__ == "__main__":
    print("R98A_ALL_OK:", main())
