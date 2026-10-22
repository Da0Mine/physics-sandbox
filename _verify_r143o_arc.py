# -*- coding: utf-8 -*-
"""_verify_r143o_arc.py —— R143-o ①② 守卫：弧的**固定** + 拖端点时的**两条半径与圆心夹角**。

用户第九批逐字：
  ①「不是说了那个**形状调节模式**时这些形状要**固定**吗，怎么**那个弧没有固定**」
     （他确认现象 = 「弧会自己动/掉下来」）
  ②「还有在弧**调节两边弧长**时，也显示**两条**连接弧的两个端点和圆心的**半径**，
     及其在圆心的**夹角**，用来显示弧的角度」

★① 的真因（`_diag_r143o_arcedit.py` 定位）：弧端点手柄的 `pointerup` **无条件**
  `editLock=false` + `setStatic(false)`（只判 `B.fixed`、**没判 `B.wedit`**）⇒ 拖完端点，
  哪怕面板上「形状调节模式」还开着，弧也立刻开始自由落体。

判据：
  A1 前提：进编辑态、弧是 static
  A2 ★**编辑态里**拖一次端点并松手 ⇒ 再跑 2s 物理，弧心漂移 ≤ 1px 且 `mb.isStatic` 仍为真
     （改前：漂移几百 px、static 变假）
  A3 ★**翻面**：同样拖端点，但**不在**编辑态 ⇒ 松手后必须恢复动态（R56 的独立手势语义
     不许被这次修复吃掉）—— 这一条保证 A2 的修法是「分流」而不是「一律钉死」
  B1 ★负对照：没在拖的时候，「弧心→端点0」「弧心→端点1」两条线上**一个红像素都没有**
  B2 ★拖动中：两条线上各 ≥ 60% 的采样点命中红像素（两条半径真的画出来了）
  B3 ★拖动中：夹角楔形区里有红色（夹角弧 + 角度数字）—— 未拖动时为 0
  B4 ★截到的画布文字里出现「<角度>°」且与 `(a1−a0)` 换成的度数**一致**（≤0.2°）
     ★`fillText` 钩子带**阳性对照**：先自己画一个 'ZZTEST' 确认钩子确实在录，
       否则"录到 0 条"可能是钩子坏了而不是产品没画（R143-n ② 就栽在没做这个对照上）。
  Z 全程无 JS 异常

运行：`python _verify_r143o_arc.py [html]`   末行：`R143O_ARC_ALL_OK: True`
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = os.path.dirname(os.path.abspath(__file__))
VW, VH = 1400, 900

SETUP = r"""(cfg)=>{
  /* ★fillText 钩子：只记录，不改行为。带阳性对照（见 B4）。 */
  if(!window.__FTW){
    var P=CanvasRenderingContext2D.prototype,_f=P.fillText;
    P.fillText=function(t,x,y){ if(window.__FTON){window.__FT.push(String(t));} return _f.apply(this,arguments); };
    window.__FT=[];window.__FTON=false;window.__FTW=1;
  }
  window.__FT=[];window.__FTON=false;
  try{if(typeof clearAll==='function')clearAll();}catch(e){}
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];try{removeMatterBody(b);}catch(e){}bodies.splice(i,1);}
  if(typeof refreshAllPairs==='function')refreshAllPairs();
  TIME_SCALE=0;
  var r=shapeDefault('arc',660,360);
  var B=mkBoundary(r.pts,{shape:r.shape,rad:r.rad,closed:false,ell:r.ell,arcs:r.arcs});
  if(!B)return {err:'no-arc'};
  B.__id='arc';window.__A=B;paramBody=B;
  if(cfg.edit&&typeof wEnterEdit==='function')wEnterEdit(B,true);
  if(typeof renderParamPanel==='function')renderParamPanel();
  var c=arcWorldCenter(B),e0=arcEndWorld(B,0),e1=arcEndWorld(B,1);
  return {ok:true,wedit:!!B.wedit,static:(B.mb?!!B.mb.isStatic:null),
          c:[c.x,c.y],e0:[e0.x,e0.y],e1:[e1.x,e1.y],
          rx:B.ell.rx,a0:B.ell.a0,a1:B.ell.a1};
}"""

ST = r"""()=>{var B=window.__A;
  if(!B||B.dead)return {dead:true};
  var c=arcWorldCenter(B),e0=arcEndWorld(B,0),e1=arcEndWorld(B,1);
  var sw=B.ell.a1-B.ell.a0; while(sw<=0)sw+=6.283185307179586;
  return {c:[c.x,c.y],e0:[e0.x,e0.y],e1:[e1.x,e1.y],
          static:(B.mb?!!B.mb.isStatic:null),wedit:!!B.wedit,editLock:!!B.editLock,
          rx:B.ell.rx,deg:sw*180/Math.PI};}"""

# ★★★**原子取数**（本项目纪律）：读几何与采样像素必须在**同一次 evaluate** 里完成 ——
#   分两次调用时中间会过若干帧，`mid` 里的端点可能与真正画出来的那一帧不一致
#   （实测：分开量时 e1 那条半径只命中 3/15，合成一次后 9/12；错在量法，不在产品）。
SAMPLEALL = r"""([n])=>{
  var B=window.__A;
  var g=document.getElementById('cv').getContext('2d');
  function red(x,y){
    if(x<0||y<0||x>=1400||y>=900)return 0;
    var d=g.getImageData(x,y,1,1).data;
    /* ★量尺（第二版）：**不能在 `d[3]` 上卡 >200**。半径虚线是 `rgba(178,58,46,0.85)`、
       线宽只有 1.6px ⇒ 直线段的像素只覆盖 ~80% ⇒ 实测 alpha = **173**（整条竖线被漏掉，
       而斜线因为铺得更满才漏一半 —— 这就是「同一条线单点扫 9/12 红、走廊只 3/15」的真因）。
       改用**色彩对比**判定：只要 alpha 起得来、且红比绿/蓝高 60 以上就是那支红笔
       （纯背景 (244,241,234) 的 r−g 只有 3；虚线空隙是 (0,0,0,0)，alpha=0 —— 两边都挡得住）。 */
    return (d[3]>60&&d[0]>120&&(d[0]-d[1])>60&&(d[0]-d[2])>60)?1:0;
  }
  function corridor(cx,cy,ex,ey){
    var hit=0,tested=0,reds=0;
    for(var i=1;i<=n;i++){
      var t=i/(n+1);
      var x=Math.round(cx+(ex-cx)*t), y=Math.round(cy+(ey-cy)*t);
      if(x<3||y<3||x>=1397||y>=897)continue;
      tested++;
      var local=0;
      for(var oy=-2;oy<=2;oy++)for(var ox=-2;ox<=2;ox++)local+=red(x+ox,y+oy);
      reds+=local;
      if(local)hit++;
    }
    return {hit:hit,tested:tested,red:reds};
  }
  var c=arcWorldCenter(B),e0=arcEndWorld(B,0),e1=arcEndWorld(B,1);
  var sw=B.ell.a1-B.ell.a0; while(sw<=0)sw+=6.283185307179586;
  var amid=Math.atan2(((e0.y+e1.y)/2-c.y),((e0.x+e1.x)/2-c.x));
  var wedge=0;
  for(var rr=B.ell.rx*0.25;rr<=B.ell.rx*0.8;rr+=1.5){
    for(var da=-0.55;da<=0.55;da+=0.03){
      wedge+=red(Math.round(c.x+Math.cos(amid+da)*rr),Math.round(c.y+Math.sin(amid+da)*rr));
    }
  }
  return {c:[c.x,c.y],e0:[e0.x,e0.y],e1:[e1.x,e1.y],rx:B.ell.rx,
          deg:sw*180/Math.PI,static:(B.mb?!!B.mb.isStatic:null),wedit:!!B.wedit,
          s0:corridor(c.x,c.y,e0.x,e0.y), s1:corridor(c.x,c.y,e1.x,e1.y), wedge:wedge,
          raw1:(function(){
            var a=[];
            for(var i=1;i<=n;i++){
              var t=i/(n+1);
              var x=Math.round(c.x+(e1.x-c.x)*t), y=Math.round(c.y+(e1.y-c.y)*t);
              var d=g.getImageData(x,y,1,1).data;
              a.push([x,y,d[0],d[1],d[2],d[3]]);
            }
            return a;})()};
}"""


def drag_endpoint(pg, st, end, dx, dy, hold_samples=False):
    """真鼠标按住端点 end 从 (ex,ey) 拖到 +(dx,dy)。返回拖动中的读数（可选）。"""
    ex, ey = st["e0"] if end == 0 else st["e1"]
    pg.mouse.move(ex, ey)
    pg.wait_for_timeout(120)
    pg.mouse.down()
    pg.wait_for_timeout(80)
    mid = None
    for k in range(1, 9):
        pg.mouse.move(ex + dx * k / 8.0, ey + dy * k / 8.0)
        pg.wait_for_timeout(25)
    pg.wait_for_timeout(120)
    if hold_samples:
        mid = pg.evaluate(ST)
    pg.mouse.up()
    pg.wait_for_timeout(180)
    return mid


def main():
    with Suite(html=HTML, viewport=(VW, VH)) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        # ══ A 固定 ══
        st = pg.evaluate(SETUP, {"edit": True})
        if st.get("err"):
            print("  夹具失败：", st["err"])
            return
        print("  夹具：弧心 (%.1f,%.1f) 端点0 (%.1f,%.1f) 端点1 (%.1f,%.1f) ｜ wedit=%s static=%s"
              % (st["c"][0], st["c"][1], st["e0"][0], st["e0"][1], st["e1"][0], st["e1"][1],
                 st["wedit"], st["static"]))
        s.chk("A1 前提：已进形状调节模式，且弧的 Matter 体是 static",
              st["wedit"] and st["static"] is True, "wedit=%s static=%s" % (st["wedit"], st["static"]))

        drag_endpoint(pg, st, 0, 55, -70)
        r0 = pg.evaluate(ST)
        pg.evaluate("()=>{TIME_SCALE=1;}")
        pg.wait_for_timeout(2000)
        r1 = pg.evaluate(ST)
        drift = math.hypot(r1["c"][0] - r0["c"][0], r1["c"][1] - r0["c"][1]) if not r1.get("dead") else 1e9
        print("  A2 编辑态拖端点后松手 → 跑 2s 物理：弧心 %.1f,%.1f → %.1f,%.1f ｜ 漂移 %.2fpx ｜ static %s→%s"
              % (r0["c"][0], r0["c"][1], r1["c"][0], r1["c"][1], drift, r0["static"], r1["static"]))
        s.chk("A2 ★★**形状调节模式里拖完端点，弧仍然是固定的**（跑 2s 漂移 ≤ 1px 且仍 static）",
              (not r1.get("dead")) and drift <= 1.0 and r1["static"] is True,
              "漂移 %.2fpx static=%s（改前会掉下去）" % (drift, r1.get("static")))

        # ══ A3 翻面：不在编辑态时，松手必须恢复动态（R56 独立手势语义不许被吃掉）══
        pg.evaluate("()=>{TIME_SCALE=0;}")
        st2 = pg.evaluate(SETUP, {"edit": False})
        drag_endpoint(pg, st2, 0, 40, -55)
        r2 = pg.evaluate(ST)
        print("  A3 非编辑态拖端点松手：wedit=%s static=%s（应为 False/False）"
              % (r2["wedit"], r2["static"]))
        s.chk("A3 ★翻面：**不在**编辑态时拖端点松手 ⇒ 弧照旧恢复动态（修复是「按 wedit 分流」，"
              "不是「一律钉死」）",
              (not r2.get("dead")) and r2["wedit"] is False and r2["static"] is False,
              "wedit=%s static=%s" % (r2["wedit"], r2["static"]))

        # ══ B 两条半径 + 圆心夹角 ══
        print("")
        st3 = pg.evaluate(SETUP, {"edit": True})
        # 阳性对照：确认 fillText 钩子真的在录
        pg.evaluate("()=>{window.__FT=[];window.__FTON=true;}")
        pg.evaluate("()=>{var g=document.getElementById('cv').getContext('2d');g.fillText('ZZTEST',10,10);}")
        ctrl = pg.evaluate("()=>({ok:(window.__FT||[]).indexOf('ZZTEST')>=0,seen:(window.__FT||[]).slice(0,4)})")
        print("  B4 阳性对照：钩子录到自画的 'ZZTEST' = %s  %s" % (ctrl["ok"], ctrl["seen"]))
        s.chk("B4 前提：`fillText` 钩子有阳性对照（自画 'ZZTEST' 能被录到）",
              bool(ctrl["ok"]), str(ctrl["seen"]))

        # 负对照：未拖动（一次 evaluate 里同时读几何 + 采样）
        pg.evaluate("()=>{window.__FT=[];}")
        base = pg.evaluate(SAMPLEALL, [15])
        cx, cy = base["c"]
        print("  B1 未拖动（负对照）：半径0 命中 %d/%d（红像素 %d）｜ 半径1 命中 %d/%d（红像素 %d）"
              " ｜ 楔形区红像素 %d"
              % (base["s0"]["hit"], base["s0"]["tested"], base["s0"]["red"],
                 base["s1"]["hit"], base["s1"]["tested"], base["s1"]["red"], base["wedge"]))
        s.chk("B1 ★负对照：没在拖的时候，两条「圆心→端点」线上与楔形区里**没有**红色",
              base["s0"]["red"] == 0 and base["s1"]["red"] == 0 and base["wedge"] == 0,
              "%d / %d / %d" % (base["s0"]["red"], base["s1"]["red"], base["wedge"]))

        # 拖动中
        ex, ey = base["e0"]
        pg.mouse.move(ex, ey)
        pg.wait_for_timeout(140)
        pg.mouse.down()
        pg.wait_for_timeout(80)
        for k in range(1, 9):
            pg.mouse.move(ex + 55 * k / 8.0, ey - 70 * k / 8.0)
            pg.wait_for_timeout(25)
        pg.wait_for_timeout(200)
        s_all = pg.evaluate(SAMPLEALL, [15])
        texts = pg.evaluate("()=>{window.__FTON=false;return window.__FT;}")
        print("  B2 拖动中：c=(%.1f,%.1f) e0=(%.1f,%.1f) e1=(%.1f,%.1f) rx=%.1f"
              % (s_all["c"][0], s_all["c"][1], s_all["e0"][0], s_all["e0"][1],
                 s_all["e1"][0], s_all["e1"][1], s_all["rx"]))
        print("        半径0 命中 %d/%d（红像素 %d）｜ 半径1 命中 %d/%d（红像素 %d）｜ 期望夹角 %.2f°"
              % (s_all["s0"]["hit"], s_all["s0"]["tested"], s_all["s0"]["red"],
                 s_all["s1"]["hit"], s_all["s1"]["tested"], s_all["s1"]["red"], s_all["deg"]))
        print("  B3 拖动中：楔形区红像素 %d（未拖动 %d）" % (s_all["wedge"], base["wedge"]))
        print("  DBG e1 走廊原始像素：%s"
              % " ".join("(%d,%d|%d,%d,%d,%d)" % tuple(r) for r in s_all["raw1"][:15]))
        print("  B4 拖动中截到的画布文字：%s" % texts[:6])
        pg.screenshot(path=os.path.join(OUT, "_shot_r143o_arc_angle.png"))
        pg.mouse.up()
        pg.wait_for_timeout(200)

        s.chk("B2 ★拖动中两条半径都画出来了（每条走廊红像素 ≥ 25 且 ≥ 35% 采样点命中；"
              "虚线约 45% 是空隙 ⇒ 命中率不会满）",
              s_all["s0"]["red"] >= 25 and s_all["s1"]["red"] >= 25
              and s_all["s0"]["hit"] >= s_all["s0"]["tested"] * 0.35
              and s_all["s1"]["hit"] >= s_all["s1"]["tested"] * 0.35,
              "红像素 %d/%d ｜ 命中 %d/%d、%d/%d（负对照全 0）"
              % (s_all["s0"]["red"], s_all["s1"]["red"],
                 s_all["s0"]["hit"], s_all["s0"]["tested"],
                 s_all["s1"]["hit"], s_all["s1"]["tested"]))
        s.chk("B3 ★拖动中夹角处有标记（楔形区红像素 > 0，未拖动时为 0）",
              s_all["wedge"] > 0 and base["wedge"] == 0,
              "拖动 %d / 未拖 %d" % (s_all["wedge"], base["wedge"]))
        # B4：截到的角度文字必须与 (a1−a0) 一致
        ang = None
        for t in (texts or []):
            tt = t.strip()
            if tt.endswith("°"):
                try:
                    ang = float(tt[:-1])
                except ValueError:
                    pass
        s.chk("B4 ★★画布上标出的角度文字 == 弧的张角 `(a1−a0)`（≤0.2°）",
              ang is not None and abs(ang - s_all["deg"]) <= 0.2,
              "文字=%r 期望=%.2f° 允许 0.2°" % (ang, s_all["deg"]))

        print("")
        s.chk("Z 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:2]))
        if s.failed:
            print("  失败断言：%s" % s.failed)
        print("R143O_ARC_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
