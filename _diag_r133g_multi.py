# -*- coding: utf-8 -*-
"""_diag_r133g_multi.py —— 用户 2026-10-07 六条反馈的**证据采集台**。

纪律：只读产品 + 出 PNG + 打印，**绝不修改任何文件**、不入册。每个动作独立 try，任何一步
失败只打印，**绝不抛异常**（绝不打断产品）。

采集四组证据（对应六条反馈）：
  A  工具条 `.tbtn` 的 computed style（当前 vs 线上 R132-10v）+ 左上角对照截图
     ← 反馈①「怎么左边的下拉框里面的 ui 变了？以前都有那个框的呀」
  B  参数面板排版：`#pbox` 内**超出面板框**的元素清单 + 底部整句文案扫描 + 整块截图
     ← 反馈⑥「排版也没排好，很多都超出这个窗口了」「把下面的说明性文字给删掉」
  C  **真实撞墙**（走 `stepPhysics` 的 `shatterIfFast`，不是直接调 `shatter`）逐帧记录：
     `bodies` 位置 / 实体自己的点数 / `retiredTrails` 条数 / 每帧 stroke 次数
     ← 反馈③「这个字符为什么用力撞到墙壁后，轨迹会自动关闭？」
  D  轨迹**段数**计量（一帧内 stroke 次数）+ 近景放大截图（dsf=3）
     ← 反馈④「还是一段一段的，还有很多个点在轨迹中，你就不能就搞成那种线条轨迹吗」
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
def U(f):
    return "file:///" + os.path.join(HERE, f).replace("\\", "/")

FAILS = []
def shot(pg, name, clip=None, sel=None):
    try:
        p = os.path.join(HERE, name)
        if sel:
            pg.locator(sel).screenshot(path=p, timeout=10000)
        else:
            pg.screenshot(path=p, clip=clip)
        print("   [IMG] %s" % name)
        return True
    except Exception as e:
        FAILS.append("%s <- %s" % (name, str(e)[:120]))
        print("   [IMG-FAIL] %s <- %s" % (name, str(e)[:120]))
        return False

def probe_toolbar(pg, tag):
    """读 `.tbtn` 的**实际生效**样式（computed）—— 这是「框在不在」的产品级证据。"""
    try:
        r = pg.evaluate("""()=>{
          var bs=document.querySelectorAll('#trow .tbtn');
          var b=bs[0]; if(!b)return {n:0};
          var cs=getComputedStyle(b);
          var rw=document.getElementById('trow');
          var rcs=rw?getComputedStyle(rw):null;
          var rr=rw?rw.getBoundingClientRect():null;
          return {n:bs.length,
            border:cs.borderTopColor+' | '+cs.borderTopWidth,
            bg:cs.backgroundColor, radius:cs.borderRadius, flex:cs.flex,
            padding:cs.padding, size:cs.width+'x'+cs.height,
            rowBorder:(rcs?rcs.borderTopColor+' | '+rcs.borderTopWidth:null),
            rowBg:(rcs?rcs.backgroundColor:null),
            rowDisplay:(rw?getComputedStyle(rw).display:null),
            rowRect:(rr?[Math.round(rr.left),Math.round(rr.top),
                          Math.round(rr.width),Math.round(rr.height)]:null)};
        }""")
    except Exception as e:
        print("   [PROBE-FAIL] %s <- %s" % (tag, str(e)[:120]))
        return None
    print("   [%s] 按钮数=%s" % (tag, r.get("n")))
    print("        .tbtn  边框=%s   底色=%s   圆角=%s   flex=%s  padding=%s  尺寸=%s"
          % (r.get("border"), r.get("bg"), r.get("radius"), r.get("flex"),
             r.get("padding"), r.get("size")))
    print("        .trow  边框=%s   底色=%s   display=%s  rect=%s"
          % (r.get("rowBorder"), r.get("rowBg"), r.get("rowDisplay"), r.get("rowRect")))
    return r

try:
    with sync_playwright() as pw:
        b = pw.chromium.launch()

        # ======================================================================
        # A. 工具条：当前版
        # ======================================================================
        print("=" * 74)
        print("A. 工具条（当前 R133f）")
        ERR = []
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        pg.on("pageerror", lambda e: ERR.append(str(e)))
        pg.goto(U("index.html"))
        pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
        pg.wait_for_timeout(700)
        pg.evaluate("""()=>{ if(typeof setUIMode==='function')setUIMode('desktop');
          if(typeof applyUIModeClasses==='function')applyUIModeClasses(); return true;}""")
        pg.wait_for_timeout(300)
        pg.evaluate("()=>{var t=document.getElementById('ttoggle');if(t)t.click();return true;}")
        pg.wait_for_timeout(500)
        probe_toolbar(pg, "当前 R133f")
        shot(pg, "_diag_r133g_A1_tb_now.png", clip={"x": 0, "y": 0, "width": 420, "height": 190})

        # ---- A2. 线上 R132-10v 对照 ----
        print("-" * 74)
        print("A2. 工具条（线上 R132-10v 源）")
        pg2 = b.new_page(viewport={"width": 1440, "height": 900})
        try:
            pg2.goto(U("_push_r413/index.html"))
            pg2.wait_for_timeout(1800)
            pg2.evaluate("()=>{var t=document.getElementById('ttoggle');if(t)t.click();return true;}")
            pg2.wait_for_timeout(600)
            probe_toolbar(pg2, "线上 R132-10v")
            shot(pg2, "_diag_r133g_A2_tb_old.png",
                 clip={"x": 0, "y": 0, "width": 420, "height": 190})
        except Exception as e:
            print("   [A2-FAIL] %s" % str(e)[:140])
        try:
            pg2.close()
        except Exception:
            pass

        # ======================================================================
        # B. 面板排版（展开轨迹外观后）
        # ======================================================================
        print("=" * 74)
        print("B. 参数面板排版（轨迹外观展开态）")
        pg.evaluate("""()=>{
          if(typeof clearAll==='function')clearAll();
          if(typeof closeParams==='function')closeParams();
          var o=shapeOutline('rect',430,240,150,150);
          var A=mkBoundary(o.pts,{shape:o.shape});
          window.__A=A; openParams(A); return true;}""")
        pg.wait_for_timeout(1200)
        pg.evaluate("""()=>{var t=document.getElementById('ptrail');
          var b=t&&t.querySelector('[data-trailappear]');if(b)b.click();return true;}""")
        pg.wait_for_timeout(700)
        ov = pg.evaluate("""()=>{
          var pbox=document.getElementById('pbox');
          if(!pbox)return null;
          var pr=pbox.getBoundingClientRect();
          var out={pbox:[Math.round(pr.left),Math.round(pr.top),
                         Math.round(pr.width),Math.round(pr.height)],
                   vw:window.innerWidth, vh:window.innerHeight,
                   clientH:pbox.clientHeight, scrollH:pbox.scrollHeight,
                   over:[], texts:[]};
          var all=pbox.querySelectorAll('*');
          for(var i=0;i<all.length;i++){
            var e=all[i], r=e.getBoundingClientRect();
            if(r.width<=0||r.height<=0)continue;
            if(r.right>pr.right+0.5||r.left<pr.left-0.5||r.bottom>pr.bottom+0.5){
              out.over.push({tag:e.tagName.toLowerCase(),
                cls:String(e.className||'').slice(0,34), id:e.id||'',
                txt:String(e.textContent||'').trim().slice(0,26),
                r:[Math.round(r.left),Math.round(r.top),
                   Math.round(r.width),Math.round(r.height)]});
              if(out.over.length>=14)break;
            }
          }
          try{
            var ls=pbox.innerText.split('\\n');
            for(var k=0;k<ls.length;k++){
              var s=ls[k].trim();
              if(s.length>8)out.texts.push(s.slice(0,46));
            }
          }catch(e2){}
          return out;}""")
        if ov:
            print("   pbox rect=%s  视口=%dx%d  clientH=%s scrollH=%s  %s"
                  % (ov["pbox"], ov["vw"], ov["vh"], ov["clientH"], ov["scrollH"],
                     "★溢出(scrollH>clientH)" if ov["scrollH"] > ov["clientH"] else "无纵向溢出"))
            print("   超出面板框的元素 %d 个：" % len(ov["over"]))
            for o in ov["over"]:
                print("     - <%s class=%r id=%r> %r  rect=%s"
                      % (o["tag"], o["cls"], o["id"], o["txt"], o["r"]))
            print("   面板内整句文案（len>8）：")
            for t in ov["texts"][:14]:
                print("     · %s" % t)
        shot(pg, "_diag_r133g_B1_panel_open.png", sel="#panel")
        shot(pg, "_diag_r133g_B2_pbox_open.png", sel="#pbox")
        shot(pg, "_diag_r133g_B3_page.png")

        # ======================================================================
        # C. 真实撞墙（走 stepPhysics 的 shatterIfFast）
        # ======================================================================
        print("=" * 74)
        print("C. 真实撞墙逐帧记录")
        pg.evaluate("""()=>{
          if(typeof closeParams==='function')closeParams();
          if(typeof clearAll==='function')clearAll();
          /* 每帧 stroke 计数：drawTrails 是本帧最先跑的绘制，总数里它占一份，
             撞前/撞后对比即可判「轨迹是否还在被画」。 */
          if(!window.__STKHOOK){
            window.__STKHOOK=1; window.__STKN=0;
            var _s=CanvasRenderingContext2D.prototype.stroke;
            CanvasRenderingContext2D.prototype.stroke=function(){
              window.__STKN++; return _s.apply(this,arguments);};
          }
          window.__STKN=0;
          var S=spawnWhole(WHOLE_PRESETS[0],700,300);
          window.__S=S; S.trailOn=1;
          S.trailCfg={color:'#111111',dash:false,life:2.5,fade:true};
          window.__LOG=[];
          if(!window.__LOOPON){
            window.__LOOPON=1;
            (function loop(){
              var B=window.__S;
              var v=window.__STKN; window.__STKN=0;
              window.__LOG.push({k:window.__LOG.length,
                inB:(typeof bodies!=='undefined'&&B)?bodies.indexOf(B):-9,
                pts:(B&&B.trail)?B.trail.length:-2,
                ret:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1,
                stk:v});
              if(window.__LOG.length>900)window.__LOG.shift();
              requestAnimationFrame(loop);
            })();
          }
          return true;}""")
        pg.wait_for_timeout(2500)
        meta = pg.evaluate("""()=>{var S=window.__S;
          return {kind:S&&S.kind, hasG:!!(S&&S.hasG), massG:!!(S&&S.massG),
                  memN:(S&&S.mem)?S.mem.length:-1,
                  glyphN:(S&&S.glyphs)?S.glyphs.length:-1,
                  hh:S?S.hh:null, y:S?Math.round(S.y):null,
                  groundY:(typeof groundY!=='undefined')?groundY:null,
                  SH:(typeof SHATTER_SPEED!=='undefined')?SHATTER_SPEED:null,
                  GRAV:(typeof GRAV!=='undefined')?GRAV:null};}""")
        print("   物体: kind=%s hasG=%s massG=%s mem=%s glyphs=%s hh=%s y=%s ｜ groundY=%s SHATTER=%s GRAV=%s"
              % (meta["kind"], meta["hasG"], meta["massG"], meta["memN"], meta["glyphN"],
                 meta["hh"], meta["y"], meta["groundY"], meta["SH"], meta["GRAV"]))
        pre = pg.evaluate("""()=>{var S=window.__S,L=(S&&S.trail)||[];
          var lx=[],ly=[]; for(var i=0;i<L.length;i++){lx.push(L[i].x);ly.push(L[i].y);}
          return {n:L.length,
                  box:(L.length?[Math.round(Math.min.apply(null,lx)),Math.round(Math.min.apply(null,ly)),
                                 Math.round(Math.max.apply(null,lx)),Math.round(Math.max.apply(null,ly))]:null)};}""")
        print("   撞前点数=%s bbox=%s" % (pre["n"], pre["box"]))
        # 给一个**向下的大速度**并贴到地面正上方 ⇒ 下一帧 stepPhysics 里 cyp+hh>groundY 成立
        pg.evaluate("""()=>{var S=window.__S;
          var gy=(typeof groundY!=='undefined')?groundY:(H-40);
          S.y=gy-(S.hh||20)-2; S.vy=2600; S.vx=0; return true;}""")
        pg.wait_for_timeout(1200)
        after = pg.evaluate("""()=>{var S=window.__S;
          var L=(S&&S.trail)||[];
          return {inB:bodies.indexOf(S), pts:(S&&S.trail)?S.trail.length:-2,
                  retired:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1,
                  en:trailEnabled(S),
                  letters:(typeof freeL!=='undefined')?freeL.length:-1};}""")
        print("   撞后: 在bodies=%s 实体点数=%s 退役表=%s 条 enabled=%s 自由字母=%s"
              % (after["inB"], after["pts"], after["retired"], after["en"], after["letters"]))
        # 逐帧表（只打关键变化）
        log = pg.evaluate("()=>window.__LOG")
        print("   逐帧（每 8 帧一行，共 %d 帧）：" % len(log))
        for i in range(0, len(log), 8):
            r = log[i]
            print("     #%-4s inBodies=%-3s 实体点=%-4s 残影=%-2s stroke=%s"
                  % (r["k"], r["inB"], r["pts"], r["ret"], r["stk"]))
        shot(pg, "_diag_r133g_C1_after_shatter.png")
        if pre["box"]:
            bx = pre["box"]
            clip_c = {"x": max(0, bx[0] - 40), "y": max(0, bx[1] - 40),
                      "width": min(bx[2] - bx[0] + 80, 1440 - max(0, bx[0] - 40)),
                      "height": min(bx[3] - bx[1] + 80, 900 - max(0, bx[1] - 40))}
            shot(pg, "_diag_r133g_C2_trail_zone_after.png", clip=clip_c)

        # ======================================================================
        # D. 轨迹段数 + 近景
        # ======================================================================
        print("=" * 74)
        print("D. 轨迹段数计量（一段一段 = stroke 次数）")
        pg.evaluate("""()=>{
          if(typeof closeParams==='function')closeParams();
          if(typeof clearAll==='function')clearAll();
          GRAV=0;
          var S=spawnWhole(WHOLE_PRESETS[0],330,650);
          window.__S2=S; S.trailOn=1;
          S.trailCfg={color:'#111111',dash:false,life:6,fade:true};
          window.__MX=330; window.__MOVE=1;
          (function loop2(){
            if(!window.__MOVE)return;
            var B=window.__S2;
            if(B){ window.__MX+=3.0; if(window.__MX>1180)window.__MX=1180;
              B.x=window.__MX; B.y=650-55*Math.sin((window.__MX-330)/120);
              B.vx=0; B.vy=0; }
            requestAnimationFrame(loop2);
          })();
          return true;}""")
        pg.wait_for_timeout(3400)
        seg = pg.evaluate("""()=>{var S=window.__S2,L=(S&&S.trail)||[];
          var xs=[],ys=[]; for(var i=0;i<L.length;i++){xs.push(L[i].x);ys.push(L[i].y);}
          return {n:L.length,
                  box:(L.length?[Math.round(Math.min.apply(null,xs)),Math.round(Math.min.apply(null,ys)),
                                 Math.round(Math.max.apply(null,xs)),Math.round(Math.max.apply(null,ys))]:null),
                  NA:(typeof TRAIL_NA!=='undefined')?TRAIL_NA:-1,
                  stkRecent:(window.__LOG&&window.__LOG.length)?
                            window.__LOG[window.__LOG.length-1].stk:-1};}""")
        print("   长轨迹点数=%s bbox=%s ｜ TRAIL_NA=%s ｜ 末帧 stroke 总数=%s"
              % (seg["n"], seg["box"], seg["NA"], seg["stkRecent"]))
        pg.evaluate("()=>{window.__MOVE=0;return true;}")
        pg.wait_for_timeout(150)
        if seg["box"]:
            bx = seg["box"]
            shot(pg, "_diag_r133g_D1_trail_full.png",
                 clip={"x": max(0, bx[0] - 30), "y": max(0, bx[1] - 40),
                       "width": min(bx[2] - bx[0] + 60, 1440 - max(0, bx[0] - 30)),
                       "height": min(bx[3] - bx[1] + 80, 900 - max(0, bx[1] - 40))})
        try:
            pg.close()
        except Exception:
            pass

        # ---- D2. 近景放大（dsf=3）----
        print("-" * 74)
        print("D2. 轨迹近景放大（device_scale_factor=3）")
        pg3 = b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=3)
        try:
            pg3.goto(U("index.html"))
            pg3.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
            pg3.wait_for_timeout(700)
            pg3.evaluate("""()=>{ if(typeof setUIMode==='function')setUIMode('desktop');
              if(typeof applyUIModeClasses==='function')applyUIModeClasses(); return true;}""")
            pg3.evaluate("""()=>{
              if(typeof clearAll==='function')clearAll();
              GRAV=0;
              var S=spawnWhole(WHOLE_PRESETS[0],300,600);
              window.__S3=S; S.trailOn=1;
              S.trailCfg={color:'#111111',dash:false,life:6,fade:true};
              window.__MX=300; window.__MOVE=1;
              (function l3(){
                if(!window.__MOVE)return;
                var B=window.__S3;
                if(B){ window.__MX+=2.0; if(window.__MX>900)window.__MX=900;
                  B.x=window.__MX; B.y=600; B.vx=0;B.vy=0; }
                requestAnimationFrame(l3);
              })();
              return true;}""")
            pg3.wait_for_timeout(3600)
            pg3.evaluate("()=>{window.__MOVE=0;return true;}")
            pg3.wait_for_timeout(200)
            r3 = pg3.evaluate("""()=>{var S=window.__S3,L=(S&&S.trail)||[];
              var xs=[],ys=[]; for(var i=0;i<L.length;i++){xs.push(L[i].x);ys.push(L[i].y);}
              return {n:L.length,
                box:(L.length?[Math.round(Math.min.apply(null,xs)),Math.round(Math.min.apply(null,ys)),
                               Math.round(Math.max.apply(null,xs)),Math.round(Math.max.apply(null,ys))]:null)};}""")
            print("   点数=%s bbox=%s" % (r3["n"], r3["box"]))
            if r3["box"]:
                bx = r3["box"]
                # 中段一小块（240x120 世界像素 → dsf3 = 720x360 PNG），放大看接缝
                cx = int((bx[0] + bx[2]) / 2)
                cy = int((bx[1] + bx[3]) / 2)
                shot(pg3, "_diag_r133g_D2_zoom_mid.png",
                     clip={"x": max(0, cx - 120), "y": max(0, cy - 60),
                           "width": 240, "height": 120})
                shot(pg3, "_diag_r133g_D3_zoom_tail.png",
                     clip={"x": max(0, bx[2] - 200), "y": max(0, cy - 60),
                           "width": 200, "height": 120})
        except Exception as e:
            print("   [D2-FAIL] %s" % str(e)[:140])
        try:
            pg3.close()
        except Exception:
            pass

        print("=" * 74)
        print("PAGEERRORS:", ERR if ERR else "无")
        print("IMG 失败:", FAILS if FAILS else "无")
        print("DONE")
except Exception as e:
    print("FATAL(非产品): %s" % str(e)[:200])
    print("DONE")
