# -*- coding: utf-8 -*-
"""_shot_r133g.py —— R133g 六条改动的**截图自测**（只读产品 + 出图 + 打印，绝不改文件）。

对照用户 2026-10-07 的六条反馈：
  ① 左侧工具条的「框」回来了          ← 「以前都有那个框的呀」（真因：全局 `.tbtn` 泄漏）
  ② 更新记录只剩最初一条              ← 数据层，本脚本只顺带读一眼
  ③ 撞碎后碎出的字符**继承**轨迹       ← 「为什么用力撞到墙壁后，轨迹会自动关闭？」
  ④ 轨迹是一条线、没有那串圆点        ← 「一段一段的，还有很多个点在轨迹中」
  ⑤ 整个参数面板切进「运动轨迹」次级页 ← 「不是说展开，而是整个这个参数面板进入次级菜单」
  ⑥ 排版不再溢出                      ← 「很多都超出这个窗口了」

纪律：每个动作独立 try，任何一步失败只打印、**绝不抛异常**。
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
    except Exception as e:
        FAILS.append("%s <- %s" % (name, str(e)[:110]))
        print("   [IMG-FAIL] %s <- %s" % (name, str(e)[:110]))

try:
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ERR = []
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        pg.on("pageerror", lambda e: ERR.append(str(e)))
        pg.goto(U("index.html"))
        pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
        pg.wait_for_timeout(800)
        pg.evaluate("""()=>{ if(typeof setUIMode==='function')setUIMode('desktop');
          if(typeof applyUIModeClasses==='function')applyUIModeClasses(); return true;}""")
        pg.wait_for_timeout(300)

        # ============================================================
        print("=" * 74)
        print("① 工具条：框回来了吗")
        pg.evaluate("()=>{var t=document.getElementById('ttoggle');if(t)t.click();return true;}")
        pg.wait_for_timeout(450)
        r1 = pg.evaluate("""()=>{
          var bs=document.querySelectorAll('#trow .tbtn'), b=bs[0];
          if(!b)return {n:0};
          var cs=getComputedStyle(b);
          return {n:bs.length, border:cs.borderTopColor, borderW:cs.borderTopWidth,
                  bg:cs.backgroundColor, radius:cs.borderRadius, flex:cs.flex,
                  padding:cs.padding};}""")
        print("   .tbtn n=%s 边框=%s %s 底色=%s 圆角=%s flex=%s padding=%s"
              % (r1["n"], r1["borderW"], r1["border"], r1["bg"],
                 r1["radius"], r1["flex"], r1["padding"]))
        ok1 = (r1["border"] == "rgb(38, 34, 28)" or "38, 34, 28" in r1["border"]) and \
              ("255, 255, 255" in r1["bg"])
        print("   ⇒ %s（期望边框 rgba(38,34,28,.16)、底色 rgba(255,255,255,.55)）"
              % ("OK 与线上 R132-10v 同款" if ok1 else "★仍不对"))
        shot(pg, "_shot_r133g_01_toolbar.png", clip={"x": 0, "y": 0, "width": 420, "height": 190})

        # ============================================================
        print("=" * 74)
        print("②⑤ 参数面板：一级页只留一行 + 切进「运动轨迹」次级页")
        pg.evaluate("""()=>{
          if(typeof clearAll==='function')clearAll();
          if(typeof closeParams==='function')closeParams();
          var o=shapeOutline('rect',430,240,150,150);
          var A=mkBoundary(o.pts,{shape:o.shape});
          window.__A=A; openParams(A); return true;}""")
        pg.wait_for_timeout(1100)
        r2 = pg.evaluate("""()=>{
          var row=document.getElementById('ptrail');
          var pane=row?row.querySelector('.tpane'):null;
          var sw=row?row.querySelector('[data-trailsw]'):null;
          var ap=row?row.querySelector('[data-trailappear]'):null;
          return {row:!!row, hasPaneInRow:!!pane,
                  sw:!!sw, apText:ap?ap.textContent:null,
                  title:(document.querySelector('#pbox .ptitle')||{}).textContent||null,
                  paneInsideRow:!!pane};}""")
        print("   #ptrail 在=%s ｜行内还有 .tpane=%s（应 False）｜胶囊=%s 外观按钮=%r ｜标题=%r"
              % (r2["row"], r2["hasPaneInRow"], r2["sw"], r2["apText"], r2["title"]))
        shot(pg, "_shot_r133g_02_param_lv1.png", sel="#panel")

        try:
            pg.locator("#ptrail [data-trailappear]").click(timeout=8000)
        except Exception as e:
            FAILS.append("点外观: %s" % str(e)[:100])
        pg.wait_for_timeout(600)
        r3 = pg.evaluate("""()=>{
          var pb=document.getElementById('pbox');
          var pane=document.querySelector('#pane')||document.getElementById('tpane');
          var back=document.getElementById('trailback');
          var pc=document.getElementById('pcontacts');
          var pr=pane?pane.getBoundingClientRect():null, br=pb.getBoundingClientRect();
          var inside=null;
          if(pr){inside=(pr.left>=br.left-2&&pr.right<=br.right+2&&
                         pr.top>=br.top-2&&pr.bottom<=br.bottom+2);}
          return {title:(document.querySelector('#pbox .ptitle')||{}).textContent||null,
                  back:back?back.textContent:null,
                  paneOn:pane?pane.classList.contains('on'):null,
                  paneId:pane?pane.id:null,
                  nctl:pane?pane.querySelectorAll('button,input').length:null,
                  swInPane:document.querySelectorAll('#prows [data-trailsw]').length,
                  contactsOn:pc?pc.classList.contains('on'):null,
                  inside:inside,
                  paneRect:pr?[Math.round(pr.left),Math.round(pr.top),
                               Math.round(pr.width),Math.round(pr.height)]:null,
                  pboxRect:[Math.round(br.left),Math.round(br.top),
                            Math.round(br.width),Math.round(br.height)]};}""")
        print("   次级页：标题=%r 返回按钮=%r ｜ .tpane on=%s id=%s 控件数=%s"
              % (r3["title"], r3["back"], r3["paneOn"], r3["paneId"], r3["nctl"]))
        print("   页内胶囊数=%s ｜底部配对摩擦区 on=%s（次级页应为 False）｜ pane 在面板框内=%s"
              % (r3["swInPane"], r3["contactsOn"], r3["inside"]))
        print("   pane rect=%s ｜ pbox rect=%s" % (r3["paneRect"], r3["pboxRect"]))
        shot(pg, "_shot_r133g_03_trail_subview.png", sel="#panel")
        shot(pg, "_shot_r133g_04_subview_zoom.png", sel="#pbox")

        # ============================================================
        print("=" * 74)
        print("⑥ 排版：还有东西超出面板框吗")
        r4 = pg.evaluate("""()=>{
          var pbox=document.getElementById('pbox');
          var pr=pbox.getBoundingClientRect();
          var out={over:[],vn:document.getElementById('tlifen')?
            (function(){var e=document.getElementById('tlifen'),r=e.getBoundingClientRect();
              return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height),
                      Math.round(r.right)];})():null,
            pboxRight:Math.round(pr.right),
            clientH:pbox.clientHeight, scrollH:pbox.scrollHeight};
          var all=pbox.querySelectorAll('*');
          for(var i=0;i<all.length;i++){
            var e=all[i], r=e.getBoundingClientRect();
            if(r.width<=0||r.height<=0)continue;
            if(r.right>pr.right+0.5||r.left<pr.left-0.5){
              out.over.push({tag:e.tagName.toLowerCase(),
                cls:String(e.className||'').slice(0,26), id:e.id||'',
                right:Math.round(r.right)});
              if(out.over.length>=10)break;
            }
          }
          return out;}""")
        print("   #tlifen rect=%s ｜ 面板右边界=%s ⇒ %s"
              % (r4["vn"], r4["pboxRight"],
                 "★仍溢出" if (r4["vn"] and r4["vn"][4] > r4["pboxRight"] + 0.5) else "不再溢出 OK"))
        print("   横向溢出元素 %d 个：%s" % (len(r4["over"]), r4["over"] if r4["over"] else "无"))
        print("   纵向 clientH=%s scrollH=%s" % (r4["clientH"], r4["scrollH"]))

        # ---- 返回参数页 ----
        try:
            pg.locator("#trailback").click(timeout=8000)
        except Exception as e:
            FAILS.append("点返回: %s" % str(e)[:100])
        pg.wait_for_timeout(500)
        r5 = pg.evaluate("""()=>({
          title:(document.querySelector('#pbox .ptitle')||{}).textContent||null,
          pane:document.querySelectorAll('#pbox .tpane').length,
          back:!!document.getElementById('trailback')})""")
        print("   返回后：标题=%r 面板内 .tpane 数=%s 返回按钮在=%s（应 0/False）"
              % (r5["title"], r5["pane"], r5["back"]))
        shot(pg, "_shot_r133g_05_back_to_param.png", sel="#panel")

        # ============================================================
        print("=" * 74)
        print("③ 撞碎后碎出的字符：继承轨迹（不再是「自动关闭」）")
        pg.evaluate("""()=>{
          if(typeof closeParams==='function')closeParams();
          if(typeof clearAll==='function')clearAll();
          GRAV=0;
          var S=spawnWhole(WHOLE_PRESETS[0],700,300);
          window.__S=S; S.trailOn=1;
          S.trailCfg={color:'#111111',dash:false,life:2.5,fade:true};
          window.__F0=freeL.length;
          return true;}""")
        pg.wait_for_timeout(900)
        pre = pg.evaluate("""()=>({pts:(window.__S.trail?window.__S.trail.length:0),
          on:window.__S.trailOn, f0:window.__F0})""")
        pg.evaluate("()=>{try{shatter(window.__S,'split');}catch(e){return 'ERR:'+e;} return true;}")
        pg.wait_for_timeout(350)
        post = pg.evaluate("""()=>{
          var out=[];
          for(var i=window.__F0;i<freeL.length;i++){
            var L=freeL[i];
            out.push({ch:L.ch, on:(L.trailOn===undefined?'undef':L.trailOn),
                      cfg:L.trailCfg?Object.keys(L.trailCfg).join(','):null,
                      enabled:!!trailEnabled(L)});
          }
          return {letters:out, retired:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1,
                  bodyPts:(window.__S.trail)?window.__S.trail.length:-2};}""")
        print("   碎前：体 trailOn=%s 点数=%s" % (pre["on"], pre["pts"]))
        print("   碎后：退役表=%s 条 ｜ 体点数=%s" % (post["retired"], post["bodyPts"]))
        for L in post["letters"]:
            print("     放生字符 %r  trailOn=%s  trailCfg=%s  enabled=%s"
                  % (L["ch"], L["on"], L["cfg"], L["enabled"]))
        ok3 = all(L["enabled"] for L in post["letters"]) if post["letters"] else False
        print("   ⇒ %s" % ("OK 碎出的字符继承了「开」" if ok3
                           else "★字符仍被关掉（或没放生出字符）"))
        shot(pg, "_shot_r133g_06_shatter_inherit.png")

        # ---- 对照：双击拆分仍应「回默认」 ----
        pg.evaluate("""()=>{
          if(typeof clearAll==='function')clearAll();
          GRAV=0;
          var S=spawnWhole(WHOLE_PRESETS[0],700,300);
          window.__S2=S; S.trailOn=1;
          window.__F1=freeL.length;
          return true;}""")
        pg.wait_for_timeout(600)
        sp = pg.evaluate("""()=>{
          try{ if(typeof splitOne==='function'){splitOne(window.__S2);
            var out=[];
            for(var i=window.__F1;i<freeL.length;i++)
              out.push({ch:freeL[i].ch,on:(freeL[i].trailOn===undefined?'undef':freeL[i].trailOn),
                        enabled:!!trailEnabled(freeL[i])});
            return {ok:true, body:'on='+(window.__S2?window.__S2.trailOn:'gone'), letters:out};
          } return {ok:false};}catch(e){return {ok:false,err:String(e).slice(0,80)};}}""")
        print("   【对照】双击拆分（splitOne）：%s" % (sp if not sp.get("ok") else ""))
        if sp.get("ok"):
            print("     体：%s ｜ 拆出字符：%s" % (sp["body"], sp["letters"]))
            ok4 = all((not L["enabled"]) for L in sp["letters"]) if sp["letters"] else None
            print("     ⇒ %s" % ("OK 拆分仍回默认（R133e 口径保持）" if ok4
                                 else "★拆分后未回默认（或空集）"))
        try:
            pg.close()
        except Exception:
            pass

        # ============================================================
        # D2. 轨迹近景（dsf=3）：那串圆点没了吗
        # ============================================================
        print("=" * 74)
        print("④ 轨迹近景（device_scale_factor=3）—— 圆点还在不在")
        pg3 = b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=3)
        e3 = []
        pg3.on("pageerror", lambda e: e3.append(str(e)))
        try:
            pg3.goto(U("index.html"))
            pg3.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
            pg3.wait_for_timeout(800)
            pg3.evaluate("""()=>{ if(typeof setUIMode==='function')setUIMode('desktop');
              if(typeof applyUIModeClasses==='function')applyUIModeClasses(); return true;}""")
            pg3.evaluate("""()=>{
              if(typeof clearAll==='function')clearAll();
              /* 每帧 stroke 计数 ⇒ 一帧内断了几段 */
              window.__STKN=0;
              var _s=CanvasRenderingContext2D.prototype.stroke;
              CanvasRenderingContext2D.prototype.stroke=function(){
                window.__STKN++; return _s.apply(this,arguments);};
              window.__MAXSTK=0;
              (function tick(){ if(window.__STKN>window.__MAXSTK)window.__MAXSTK=window.__STKN;
                window.__STKN=0; requestAnimationFrame(tick); })();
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
            pg3.wait_for_timeout(3800)
            pg3.evaluate("()=>{window.__MOVE=0;return true;}")
            pg3.wait_for_timeout(200)
            r6 = pg3.evaluate("""()=>{var S=window.__S3,L=(S&&S.trail)||[];
              var xs=[],ys=[]; for(var i=0;i<L.length;i++){xs.push(L[i].x);ys.push(L[i].y);}
              return {n:L.length, maxstk:window.__MAXSTK,
                box:(L.length?[Math.round(Math.min.apply(null,xs)),Math.round(Math.min.apply(null,ys)),
                               Math.round(Math.max.apply(null,xs)),Math.round(Math.max.apply(null,ys))]:null),
                segMin:(typeof TRAIL_SEG_MIN_PTS!=='undefined')?TRAIL_SEG_MIN_PTS:-1,
                segMax:(typeof TRAIL_SEG_MAX!=='undefined')?TRAIL_SEG_MAX:-1};}""")
            print("   点数=%s bbox=%s ｜ TRAIL_SEG_MIN_PTS=%s MAX=%s"
                  % (r6["n"], r6["box"], r6["segMin"], r6["segMax"]))
            exp_seg = min(r6["segMax"], round((r6["n"] - 1) / max(1, r6["segMin"]))) if r6["n"] > 1 else 0
            print("   一帧内 stroke 次数峰值=%s（旧实现 ~96 段；新实现预期 ≈ %s 段 + 其它绘制）"
                  % (r6["maxstk"], exp_seg))
            if r6["box"]:
                bx = r6["box"]
                cx = int((bx[0] + bx[2]) / 2)
                cy = int((bx[1] + bx[3]) / 2)
                shot(pg3, "_shot_r133g_07_zoom_mid.png",
                     clip={"x": max(0, cx - 120), "y": max(0, cy - 60),
                           "width": 240, "height": 120})
                shot(pg3, "_shot_r133g_08_full.png",
                     clip={"x": max(0, bx[0] - 30), "y": max(0, bx[1] - 40),
                           "width": min(bx[2] - bx[0] + 60, 1440 - max(0, bx[0] - 30)),
                           "height": min(bx[3] - bx[1] + 80, 900 - max(0, bx[1] - 40))})
            print("   D2 PAGEERRORS:", e3 if e3 else "无")
        except Exception as e:
            print("   [D2-FAIL] %s" % str(e)[:140])
        try:
            pg3.close()
        except Exception:
            pass

        # ---- 更新记录只剩 1 条 ----
        print("=" * 74)
        print("② 更新记录条数")
        pg4 = b.new_page(viewport={"width": 1440, "height": 900})
        try:
            pg4.goto(U("index.html"))
            pg4.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
            pg4.wait_for_timeout(700)
            r7 = pg4.evaluate("""()=>({n:UPDATE_LOG.length,
              first:(UPDATE_LOG[0]||{}).v, t:(UPDATE_LOG[0]||{}).t})""")
            print("   UPDATE_LOG 条数=%s 首条=%s（%s）" % (r7["n"], r7["first"], r7["t"]))
            print("   ⇒ %s" % ("OK 只剩最初一条（R133b）"
                               if r7["n"] == 1 and r7["first"] == "R133b" else "★不对"))
        except Exception as e:
            print("   [FAIL] %s" % str(e)[:140])
        try:
            pg4.close()
        except Exception:
            pass

        print("=" * 74)
        print("PAGEERRORS(主):", ERR if ERR else "无")
        print("IMG 失败:", FAILS if FAILS else "无")
        print("DONE")
except Exception as e:
    print("FATAL(非产品): %s" % str(e)[:200])
    print("DONE")
