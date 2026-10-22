# -*- coding: utf-8 -*-
"""R84-A 诊断：高中模式「弹簧连接物体后转不动」—— 先量，再改（只打印数据）。

用户原话（R84 第 4 条）：
    「还有一个bug，高中模式下，弹簧和物体连接后，则不可再旋转弹簧，除非拆分」

从源码读出的**待验证**假设：
  · 高中弹簧现在**总是**带 dirLock（R83 给 makeSpring 挂的 auto 锁）
    ⇒ `springCanRotate` 恒 true（旋转手柄总出现，连"两端都拴死"也出现）
    ⇒ `springLockedAsmOf` 恒非 null ⇒ 手柄拖动被路由到 **springAssemblyRotate**（而非 springRotate）。
  · `springAssemblyRotate` 在 R83 新加了 `tgt = Math.round(tgt/(π/2))·(π/2)`；
    而调用方给的 tgt = `snapAngle90(th0 + Δ指针)`，其中 th0 = 按下那一刻的绝对角度、Δ 是**累积**增量。
    ⇒ 当 |Δ| < 45° 时「最近的 90° 倍数」恰好还是 th0 ⇒ `dth==0` ⇒ 第 1974 行 `return true`，什么都没做。
    ⇒ 预期症状：**45° 死区** —— 手柄拖一点点，弹簧纹丝不动（用户读成「不能旋转」）。

两组量测：
  A **靶角扫描**：逐 δ 用 `springRotTargetHigh(th0, th0+δ)` 算目标角（与手柄路径同源），
    再喂给 `springAssemblyRotate` 并读回 th ⇒ 得到完整的「Δ指针 → Δth」阶梯与死区宽度。
    另有 1° 细网格直接量死区上界（应 = SNAP_DEG = 8°）。
  B **真鼠标全链路**：hover 弹簧 → 抓 #handle → 绕支点拖 20° / 50° → 读 th。
    这是用户的真实路径，用来确认死区在 UI 上确实表现为「转不动」。

⚠ 组 A 直调两个函数而不走 UI 的理由：这里量的是「纯函数对给定指针角的响应曲线」，
  不是操作链路（组 B 才是）。两者都跑、互为对照。
⚠ 本脚本对 pre/post 两个基线跑**同一条码**（`--html` 参数），差异即回归。
用法： D:/python3.12.1/python.exe _diag_r84a_springrot.py [index.html]
"""
import sys

from _harness import Suite

FIX = r"""(cfg)=>{
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];removeMatterBody(b);bodies.splice(i,1);}
  if(window.__colOrig)Matter.Collision.collides=window.__colOrig;
  PHYS_MODE=cfg.phmode||'high';
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  var cx=cfg.cx, ay=cfg.ay, by=cfg.by;
  function blk(x,y,h){return mkBoundary([[x-h,y-h],[x+h,y-h],[x+h,y+h],[x-h,y+h]],
                                        {shape:'poly',closed:true});}
  var S=makeSpring(cx,ay,cx,by);
  if(!S)return {err:'no-spring'};
  if(cfg.mode==='one'){
    var b=blk(cx,by,18);
    if(!b)return {err:'no-blk'};
    b.fixed=true;Matter.Body.setStatic(b.mb,true);      // 静态锚：免得它自己掉下去
    S.anc[1]={B:b};springAnchorOffset(S,1);
  }else if(cfg.mode==='two'){
    var b1=blk(cx,ay,18),b2=blk(cx,by,18);
    if(!b1||!b2)return {err:'no-blks'};
    // ⚠ 两端都改成**静态**：初版两端都是动态体，2s 沉降里它们落到地面并继续滑动，
    //   弹簧中心 140ms 内漂了 78px（(700,602.3) → (700,680)），鼠标按到的是**过期位置**
    //   ⇒ hoverB=null，看着像「产品抓不住」。（本页无 pan/zoom：`cvx.setTransform(dpr,0,0,dpr,0,0)`
    //   ⇒ 世界坐标 == CSS px，所以漂移只能来自物体自己动，不会是换算错。）
    //   静态宿主的语义仍然是「弹簧两端都连着物体」，而旋转通道（springLockedAsmOf /
    //   springAssemblyRotate）与宿主是否静态无关。
    b1.fixed=true;Matter.Body.setStatic(b1.mb,true);
    b2.fixed=true;Matter.Body.setStatic(b2.mb,true);
    S.anc[0]={B:b1};springAnchorOffset(S,0);
    S.anc[1]={B:b2};springAnchorOffset(S,1);
  }
  refreshAllPairs();
  window.__S=S;window.__g={S:S};
  function deg(r){return Math.round(r*18000/Math.PI)/100;}
  return {mode:cfg.mode,canRot:springCanRotate(S),asmLocked:!!springLockedAsmOf(S),
          dirLock:!!S.dirLock,auto:!!(S.dirLock&&S.dirLock.auto),
          th0:deg(S.th),anc:[!!S.anc[0],!!S.anc[1]],len:S.len,cur:S.cur,
          phmode:PHYS_MODE};
}"""

SCAN = r"""(deltas)=>{
  var S=window.__S,pivot=tAnchor(S),rows=[];
  function deg(r){return Math.round(r*18000/Math.PI)/100;}
  var hasF=(typeof springRotTargetHigh==='function');
  for(var i=0;i<deltas.length;i++){
    var t0=S.th;
    var raw=t0+deltas[i]*Math.PI/180;
    // R84 修正后：与手柄路径**同源** —— 先由纯函数算目标角，再交给装配体旋转。
    //   （旧版直调 springAssemblyRotate(S, th+δ) 量到的是**下层**那道 45° 硬夹 Math.round，
    //    不是手柄的行为；所以 A 组那时会「红在预期之外」，其实修的是上层。）
    var tgt=hasF?springRotTargetHigh(t0,raw):raw;
    var ok=springAssemblyRotate(S,tgt,pivot);
    var t1=S.th;
    var row=[deltas[i],deg(t0),deg(t1),deg(t1-t0),ok,deg(tgt)];
    // 复位：转回 t0。t0 必是 90° 整数倍，此时 Math.round(t0/(π/2))·(π/2) 仍 = t0，
    // 而 seed.th 已是 t1 ⇒ dth = t0 − t1 ≠ 0 ⇒ 会真的执行（故复位不受同一个死区影响）。
    var back=springAssemblyRotate(S,t0,pivot);
    var t2=S.th;
    row.push(back);row.push(deg(t2));
    row.push(hasF);
    if(Math.abs(shortAng(t2-t0))>1e-9)row.push('RESET_FAIL');
    rows.push(row);
  }
  return {rows:rows,thEnd:deg(S.th),hasF:hasF};
}"""

# 细网格：直接量死区上界（1° 步长），并给出「第一个会动的 |δ|」
DEADSCAN = r"""()=>{
  var S=window.__S,pivot=tAnchor(S);
  function deg(r){return Math.round(r*18000/Math.PI)/100;}
  if(typeof springRotTargetHigh!=='function')return {hasF:false};
  var first=null,rec=[];
  for(var d=0;d<=50;d++){
    var t0=S.th,raw=t0+d*Math.PI/180;
    var tgt=springRotTargetHigh(t0,raw);
    var dtt=shortAng(tgt-t0);
    if(Math.abs(dtt)>1e-9&&first===null)first=d;
    if(d<=12)rec.push([d,deg(tgt),deg(dtt)]);
  }
  return {hasF:true,first:first,rec:rec};
}"""

# 手柄位置与「绕支点转 ddeg 后手柄应在哪」的屏幕坐标（与 index.html 4213 行同式）
HPOS = r"""()=>{
  var S=window.__S;
  if(!S)return {err:'no-S'};
  var m=cvx.getTransform();
  function toScr(x,y){return [m.a*x+m.c*y+m.e, m.b*x+m.d*y+m.f];}
  var th=S.th||0, hh=Math.max(30,(S.hh||24))+26;
  function pt(ddeg){
    var a=ddeg*Math.PI/180, dc=Math.cos(a), ds=Math.sin(a);
    var vx=Math.sin(th)*hh, vy=-Math.cos(th)*hh;      // 支点 -> 手柄（world 向量）
    var rx=vx*dc-vy*ds, ry=vx*ds+vy*dc;
    return toScr(S.x+rx, S.y+ry);
  }
  return {sw:toScr(S.x,S.y), h0:pt(0), h20:pt(20), h50:pt(50), h80:pt(80),
          th:Math.round(th*18000/Math.PI)/100, x:S.x, y:S.y, hh:hh,
          on:document.getElementById('handle').classList.contains('on')};
}"""

HOVERQ = r"""()=>{var S=window.__S;
  var hb=(typeof hoverB!=='undefined')?hoverB:null;
  return {hoverIsS:hb===S,
          hoverKind:hb?(hb.kind||'?'):null,
          hoverId:hb?Math.round(hb.x*10)/10+','+Math.round(hb.y*10)/10:null,
          sxy:S?Math.round(S.x*10)/10+','+Math.round(S.y*10)/10:null,
          sKind:S?S.kind:null,
          hoverBodySame:(typeof handleBody!=='undefined')&&handleBody===S,
          on:document.getElementById('handle').classList.contains('on'),
          grab:(typeof grab!=='undefined'&&grab)?grab.kind:null};}"""

THQ = r"""()=>({th:Math.round(window.__S.th*18000/Math.PI)/100,
               grab:(typeof grab!=='undefined'&&grab)?grab.kind:null});"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    deltas = [-90, -46, -45, -44, -30, -15, -9, -8, -7, -5,
              5, 7, 8, 9, 15, 30, 44, 45, 46, 90]
    with Suite(html=html, viewport=(1400, 900)) as s:
        pg = s.page
        print("=" * 96)
        print("R84-A  「弹簧连接物体后能不能转」  基线 = %s" % html)
        print("=" * 96)

        # ---------------- A 直调扫描 ----------------
        for mode in ("free", "one", "two"):
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            st = pg.evaluate(FIX, {"mode": mode, "cx": 700, "ay": 200.0, "by": 400.0})
            print("\n--- A/%s ---------------------------------------------------------------" % mode)
            if "err" in st:
                print("   建夹具失败:", st)
                continue
            print("   canRot=%s asmLocked=%s dirLock=%s auto=%s th0=%.2f° anc=%s len=%.1f cur=%.1f"
                  % (st["canRot"], st["asmLocked"], st["dirLock"], st["auto"],
                     st["th0"], st["anc"], st["len"], st["cur"]))
            sc = pg.evaluate(SCAN, deltas)
            print("   hasF(springRotTargetHigh)=%s   基线上无此函数 ⇒ 本组只反映旧行为"
                  % sc.get("hasF"))
            print("   δ(指针°)  th_前    tgt      th_后    Δth      asmOk  复位ok  复位后th")
            dead = []
            for row in sc["rows"]:
                d, t0, t1, dth, ok, tgt = row[0], row[1], row[2], row[3], row[4], row[5]
                rw = row[6] if len(row) > 6 else None
                t2 = row[7] if len(row) > 7 else None
                flag = "  <<< 死区" if (abs(dth) < 1e-9 and abs(d) < 45.0) else ""
                print("   %7.1f  %7.2f  %7.2f  %7.2f  %7.2f  %-6s %-6s %7s%s"
                      % (d, t0, tgt, t1, dth, ok, rw,
                         ("%.2f" % t2) if t2 is not None else "-", flag))
                if abs(dth) < 1e-9:
                    dead.append(abs(d))
            print("   ⇒ 完全不动的 |δ|：%s" % sorted(dead))
            ds = pg.evaluate(DEADSCAN)
            if ds.get("hasF"):
                print("   细网格(1°)：第一个会动的正 δ = %s°"
                      "（死区上界应为 8°=SNAP_DEG ⇒ 第一个应动的为 9°）" % ds["first"])
                print("     δ → (tgt, Δth): %s"
                      % "  ".join("%d°:(%.1f,%.1f)" % (r[0], r[1], r[2]) for r in ds["rec"]))
            else:
                print("   细网格(1°)：基线无 springRotTargetHigh，跳过")
            sys.stdout.flush()

        # ---------------- B 真鼠标全链路 ----------------
        # ⚠ B 组第一版用 two 臂、hover 后只等 140ms —— 那时两端方块还在下落，手柄
        #   在 140ms 里漂了 36.5px，鼠标按到的是**旧位置**，于是 grab.kind 恒为 None，
        #   差点被读成「产品抓不住手柄」。故：one 臂（一端静态锚，几何天然稳定）为主，
        #   two 臂加 2s 沉降；并且每次都要打印**手柄漂移量**自证夹具抓住了。
        for bmode, settle in (("one", 300), ("two", 300)):
            print("\n--- B/%s 真鼠标：hover 弹簧 → 抓 #handle → 绕支点拖 ----------------" % bmode)
            pg.goto(s.url)
            pg.wait_for_timeout(700)
            st = pg.evaluate(FIX, {"mode": bmode, "cx": 700, "ay": 200.0, "by": 400.0})
            print("   建夹具(%s): canRot=%s asmLocked=%s th0=%.2f°"
                  % (st.get("mode"), st.get("canRot"), st.get("asmLocked"), st.get("th0", -1)))
            if settle:
                pg.wait_for_timeout(settle)
            hp = pg.evaluate(HPOS)
            if "err" in hp:
                print("   HPOS 失败:", hp)
                continue
            print("   弹簧中点屏幕 (%.1f,%.1f)，手柄应在 (%.1f,%.1f)，手柄 on=%s"
                  % (hp["sw"][0], hp["sw"][1], hp["h0"][0], hp["h0"][1], hp["on"]))
            # ① 鼠标移到弹簧中点，让 hoverB 自然指到弹簧
            pg.mouse.move(hp["sw"][0], hp["sw"][1])
            pg.wait_for_timeout(140)
            hq = pg.evaluate(HOVERQ)
            print("   hover 自证：hoverB===S ? %s   handleBody===S ? %s   手柄 on=%s"
                  % (hq["hoverIsS"], hq["hoverBodySame"], hq["on"]))
            if not hq["hoverIsS"]:
                print("   ⚠ hoverB 不是弹簧（命中 kind=%s @%s；弹簧 kind=%s @%s）"
                      " ⇒ 夹具没抓住，本臂结论不可用"
                      % (hq.get("hoverKind"), hq.get("hoverId"),
                         hq.get("sKind"), hq.get("sxy")))
                continue
            hp2 = pg.evaluate(HPOS)
            drift = ((hp2["h0"][0] - hp["h0"][0]) ** 2 + (hp2["h0"][1] - hp["h0"][1]) ** 2) ** 0.5
            print("   手柄漂移 %.1fpx（(%.1f,%.1f) → (%.1f,%.1f)）"
                  % (drift, hp["h0"][0], hp["h0"][1], hp2["h0"][0], hp2["h0"][1]))
            # ② 真鼠标按住手柄（用刚读到的当前位置）
            pg.mouse.move(hp2["h0"][0], hp2["h0"][1])
            pg.wait_for_timeout(50)
            q2 = pg.evaluate(HOVERQ)
            print("   移到手柄上：hoverB===S ? %s  手柄 on=%s" % (q2["hoverIsS"], q2["on"]))
            pg.mouse.down()
            pg.wait_for_timeout(60)
            q = pg.evaluate(THQ)
            print("   按下后 grab.kind = %s（应为 'rot'）  th=%.2f°" % (q["grab"], q["th"]))
            # ③ 绕支点拖：20° → 50° → 80°
            n0 = pg.evaluate(THQ)
            for tx, ty, tag in ((hp2["h20"][0], hp2["h20"][1], "拖到 +20°"),
                                (hp2["h50"][0], hp2["h50"][1], "拖到 +50°"),
                                (hp2["h80"][0], hp2["h80"][1], "拖到 +80°")):
                pg.mouse.move(tx, ty, steps=8)
                pg.wait_for_timeout(90)
                q = pg.evaluate(THQ)
                print("   %s ⇒ th=%.2f°  （相对初始变化 %.2f°）"
                      % (tag, q["th"], q["th"] - n0["th"]))
            pg.mouse.up()
            pg.wait_for_timeout(200)
            q = pg.evaluate(THQ)
            print("   松手后 th=%.2f°（相对初始 %.2f°）" % (q["th"], q["th"] - n0["th"]))
        print("\nPAGEERRORS:", s.pageerrors[:3])
        print("R84A_DIAG_DONE: True")


if __name__ == "__main__":
    main()
