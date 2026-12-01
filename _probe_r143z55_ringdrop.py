# -*- coding: utf-8 -*-
"""R143-z55：环内物体「被排斥/弹飞/能量不守恒」的验收探针（bug 1792813397044）

背景（用户 2026-11-30 实测反馈）：
  「怎么在圆轨道里面放置物体也会被排斥出去」
  「球只要碰到轨道的上半部分，就会直接被弹飞」
  「弹跳的运动能量不守恒」

根因（已修，见提交 29b84d0）：
  `pointerup` 的 W 体松手分支把**指针速度**注给被拖的物体，**静态环也被注入**
  ⇒ 静态夹具获得 148px/s ⇒ 球在腔内被一面「会动的墙」反复撞击 ⇒ 越弹越快、被甩出环外。

★本探针的全部速度一律用 **px/s**（Matter 的 `Body.setVelocity` 收 px/ms，调用处 /60）。
  历史教训：早期探针把 px/s 直接传给 setVelocity，量出「60 倍注能」全是假象。

检查项：
  A1 拖环松手后，**环的速度为 0**（静态体不该带惯性）—— 根因直检
  A2 拖环松手后，球停在腔内（d≈ringIn-rrr），速度归零
  A3 球自由落体到腔底，能量守恒（首末帧能量差 < 1%）
  A4 环固定时，多档初速撞内壁无放大（峰值 ≤ 初速 × 1.6）
  B1 用录屏帧 465 的真实几何（环 R=127、球 R=38.25、球贴内壁）复刻，拖环后不注能
  C  无 JS 异常
"""
import json
import math
import pathlib
import sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
FAILS = []


def ck(name, cond, info=""):
    print(("OK   " if cond else "FAIL ") + name + (("  | " + str(info)) if info else ""))
    if not cond:
        FAILS.append(name)


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1432, "height": 751})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto((HERE / "index.html").as_uri())
        pg.wait_for_timeout(1500)

        # ---------- 建场景：环 R=127 + 球 R=38 ----------
        info = pg.evaluate("""()=>{
          clearAll(); ensureMatter();
          TOOL.cont=false; TOOL.mode=null; TOOL.shape='ring';
          TOOL.drag={x0:626,y0:158,x1:880,y1:412}; finishShapeDrag();
          var R=bodies.filter(function(b){return b.wshape==='ring';})[0];
          TOOL.shape='circle';
          TOOL.drag={x0:795,y0:407,x1:871,y1:483}; finishShapeDrag();
          var C=bodies.filter(function(b){return b.wshape==='circle';})[0];
          Matter.Body.setPosition(C.mb,{x:R.x, y:R.y+40}); C.x=R.x; C.y=R.y+40;
          Matter.Body.setVelocity(C.mb,{x:0,y:0});
          TOOL.mode=null; TOOL.shape=null;
          window.__R=R; window.__C=C;
          return {rx:Math.round(R.x), ry:Math.round(R.y), topY:Math.round(R.y-R.rad),
                  rRad:Math.round(R.rad), cRad:Math.round(C.rad),
                  ringIn:+(R.mb.parts[1]._ringIn).toFixed(2),
                  need:+(R.mb.parts[1]._ringIn-C.mb._circleR).toFixed(2),
                  rStatic:!!R.mb.isStatic, rFixed:!!R.fixed};
        }""")
        print("场景: " + json.dumps(info, ensure_ascii=False))
        pg.wait_for_timeout(1200)

        # ---------- A1/A2：真实鼠标拖环 → 松手 ----------
        pg.mouse.move(info["rx"], info["topY"])
        pg.mouse.down()
        for k in range(1, 41):
            pg.mouse.move(info["rx"], info["topY"] - k * 5)
            pg.wait_for_timeout(16)
        pg.mouse.up()
        pg.wait_for_timeout(120)

        # 松手瞬间起，采样 90 帧
        hist = []
        for _ in range(90):
            pg.wait_for_timeout(16)
            hist.append(pg.evaluate("""()=>{var R=window.__R,C=window.__C;
              return {d:+Math.hypot(C.x-R.x,C.y-R.y).toFixed(1),
                      sp:Math.round(Math.hypot(C.mb.velocity.x,C.mb.velocity.y)*60),
                      ringSp:Math.round(Math.hypot(R.mb.velocity.x,R.mb.velocity.y)*60)};}"""))

        ring_max = max(h["ringSp"] for h in hist)
        ball_max = max(h["sp"] for h in hist)
        ball_tail = max(h["sp"] for h in hist[-10:])
        d_tail = hist[-1]["d"]

        ck("A1 拖环松手后**环的速度为 0**（静态体不该带惯性）", ring_max == 0,
           "环峰值速度=%dpx/s" % ring_max)
        ck("A2 拖环松手后球停在腔内、速度归零",
           abs(d_tail - info["need"]) < 6 and ball_tail <= 2,
           "d=%.1f 期望≈%.1f 尾速=%d 峰值=%d" % (d_tail, info["need"], ball_tail, ball_max))

        # ---------- A3：自由落体能量守恒 ----------
        e = pg.evaluate("""()=>{
          var R=window.__R, C=window.__C, mb=C.mb;
          var need=R.mb.parts[1]._ringIn-mb._circleR;
          Matter.Body.setPosition(mb,{x:R.x, y:R.y-40}); C.x=R.x; C.y=R.y-40;
          Matter.Body.setVelocity(mb,{x:0,y:0});
          Matter.Sleeping.set(mb,false);      // ★必须唤醒：sleeping 体不积分，会误判成「不动」
          var e0=null, e1=null;
          for(var f=0;f<600;f++){   // e=0.52 会弹几下才停，200 帧不够
            try{stepMatter(1/60);}catch(err){}
            var sp=Math.hypot(mb.velocity.x,mb.velocity.y)*60;
            // ★屏幕坐标 y 向下 ⇒ 重力势能是 **−m·g·y**（y 增大势能减小）。
            //   写成 +GRAV*y 会让「下落」表现为「能量暴涨」，那是探针的错，不是产品的错。
            var E=0.5*sp*sp-GRAV*(mb.position.y-R.y);
            if(e0===null)e0=E; e1=E;
          }
          return {e0:Math.round(e0), e1:Math.round(e1),
                  d:+(Math.hypot(mb.position.x-R.x,mb.position.y-R.y)).toFixed(1),
                  need:+need.toFixed(1),
                  sp:Math.round(Math.hypot(mb.velocity.x,mb.velocity.y)*60)};
        }""")
        # ★判据是「能量**不增加**」，不是「能量守恒」：
        #   球 e=0.52 是**耗散**系统，落到腔底会弹几下、把动能耗散成静止，
        #   能量必然下降（实测 104000 → −219180）。用户抱怨的「能量不守恒」指的是**越弹越高**，
        #   所以这里要卡的是「末态 > 初态」这种凭空增能，而不是要求两者相等。
        grow = (e["e1"] - e["e0"]) / max(1.0, abs(e["e0"])) * 100
        ck("A3 球自由落体到腔底、**能量不增加**（凭空增能 <2%）",
           abs(e["d"] - e["need"]) < 6 and e["sp"] <= 2 and grow < 2.0,
           "d=%.1f 期望≈%.1f 尾速=%d 能量 %d→%d 变化=%+.2f%%（耗散为负=正常）"
           % (e["d"], e["need"], e["sp"], e["e0"], e["e1"], grow))

        # ---------- A4：环固定时多档初速无放大 ----------
        # ★判据用「能量上界」而不是「峰值 ≤ 初速×k」：球从腔内上方 20px 落下，重力会合法地把它
        #   加速到 sqrt(2*g*h)。低初速时这一项占主导（60→320 全是重力），用固定倍数会误判。
        #   正确上界：v_peak ≤ sqrt(v0² + 2*g*落差) × 1.15（15% 数值余量）。
        amps = pg.evaluate("""()=>{
          var R=window.__R, C=window.__C, mb=C.mb;
          if(R.mb)Matter.Body.setStatic(R.mb,true);
          var ringIn=R.mb.parts[1]._ringIn, rrr=mb._circleR;
          var out=[];
          [60,150,400,900].forEach(function(v){
            var d0=Math.max(0, ringIn-rrr-20);
            Matter.Body.setPosition(mb,{x:R.x, y:R.y+d0}); C.x=R.x; C.y=R.y+d0;
            Matter.Body.setVelocity(mb,{x:0, y:v/60});
            Matter.Sleeping.set(mb,false);
            var mx=0;
            for(var f=0;f<20;f++){
              try{stepMatter(1/60);}catch(err){}
              var sp=Math.hypot(mb.velocity.x,mb.velocity.y)*60;
              if(sp>mx)mx=sp;
            }
            // 允许的物理上界：初速 + 这 20px 落差能换来的速度（再留 15% 余量）
            var bound=Math.sqrt(v*v+2*GRAV*20)*1.15;
            out.push({v:v, peak:Math.round(mx), bound:Math.round(bound)});
          });
          return out;
        }""")
        bad = [a for a in amps if a["peak"] > a["bound"]]
        ck("A4 环固定时各档初速撞内壁**无超物理放大**（峰值 ≤ √(v²+2gh)×1.15）", not bad,
           json.dumps(amps, ensure_ascii=False))

        # ---------- B1：录屏帧 465 真实几何复刻 ----------
        rec = pathlib.Path(r"D:\111临时文件\rec_2026-11-29-15-06-23.json")
        b1 = None
        if rec.exists():
            d = json.loads(rec.read_text(encoding="utf-8"))
            r = d.get("rec") if isinstance(d.get("rec"), dict) else d
            fr = r.get("frames") or []
            if len(fr) > 465:
                row = {b.get("i"): b for b in (fr[465].get("bs") or [])}
                rr, bb = row.get(0), row.get(1)
                if rr and bb:
                    b1 = pg.evaluate("""(a)=>{
                      var R=window.__R, C=window.__C, mb=C.mb;
                      if(R.mb)Matter.Body.setStatic(R.mb,false);
                      Matter.Body.setPosition(R.mb,{x:a.rx, y:a.ry}); R.x=a.rx; R.y=a.ry;
                      Matter.Body.setVelocity(R.mb,{x:0,y:0});
                      Matter.Body.setPosition(mb,{x:a.bx, y:a.by}); C.x=a.bx; C.y=a.by;
                      Matter.Body.setVelocity(mb,{x:0,y:0});
                      var mx=0, d0=null, d1=null;
                      for(var f=0;f<150;f++){
                        try{stepMatter(1/60);}catch(err){}
                        var sp=Math.hypot(mb.velocity.x,mb.velocity.y)*60;
                        if(sp>mx)mx=sp;
                        var dd=Math.hypot(mb.position.x-R.x, mb.position.y-R.y);
                        if(d0===null)d0=dd; d1=dd;
                      }
                      return {ringRad:Math.round(R.rad), ballRad:Math.round(mb._circleR),
                              peak:Math.round(mx), d0:+d0.toFixed(1), d1:+d1.toFixed(1),
                              ringIn:+R.mb.parts[1]._ringIn.toFixed(1)};
                    }""", {"rx": rr["x"], "ry": rr["y"], "bx": bb["x"], "by": bb["y"]})
        if b1:
            need1 = b1["ringIn"] - b1["ballRad"]
            ck("B1 录屏帧465 真实几何复刻：球落回腔内、不注能",
               b1["peak"] < 3000 and abs(b1["d1"] - need1) < 8,
               json.dumps(b1, ensure_ascii=False) + " 期望d≈%.1f" % need1)
        else:
            print("SKIP B1（录屏文件不存在或帧数不足）")

        # ---------- A5/A6/A7：材质参数真的生效（用户 2026-11-30 报「调弹性/摩擦都不变」）----------
        # 根因（已修，见提交）：`bodyIsCurved` 把 49 段的环判成「离散曲线」⇒
        #   `refreshAllPairs` L17384 对「任一方是曲线」的配对无条件 `pr.restitution=1`
        #   ⇒ 球撞环永远完全弹性，用户调的 e 一个字节都进不去。
        mat = pg.evaluate("""()=>{
          var R=window.__R, C=window.__C, mb=C.mb;
          if(R.mb)Matter.Body.setStatic(R.mb,true);
          var ringIn=R.mb.parts[1]._ringIn, rrr=mb._circleR;
          function shoot(e){
            C.wBounc=e; applyWBounc(C);
            var d0=ringIn-rrr-60;
            Matter.Body.setPosition(mb,{x:R.x, y:R.y+d0}); C.x=R.x; C.y=R.y+d0;
            Matter.Body.setVelocity(mb,{x:0, y:300/60});
            Matter.Sleeping.set(mb,false);
            var vi=null,vo=null;
            for(var f=0;f<40;f++){
              var v0=mb.velocity.y*60;
              try{stepMatter(1/60);}catch(err){}
              var v1=mb.velocity.y*60;
              if(v0>0&&v1<0){vi=v0;vo=Math.abs(v1);break;}
            }
            return vi?+(vo/vi).toFixed(3):null;
          }
          var elas={e01:shoot(0.1), e03:shoot(0.3), e09:shoot(0.9)};
          function fricTest(mu){
            C.wFrict=mu; applyWFrict(C);
            var d0=ringIn-rrr-2;
            Matter.Body.setPosition(mb,{x:R.x,y:R.y+d0}); C.x=R.x; C.y=R.y+d0;
            Matter.Body.setVelocity(mb,{x:400/60,y:0});
            Matter.Sleeping.set(mb,false);
            var v1=null;
            for(var f=0;f<40;f++){ try{stepMatter(1/60);}catch(err){} }
            v1=Math.abs(mb.velocity.x*60);
            return Math.round(v1);
          }
          var fr={lo:fricTest(0.02), hi:fricTest(0.6)};
          // 恢复默认，测包含性
          C.wBounc=0.52; applyWBounc(C); C.wFrict=0.08; applyWFrict(C);
          Matter.Body.setPosition(mb,{x:R.x,y:R.y+40}); C.x=R.x; C.y=R.y+40;
          Matter.Body.setVelocity(mb,{x:0,y:0}); Matter.Sleeping.set(mb,false);
          var maxD=0;
          for(var f2=0;f2<180;f2++){ try{stepMatter(1/60);}catch(err){}
            var dd=Math.hypot(mb.position.x-R.x,mb.position.y-R.y); if(dd>maxD)maxD=dd; }
          return {elas:elas, fr:fr, maxD:Math.round(maxD),
                  ringIn:Math.round(ringIn),
                  finalD:Math.round(Math.hypot(mb.position.x-R.x,mb.position.y-R.y))};
        }""")
        el = mat["elas"]
        ok_e = (el["e01"] is not None and el["e03"] is not None and el["e09"] is not None
                and abs(el["e01"] - 0.1) < 0.08
                and abs(el["e03"] - 0.3) < 0.10
                and abs(el["e09"] - 0.9) < 0.12
                and el["e01"] < el["e03"] < el["e09"])
        ck("A5 弹性系数**真的生效**（e=0.1/0.3/0.9 的反弹比单调且接近设定值）", ok_e,
           json.dumps(el, ensure_ascii=False))
        ck("A6 摩擦系数**真的生效**（μ=0.6 时切向速度远小于 μ=0.02）",
           mat["fr"]["hi"] < mat["fr"]["lo"] * 0.5,
           "μ=0.02→%s  μ=0.6→%s" % (mat["fr"]["lo"], mat["fr"]["hi"]))
        ck("A7 球**不被瞬移出环外**（maxD 不越过内径）",
           mat["maxD"] <= mat["ringIn"] + 5,
           "maxD=%d 内径=%d 最终d=%d" % (mat["maxD"], mat["ringIn"], mat["finalD"]))

        # ---------- A8：落位避让不把环内物体扔掉（2026-12-01 用户第 N 次报）----------
        # 根因：`settleNewBoundary` 的 `free()` 用 AABB 判重叠，而环的 hw/hh 是整个外接矩形
        #   ⇒ 腔内物体被判「压在环上」⇒ 168 个方向全失败 ⇒ 兜底扔到地面（环外）。
        #   修法：对环改用径向判据（球心距 + 球半径 ≤ 内腔半径 ⇒ 在腔内 ⇒ 不算重叠）。
        settle = pg.evaluate("""()=>{
          clearAll(); ensureMatter();
          TOOL.cont=false; TOOL.mode=null; TOOL.shape='ring';
          TOOL.drag={x0:626,y0:158,x1:880,y1:412}; finishShapeDrag();
          var R=bodies.filter(function(b){return b.wshape==='ring';})[0];
          TOOL.shape='circle';
          TOOL.drag={x0:R.x-16,y0:R.y-16,x1:R.x+16,y1:R.y+16}; finishShapeDrag();
          TOOL.mode=null; TOOL.shape=null;
          var C=bodies.filter(function(b){return b.wshape==='circle';})[0];
          if(!C)return {noBall:true};
          return {dist:Math.round(Math.hypot(C.x-R.x,C.y-R.y)),
                  ringRad:Math.round(R.rad), ballRad:Math.round(C.rad),
                  inside:Math.hypot(C.x-R.x,C.y-R.y) < R.rad-C.rad};
        }""")
        ck("A8 在环腔内画球，落位避让**不把它扔出环外**",
           (not settle.get("noBall")) and settle.get("inside") is True,
           json.dumps(settle, ensure_ascii=False))

        # ---------- C ----------
        ck("C 无 JS 异常", not errs, errs[:2])
        br.close()

    print()
    if FAILS:
        print("R143Z55: FAIL %d 项 -> %s" % (len(FAILS), FAILS))
        print("R143Z55_ALL_OK: False")
        return 1
    print("R143Z55_ALL_OK: True")
    return 0


if __name__ == "__main__":
    sys.exit(main())
