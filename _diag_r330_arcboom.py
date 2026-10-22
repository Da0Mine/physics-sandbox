# -*- coding: utf-8 -*-
"""_diag_r330_arcboom.py —— 只量不改：圆弧端点手柄拖动 ⇒ 体位置发散（飞出屏幕）。

用户 R132-9k（2026-10-02，附 rec_2026-10-02-03-08-55.json）：
  「为什么我拖动圆弧两端加长延生时，圆弧和上面的按钮就不断抽搐和卡bug，最后直接飞出整个屏幕？」

## 已取证（录制解析）
`DIV#ark1.arknob` 按下 t=20228.4ms → 松开 t=24037.1ms。之后圆弧体位置：
    946.8 → 1622.9 → 34995 → 1.8e6   （约 20 帧内）   录末 x=1.401408219484663e+22, y=-6.451655577108662e+22
逐帧增速 ⇒ **数值发散**（乘性正反馈），不是单纯的位移放大。

## 本探针做什么（只读产品字段 + 对内部函数打桩，不改产品一个字）
1) 画一段 90° 弧（shape 工具真实鼠标）；
2) 在页面里给 `arcSetAngle / arcResample / rebuildWBody / buildMatterBody / bndSegs`
   套一层**透明记录壳**（原函数照跑，只记调用前后的 B.x/B.y/th/ell.lcx/rx 与耗时）；
3) 真实鼠标抓 `#ark1` 沿「把弧拉长」的方向一路拖（分多步、每步后采样）；
4) 打出发散起始点与那一帧的调用序列 ⇒ 定位是哪一环把量级放大。

判据：
  E1 复现：拖动过程中 |B.x| 或 |B.y| 超出视口 3 倍（>4200）视为发散；
  E2 定位：发散点上一步的调用栈里，**放大比**最大的那个环节（post/pre 比值）报出来。
"""
import sys
import math
import os

from _harness import Suite

# 允许用 R330_HTML 指定被测文件（对照臂用；默认 index.html）
TARGET = os.environ.get("R330_HTML", "index.html")

# ---------------------------------------------------------------- 页面侧打桩
JS_STUB = """()=>{
  if(window.__stubOn)return 'already';
  window.__stubOn=true;
  window.__tr=[];
  window.__bodies=[];
  var names=['arcSetAngle','arcResample','rebuildWBody','buildMatterBody','bndSegs','segCompound'];
  /* ★★仪器纪律：探针**绝不许抛异常** —— 一旦抛，异常会顺着产品调用栈往外传，
   *   把产品流程本身打断（首次运行实测：这里 `e.lcx.toFixed` 在字段缺失时抛
   *   "Cannot read properties of undefined (reading 'toFixed')"，产品 rebuildWBody
   *   被打断 ⇒ B.mb 恒为 null，读数全废，还差点把这当成产品 bug）。全部走 nf()。 */
  function nf(v,d){return (typeof v==='number'&&isFinite(v))?+v.toFixed(d==null?3:d):null;}
  function snap(B){
    if(!B)return null;
    var e=B.ell;
    var bb=null;
    if(B.pts&&B.pts.length){
      var n0=1e9,n1=-1e9,m0=1e9,m1=-1e9,bad=0;
      for(var i=0;i<B.pts.length;i++){
        var p=B.pts[i];
        if(!p||!isFinite(p[0])||!isFinite(p[1])){bad++;continue;}
        if(p[0]<n0)n0=p[0];if(p[0]>n1)n1=p[0];
        if(p[1]<m0)m0=p[1];if(p[1]>m1)m1=p[1];
      }
      if(bad)bb='BAD'+bad; else bb=[nf(n1-n0),nf(m1-m0)];
    }
    return {x:nf(B.x),y:nf(B.y),th:nf(B.th,4),
            lcx:e?nf(e.lcx):null, lcy:e?nf(e.lcy):null,
            rx:e?nf(e.rx):null, a0:e?nf(e.a0,4):null, a1:e?nf(e.a1,4):null,
            npts:B.pts?B.pts.length:0, bbox:bb,
            mbx:(B.mb&&B.mb.position)?nf(B.mb.position.x):null,
            mby:(B.mb&&B.mb.position)?nf(B.mb.position.y):null,
            nparts:(B.mb&&B.mb.parts)?B.mb.parts.length:0,
            isStatic:B.mb?!!B.mb.isStatic:null,
            fixed:!!B.fixed, lock:!!B.editLock};
  }
  window.__snapBody=function(){
    for(var i=0;i<bodies.length;i++){
      var B=bodies[i];
      if(B.kind==='W'&&B.ell&&!B.dead)return snap(B);
    }
    return null;
  };
  window.__snapAll=function(){
    var out=[];
    for(var i=0;i<bodies.length;i++){
      var B=bodies[i];
      if(B.kind==='W'&&B.ell&&!B.dead)out.push(snap(B));
    }
    return out;
  };
  for(var k=0;k<names.length;k++)(function(nm){
    var orig=window[nm];
    if(typeof orig!=='function'){window['__missing_'+(window.__miss=(window.__miss||0)+1)]=nm;return;}
    window[nm]=function(){
      var B=arguments[0];
      var pre=snap(B);
      var t0=performance.now();
      var r=orig.apply(this,arguments);
      var t1=performance.now();
      if(window.__tr.length<20000){
        /* ★★环增益取证（本轮核心）：同时记下**指针**与**椭圆圆心的世界坐标**。
         *   `arcSetAngle` 的 na 来自「指针相对**当前** wc 的世界角」（pointermove 的
         *   arcedit 分支），而重建会把 wc 搬走 ⇒ 这是一个闭合成环的反馈：
         *       指针固定 → wc 动 → 指针相对 wc 的角变 → a1 变 → pts 变 → 质心动 → wc 再动 …
         *   记录 pwx/pwy（指针）与 wcx/wcy（圆心）就能直接算环增益 |Δwc| / |Δ指针角|。*/
        var wc=null;
        try{wc=arcWorldCenter(B);}catch(e){}
        window.__tr.push({f:nm,n:(window.__seq=(window.__seq||0)+1),
                          pre:pre,post:snap(B),ms:+(t1-t0).toFixed(2),
                          px:(typeof pointer!=='undefined')?pointer.x:null,
                          py:(typeof pointer!=='undefined')?pointer.y:null,
                          wcx:wc?+wc.x.toFixed(3):null, wcy:wc?+wc.y.toFixed(3):null,
                          arg1:(nm==='arcSetAngle')?arguments[1]:null,
                          arg2:(nm==='arcSetAngle')?arguments[2]:null});
      }
      return r;
    };
  })(names[k]);
  return 'ok';
}"""

ARB = """()=>{
  var out=null;
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(B.kind==='W'&&B.ell&&!B.dead){out=B;}
  }
  if(!out)return null;
  var e=out.ell,c=Math.cos(out.th||0),s=Math.sin(out.th||0);
  return {n_:1, x:out.x, y:out.y, th:out.th||0,
          wcx:out.x+e.lcx*c-e.lcy*s, wcy:out.y+e.lcx*s+e.lcy*c,
          rx:e.rx, ry:e.ry, a0:e.a0, a1:e.a1,
          p0:{x:out.x+(e.lcx+Math.cos(e.a0)*e.rx)*c-(e.lcy+Math.sin(e.a0)*e.ry)*s,
              y:out.y+(e.lcx+Math.cos(e.a0)*e.rx)*s+(e.lcy+Math.sin(e.a0)*e.ry)*c},
          p1:{x:out.x+(e.lcx+Math.cos(e.a1)*e.rx)*c-(e.lcy+Math.sin(e.a1)*e.ry)*s,
              y:out.y+(e.lcx+Math.cos(e.a1)*e.rx)*s+(e.lcy+Math.sin(e.a1)*e.ry)*c}};
}"""


def fmt(r):
    if r is None:
        return "None"
    return ("x=%.2f y=%.2f th=%.3f° | ell(lc=%.2f,%.2f rx=%.2f a0=%.2f° a1=%.2f°)"
            % (r["x"], r["y"], math.degrees(r["th"]), r["wcx"] - r["x"], r["wcy"] - r["y"],
               r["rx"], math.degrees(r["a0"]), math.degrees(r["a1"])))


def main():
    with Suite(viewport=(1400, 900), html=TARGET) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        print("stub:", pg.evaluate(JS_STUB))

        # ---- 画一段 90° 弧（真实鼠标，按下点=圆心、松开点=弧中点方向）
        pg.click('#ttoggle')
        pg.wait_for_timeout(250)
        pg.click('[data-tool="shape"]')
        pg.wait_for_timeout(300)
        pg.click('[data-shape="arc"]')
        pg.wait_for_timeout(300)

        cx, cy, R = 560.0, 430.0, 150.0
        pg.mouse.move(cx, cy)
        pg.mouse.down()
        pg.mouse.move(cx + R * 0.5, cy - R * 0.3, steps=6)
        pg.mouse.move(cx + R, cy, steps=6)
        pg.wait_for_timeout(80)
        pg.mouse.up()
        pg.wait_for_timeout(400)
        pg.mouse.move(40, 40)
        # ★等弧落地静止（出生即自由落体，若不静置，读到的 p1 是出生帧的旧位置
        #   ⇒ 指针悬停到空气里 ⇒ arcHov 挂不上 ⇒ #ark1 不亮，首次运行就是这样「假 FAIL」的）
        pg.wait_for_timeout(2200)

        rec0 = pg.evaluate(ARB)
        print("=== 出生（静置后）===")
        print("   ", fmt(rec0))
        if rec0 is None:
            print("  FAIL E0 没有画出弧")
            s.failed.append("E0")
            print("R330_ALL_OK:", not s.failed)
            return 1

        # ---- 冻结：让弧不再自己滚（否则悬停点算出来就过期，arcHov 挂不上）----
        #   真实用户也会先摆好位置再拖手柄；冻结只是去掉「随机滚动」这个噪声源。
        print("  freeze:", pg.evaluate("""()=>{
          for(var i=0;i<bodies.length;i++){var B=bodies[i];
            if(B.kind==='W'&&B.ell&&!B.dead){
              B.fixed=true;B.vx=0;B.vy=0;B.om=0;
              if(B.mb)Matter.Body.setStatic(B.mb,true);
              return true;}}
          return false;}"""))
        pg.wait_for_timeout(200)
        rec0 = pg.evaluate(ARB)
        print("=== 冻结后 ===")
        print("   ", fmt(rec0))

        # ---- 抓到 #ark1（先悬停到**弧中点**上让 hoverW 挂上，再移到端点）
        midx = (rec0["wcx"] + rec0["p0"]["x"] + rec0["p1"]["x"]) / 3.0
        midy = (rec0["wcy"] + rec0["p0"]["y"] + rec0["p1"]["y"]) / 3.0
        pg.mouse.move(midx, midy)
        pg.wait_for_timeout(200)
        hov = pg.evaluate("()=>({hoverW:hoverW?hoverW.wshape:null, arcHov:arcHov?1:0, "
                          "on0:document.getElementById('ark0').classList.contains('on')})")
        print("  悬停中点后:", hov)
        if not hov["on0"]:
            # 兜底：直接在弧的采样点上找一个 nearInk 命中的位置
            hit = pg.evaluate("""()=>{
              for(var i=0;i<bodies.length;i++){var B=bodies[i];
                if(B.kind!=='W'||!B.ell||B.dead)continue;
                var c=Math.cos(B.th||0),s=Math.sin(B.th||0);
                for(var k=0;k<B.pts.length;k++){
                  var p=B.pts[k];
                  var wx=B.x+p[0]*c-p[1]*s, wy=B.y+p[0]*s+p[1]*c;
                  if(nearInk(B,wx,wy))return {x:wx,y:wy};}}
              return null;}""")
            print("  兜底墨迹点:", hit)
            if hit:
                pg.mouse.move(hit["x"], hit["y"])
                pg.wait_for_timeout(250)

        pg.mouse.move(rec0["p1"]["x"], rec0["p1"]["y"])
        pg.wait_for_timeout(250)
        h = pg.evaluate("()=>{var e=document.getElementById('ark1');var r=e.getBoundingClientRect();"
                        "return {x:r.x+r.width/2,y:r.y+r.height/2,on:e.classList.contains('on')};}")
        print("  #ark1:", h)
        if not h["on"]:
            print("  FAIL E0b #ark1 未显示（arcHov 没挂上）")
            s.failed.append("E0b")
            print("R330_ALL_OK:", not s.failed)
            return 1

        # ---- 真实拖动：沿圆周把端点**拉长**（一路顺角度增加方向绕）
        pg.evaluate("()=>{window.__tr=[];window.__seq=0;return 1;}")
        pg.mouse.move(h["x"], h["y"])
        pg.wait_for_timeout(60)
        pg.mouse.down()
        pg.wait_for_timeout(80)

        print("\n=== 拖动采样（每步 15° 绕行，半径固定）===")
        rec = pg.evaluate(ARB)
        wcx, wcy, rr = rec["wcx"], rec["wcy"], rec["rx"]
        steps = []
        a1_0 = math.degrees(rec["a1"])
        boom_at = None
        for k in range(24):
            deg = a1_0 + 15.0 * (k + 1)
            tx = wcx + math.cos(math.radians(deg)) * rr
            ty = wcy + math.sin(math.radians(deg)) * rr
            pg.mouse.move(tx, ty, steps=3)
            pg.wait_for_timeout(45)
            r = pg.evaluate(ARB)
            steps.append((deg, r))
            tag = ""
            if r and (abs(r["x"]) > 4200 or abs(r["y"]) > 4200):
                tag = "  ★★发散"
                if boom_at is None:
                    boom_at = k
            print("  step %2d  目标世界角 %7.1f°  %s%s" % (k, deg, fmt(r), tag))

        # ---- 环增益专项：只做「指针固定不动」的纯环暴露，逐步打印 ----
        print("\n=== 臂 C（环暴露）：指针**固定在屏幕一点**，连续调 pointermove 分支 ===")
        pg.evaluate("""()=>{
          for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
            if(B.kind==='W'){if(B.mb&&MW)Matter.Composite.remove(MW.wLayer,B.mb);B.dead=true;}}
          var r=shapeArcPts(560,420,150,150,0,Math.PI/2);
          var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
          window.__ARC=B;B.vx=0;B.vy=0;B.om=0;
          if(B.mb)Matter.Body.setStatic(B.mb,true);
          var bc=arcWorldCenter(B);B.th=Math.PI/4;
          if(B.mb)Matter.Body.setAngle(B.mb,B.th);
          var ac=arcWorldCenter(B);B.x+=bc.x-ac.x;B.y+=bc.y-ac.y;
          if(B.mb)Matter.Body.setPosition(B.mb,{x:B.x,y:B.y});
          arcResample(B);
          return 1;}""")
        pg.wait_for_timeout(120)
        print("  %-5s %10s %13s %13s | %13s %13s" % ("k", "a1°", "x", "y", "wc.x", "wc.y"))
        for k in range(30):
            info = pg.evaluate("""()=>{
              var Ab=window.__ARC;
              var wcA=arcWorldCenter(Ab);
              var dxA=300-wcA.x, dyA=200-wcA.y;
              arcSetAngle(Ab,1,arcParamFromWorldAng(Ab,snapAngle90(Math.atan2(dyA,dxA))));
              var w2=arcWorldCenter(Ab);
              return {a1:Ab.ell.a1,x:Ab.x,y:Ab.y,wcx:w2.x,wcy:w2.y,npts:Ab.pts.length,
                      nan:!isFinite(Ab.x)||!isFinite(Ab.ell.a1)};}""")
            if k < 8 or k % 5 == 4 or info["nan"]:
                print("  %-5d %10.3f %13.3f %13.3f | %13.3f %13.3f%s"
                      % (k, math.degrees(info["a1"]) if not info["nan"] else float('nan'),
                         info["x"], info["y"], info["wcx"], info["wcy"],
                         "  ★NaN" if info["nan"] else ""))
            if info["nan"]:
                break

        # ---- 第二臂（更接近用户描述）：**快速大幅乱拖**，指针远离圆心、来回甩 ----
        #   用户原话是「拖两端加长延生时不断抽搐」，录制里按住 3.8s 且期间位置发散。
        #   绕圆周匀速走太"温柔"，换成 ①拉到画面四角 ②来回猛甩 ③瞬移到远离圆弧处。
        print("\n=== 臂 B：快速大幅乱拖（指针远离圆弧）===")
        recB = pg.evaluate(ARB)
        boomB = None
        targets = []
        for k in range(10):
            targets.append((60 + (k % 2) * 1280, 60 + (k % 3) * 380))
        for k, (tx, ty) in enumerate(targets):
            pg.mouse.move(tx, ty, steps=2)
            pg.wait_for_timeout(35)
            r = pg.evaluate(ARB)
            tag = ""
            if r and (abs(r["x"]) > 4200 or abs(r["y"]) > 4200):
                tag = "  ★★发散"
                if boomB is None:
                    boomB = k
            print("  bstep %2d  指针(%4d,%4d)  %s%s" % (k, tx, ty, fmt(r), tag))
            if tag and k >= (boomB or 0) + 3:
                break
        pg.mouse.up()
        pg.wait_for_timeout(300)

        print("\n=== 打桩调用序列（最后 40 条）===")
        tr = pg.evaluate("()=>window.__tr")
        for e in tr[-40:]:
            pre, post = e["pre"], e["post"]

            def g(d, kk):
                return None if d is None else d.get(kk)
            print("  #%-5s %-14s %-10s x %s -> %s | y %s -> %s | a1 %s -> %s"
                  % (e["n"], e["f"], "%.2fms" % e["ms"],
                     g(pre, "x"), g(post, "x"), g(pre, "y"), g(post, "y"),
                     g(pre, "a1"), g(post, "a1")))

        # ---- 打桩的**调用计数**（看清哪条路被反复走）----
        cnt = {}
        for e in tr:
            cnt[e["f"]] = cnt.get(e["f"], 0) + 1
        print("\n=== 调用计数 ===")
        print("  ", cnt)
        print("\n=== 现场 ===")
        print("  bodies:", pg.evaluate("()=>window.__snapAll()"))
        print("  stub 缺失:", pg.evaluate("()=>Object.keys(window).filter(function(k){return k.indexOf('__missing_')===0;}).length"))

        s.chk("E1 拖动中体位置发散（|x| 或 |y| > 4200 = 3×视口宽；臂 A 绕行 / 臂 B 乱拖）",
              (boom_at is not None) or (boomB is not None),
              "臂A step=%s  臂B step=%s" % (boom_at, boomB))
        errs = [x for x in s.pageerrors if 'ResizeObserver' not in x]
        s.chk("E2 全程无 JS 异常（探针自身不许抛）", not errs, str(errs[:3]))
        print("pageerrors:", s.pageerrors[:5])
        print("R330_ALL_OK:", not s.failed)
        return 0


if __name__ == "__main__":
    sys.exit(main())