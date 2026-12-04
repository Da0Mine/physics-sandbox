# -*- coding: utf-8 -*-
"""_probe_glyph_follow_place.py —— 公式放置交互判据（2026-12-04 用户要求）。

要求：
  · 电脑版（鼠标）：点面板符号 ⇒ 只**选中并跟随指针**（还没放），移动鼠标时跟着走；
    在画布上**点击**才真正落到点击位置。
  · 触摸板：点第一下选中、再点主界面放置（原 TOUCH_PENDING 语义，本判据只做回归不破坏）。

判据：
  F1 鼠标点面板符号后：进入「跟随态」（MOUSE_FOLLOW 非空），且该符号**尚未进入 freeL**
  F2 移动鼠标：跟随符号的 wx/wy 跟着指针走（误差 < 3px）
  F3 在画布点击：跟随态结束，符号落到点击位置（|落点-点击| < 8px），并成为自由字符
  F4 无 JS 异常
"""
import json
import math
import pathlib
import sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
results = []


def ck(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("OK   " if ok else "FAIL ") + name + ("  | " + detail if detail else ""))


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1432, "height": 751})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto((HERE / "index.html").as_uri())
        pg.wait_for_timeout(1200)

        # 打开符号面板（默认是收起的，字符在屏外）
        try:
            pg.click("#panelToggle", timeout=3000)
            pg.wait_for_timeout(400)
        except Exception as e:
            print("panelToggle 点击失败:", e)
        # 找面板里一个可见的字符（用 m）
        info = pg.evaluate("""()=>{
          var els=Array.from(document.querySelectorAll('#panel .char'));
          var tgt=els.filter(function(e){return (e.textContent||'').trim()==='m';})[0];
          if(!tgt) return {found:false, n:els.length, sample:els.slice(0,6).map(function(e){return e.textContent;})};
          var r=tgt.getBoundingClientRect();
          return {found:true, x:r.left+r.width/2, y:r.top+r.height/2, ch:tgt.textContent.trim()};
        }""")
        print("面板字符:", json.dumps(info, ensure_ascii=False))
        if not info.get("found"):
            ck("F0 前提：面板里找到字符 m", False, json.dumps(info, ensure_ascii=False)[:160])
            br.close()
            ok = all(r[1] for r in results)
            print("\nGLYPH_FOLLOW_ALL_OK:", ok)
            sys.exit(0 if ok else 1)

        # 点面板字符
        pg.mouse.click(info["x"], info["y"])
        pg.wait_for_timeout(250)
        st1 = pg.evaluate("""()=>{
          var mf=(typeof MOUSE_FOLLOW!=='undefined')?MOUSE_FOLLOW:null;
          var inFree=false, lx=null, ly=null;
          try{ if(mf&&mf.d&&typeof freeL!=='undefined') inFree=freeL.indexOf(mf.d)>=0; }catch(e){}
          if(mf&&mf.d){lx=mf.d.wx;ly=mf.d.wy;}
          return {follow:!!mf, hasD:!!(mf&&mf.d), inFree:inFree, wx:lx, wy:ly,
                  state:mf&&mf.d?mf.d.state:null};
        }""")
        print("点面板后:", json.dumps(st1, ensure_ascii=False))
        ck("F1 鼠标点面板符号后进入「跟随态」且**尚未放置**（未进 freeL）",
           st1["follow"] and st1["hasD"] and not st1["inFree"], json.dumps(st1, ensure_ascii=False)[:160])

        # 移动鼠标到某处
        tx, ty = 600, 300
        pg.mouse.move(tx, ty)
        pg.wait_for_timeout(200)
        st2 = pg.evaluate("""()=>{
          var mf=MOUSE_FOLLOW; return {wx:mf&&mf.d?mf.d.wx:null, wy:mf&&mf.d?mf.d.wy:null};
        }""")
        dev = math.hypot((st2["wx"] or -9999) - tx, (st2["wy"] or -9999) - ty)
        ck("F2 鼠标移动时符号**跟随指针**（误差 < 3px）", dev < 3.0,
           "跟随=(%.1f,%.1f) 指针=(%d,%d) 偏差=%.1fpx" % (st2["wx"] or -1, st2["wy"] or -1, tx, ty, dev))

        # 点击画布落点
        cx, cy = 700, 400
        pg.mouse.click(cx, cy)
        pg.wait_for_timeout(300)
        st3 = pg.evaluate("""(arg)=>{
          var mf=(typeof MOUSE_FOLLOW!=='undefined')?MOUSE_FOLLOW:null;
          /* ★落地后字符可能被 promoteFreeLetter 提升成体（mem 含该字符），也可能仍是自由字符
             ⇒ 两处都要查，取离点击位置最近的。 */
          var bestD=1e9, bestKind=null, bestCh=null;
          try{
            for(var i=0;i<freeL.length;i++){
              var L=freeL[i]; if(!L||L.dead)continue;
              var d=Math.hypot((L.wx||0)-arg.x,(L.wy||0)-arg.y);
              if(d<bestD){bestD=d;bestKind='free';bestCh=L.ch;}
            }
          }catch(e){}
          try{
            for(var j=0;j<bodies.length;j++){
              var B=bodies[j]; if(!B||B.dead)continue;
              var d2=Math.hypot((B.x||0)-arg.x,(B.y||0)-arg.y);
              if(d2<bestD){bestD=d2;bestKind='body';bestCh=(B.mem||[]).map(function(g){return g.type;}).join('');}
            }
          }catch(e){}
          return {followCleared:!mf, landed:bestKind!==null, dist:bestKind!==null?bestD:null,
                  kind:bestKind, ch:bestCh,
                  freeCount:(typeof freeL!=='undefined')?freeL.length:null,
                  bodyCount:(typeof bodies!=='undefined')?bodies.length:null};
        }""", {"x": cx, "y": cy})
        print("点击画布后:", json.dumps(st3, ensure_ascii=False))
        ck("F3 画布点击后跟随态结束、符号落到点击位置（<8px）并成为自由字符",
           st3["followCleared"] and st3["landed"] and (st3["dist"] is not None) and st3["dist"] < 8.0,
           json.dumps(st3, ensure_ascii=False)[:200])

        ck("F4 无 JS 异常", len(errs) == 0, str(errs[:2]))
        br.close()

    ok = all(r[1] for r in results)
    print("\nGLYPH_FOLLOW_ALL_OK:", ok)
    if not ok:
        print("失败项：", [r[0] for r in results if not r[1]])
        sys.exit(1)


if __name__ == "__main__":
    main()
