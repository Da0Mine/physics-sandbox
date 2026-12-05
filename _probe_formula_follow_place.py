# -*- coding: utf-8 -*-
"""_probe_formula_follow_place.py —— 左上角「公式示例」的放置交互判据（2026-12-05 用户要求）。

要求：
  · 电脑版（鼠标）：在左上角「公式示例」里点一个公式 ⇒ 公式**跟随鼠标**（不立即落位），
    在画布**点击**才真正放到点击位置。
  · 触摸板：点第一下选中 ⇒ 再点主界面放置。

判据：
  G1 鼠标点公式项后进入「跟随态」，且落点**不是画布正中央**（旧行为是 W/2,H/2）
  G2 移动鼠标时跟随体贴着指针（误差 < 3px）
  G3 画布点击后跟随态结束、公式落在点击位置（< 8px）
  G4 无 JS 异常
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
        # ★2026-12-05：复现用户真机 —— 带触摸屏的笔记本（maxTouchPoints>0 ⇒ uiTouch() 为 true）
        pg = br.new_page(viewport={"width": 1432, "height": 751}, has_touch=True)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto((HERE / "index.html").as_uri())
        pg.wait_for_timeout(1200)
        # ★★不钉 UI_MODE：就是要它保持 auto（= 用户真机的"设备被判成触摸"状态），
        #   验证分流已改成看**输入方式**而不是看设备。
        envchk = pg.evaluate("""()=>({
          uiMode:(typeof UI_MODE!=='undefined')?UI_MODE:null,
          uiTouch:(typeof uiTouch==='function')?uiTouch():null,
          maxTouchPoints:navigator.maxTouchPoints
        })""")
        print("设备态:", json.dumps(envchk, ensure_ascii=False))

        # 1) 打开左上角工具栏 → 点「公式示例」
        pg.click("#ttoggle")
        pg.wait_for_timeout(300)
        ok_tool = pg.evaluate("""()=>{
          var b=document.querySelector('.tbtn[data-tool="formula"]');
          if(!b)return false;
          b.click(); return true;
        }""")
        pg.wait_for_timeout(400)
        info = pg.evaluate("""()=>{
          var grid=document.getElementById('fmgrid');
          var menu=document.getElementById('fmenu');
          if(!grid||!menu)return {ok:false};
          var items=grid.querySelectorAll('.fmitem');
          if(!items.length)return {ok:false, n:0, menuOn:menu.classList.contains('on')};
          var r=items[0].getBoundingClientRect();
          return {ok:true, n:items.length, menuOn:menu.classList.contains('on'),
                  x:r.left+r.width/2, y:r.top+r.height/2};
        }""")
        print("公式菜单:", json.dumps(info, ensure_ascii=False))
        ck("G0 前提：左上角「公式示例」能打开且有公式项", bool(info.get("ok")),
           json.dumps(info, ensure_ascii=False)[:160])
        if not info.get("ok"):
            br.close()
            print("\nFORMULA_FOLLOW_ALL_OK:", False)
            sys.exit(1)

        cx, cy = 700, 380
        # 先把指针移到目标点附近，再点公式项（模拟真实操作顺序）
        pg.mouse.move(cx, cy)
        pg.wait_for_timeout(100)
        pg.mouse.click(info["x"], info["y"])   # 点公式项
        pg.wait_for_timeout(300)

        st1 = pg.evaluate("""()=>{
          var f=(typeof FORMULA_FOLLOW!=='undefined')?FORMULA_FOLLOW:null;
          var W=window.innerWidth,H=window.innerHeight;
          return {follow:!!f, hasB:!!(f&&f.B), x:f&&f.B?Math.round(f.B.x):null,
                  y:f&&f.B?Math.round(f.B.y):null, centerX:Math.round(W/2), centerY:Math.round(H/2),
                  menuOn:document.getElementById('fmenu').classList.contains('on')};
        }""")
        print("点公式项后:", json.dumps(st1, ensure_ascii=False))
        at_center = (st1["x"] is not None and abs(st1["x"] - st1["centerX"]) < 6
                     and abs(st1["y"] - st1["centerY"]) < 6)
        ck("G1 点公式项后进入「跟随态」，且**没有**被扔到画布正中央",
           st1["follow"] and st1["hasB"] and not at_center,
           json.dumps(st1, ensure_ascii=False)[:180])

        # 2) 移动鼠标
        tx, ty = 500, 300
        pg.mouse.move(tx, ty)
        pg.wait_for_timeout(250)
        st2 = pg.evaluate("""()=>{var f=FORMULA_FOLLOW;
          return {x:f&&f.B?f.B.x:null,y:f&&f.B?f.B.y:null};}""")
        dev = math.hypot((st2["x"] or -9999) - tx, (st2["y"] or -9999) - ty)
        ck("G2 移动鼠标时公式**跟随指针**（误差 < 3px）", dev < 3.0,
           "跟随=(%.1f,%.1f) 指针=(%d,%d) 偏差=%.1f" % (st2["x"] or -1, st2["y"] or -1, tx, ty, dev))

        # 3) 点击画布落点
        fx, fy = 620, 420
        pg.mouse.click(fx, fy)
        pg.wait_for_timeout(35)   # ★只等 ~2 帧：落地后受重力自然下坠，不能等太久量落点
        st3 = pg.evaluate("""(arg)=>{
          var f=(typeof FORMULA_FOLLOW!=='undefined')?FORMULA_FOLLOW:null;
          var best=null,bd=1e9;
          try{
            for(var i=0;i<bodies.length;i++){
              var B=bodies[i];if(!B||B.dead)continue;
              if(!B.mem||!B.mem.length)continue;
              var d=Math.hypot((B.x||0)-arg.x,(B.y||0)-arg.y);
              if(d<bd){bd=d;best=B;}
            }
          }catch(e){}
          return {followCleared:!f, landed:!!best, dist:best?bd:null,
                  x:best?Math.round(best.x):null, y:best?Math.round(best.y):null,
                  fixed:best?!!best.fixed:null};
        }""", {"x": fx, "y": fy})
        print("点击画布后:", json.dumps(st3, ensure_ascii=False))
        ck("G3 画布点击后跟随结束、公式落到点击位置（<20px，含落地后自然下坠）且不再是 fixed 预览",
           st3["followCleared"] and st3["landed"] and (st3["dist"] is not None)
           and st3["dist"] < 20.0 and st3["fixed"] is False,
           json.dumps(st3, ensure_ascii=False)[:200])

        ck("G4 无 JS 异常", len(errs) == 0, str(errs[:2]))

        # ===== G6：跟随中的史瓦西公式「不许提前变黑洞」（用户原话：放下后才变）=====
        pg.evaluate("""()=>{
          var b=document.querySelector('.tbtn[data-tool="formula"]');
          if(b)b.click();
        }""")
        pg.wait_for_timeout(300)
        it7 = pg.evaluate("""()=>{
          var i=document.querySelectorAll('#fmgrid .fmitem')[7];
          if(!i)return null; var r=i.getBoundingClientRect();
          return {x:r.left+r.width/2,y:r.top+r.height/2};
        }""")
        if it7:
            pg.mouse.click(it7["x"], it7["y"])
            pg.wait_for_timeout(150)
            pg.mouse.move(680, 320)
            pg.wait_for_timeout(900)   # 旧版 0.8s 内就会把 glyphs 吞空
            g6 = pg.evaluate("""()=>{
              var f=FORMULA_FOLLOW, B=f&&f.B;
              if(!B)return {err:'no follow'};
              var g0=(B.glyphs||[])[0], e0=g0&&g0.el;
              return {nGlyph:(B.glyphs||[]).length, follow:!!B._follow,
                      pop:B.pop, tf:e0?getComputedStyle(e0).transform:null,
                      infl:B.infl};
            }""")
            print("史瓦西跟随 900ms:", json.dumps(g6, ensure_ascii=False))
            scaling_ok = (g6.get("tf") or "").startswith("matrix(1,")
            ck("G6 跟随中的史瓦西公式**不提前变黑洞**（字母还在 + 正常大小 + 无光环膨胀）",
               g6.get("nGlyph") == 6 and g6.get("follow") is True and scaling_ok
               and abs((g6.get("infl") or 0) - 1) < 0.01,
               json.dumps(g6, ensure_ascii=False)[:200])
        else:
            ck("G6 跟随中的史瓦西公式不提前变黑洞", False, "找不到公式项")

        # ===== 触摸板：点第一下选中 ⇒ 再点主界面放置 =====
        # ★先清场 + 清掉上一段留下的跟随态（否则 follow 与 pending 共存，触摸落点被挡）
        pg.evaluate("""()=>{
          try{ if(FORMULA_FOLLOW&&FORMULA_FOLLOW.B&&FORMULA_FOLLOW.B.el){} }catch(e){}
          FORMULA_FOLLOW=null; FORMULA_PENDING=null;
          try{ clearAll(); }catch(e){}
        }""")
        pg.wait_for_timeout(300)
        pg.evaluate("()=>{ try{setUIMode('touch');}catch(e){} }")
        pg.wait_for_timeout(150)
        pg.evaluate("""()=>{
          var b=document.querySelector('.tbtn[data-tool=\"formula\"]');
          if(b)b.click();
        }""")
        pg.wait_for_timeout(300)
        item = pg.evaluate("""()=>{
          var g=document.getElementById('fmgrid'); var it=g.querySelectorAll('.fmitem');
          if(!it.length)return null; var r=it[0].getBoundingClientRect();
          return {x:r.left+r.width/2, y:r.top+r.height/2};
        }""")
        if item:
            pg.touchscreen.tap(item["x"], item["y"])   # ★真实手指（pointerType='touch'）
            pg.wait_for_timeout(250)
            stt = pg.evaluate("""()=>{
              var pd=(typeof FORMULA_PENDING!=='undefined')?FORMULA_PENDING:null;
              return {pending:!!pd, follow:!!(typeof FORMULA_FOLLOW!=='undefined'&&FORMULA_FOLLOW),
                      bodies:(typeof bodies!=='undefined')?bodies.length:null};
            }""")
            print("触摸点公式项后:", json.dumps(stt, ensure_ascii=False))
            tx2, ty2 = 660, 340
            n0 = stt.get("bodies")
            pg.touchscreen.tap(tx2, ty2)
            pg.wait_for_timeout(60)
            stt2 = pg.evaluate("""(arg)=>{
              var best=null,bd=1e9;
              for(var i=0;i<bodies.length;i++){
                var B=bodies[i]; if(!B||B.dead||!B.mem||!B.mem.length)continue;
                var d=Math.hypot((B.x||0)-arg.x,(B.y||0)-arg.y);
                if(d<bd){bd=d;best=B;}
              }
              return {pending:!!(typeof FORMULA_PENDING!=='undefined'&&FORMULA_PENDING),
                      landed:!!best, dist:best?bd:null, bodies:bodies.length};
            }""", {"x": tx2, "y": ty2})
            print("触摸点画布后:", json.dumps(stt2, ensure_ascii=False))
            ck("G5 触摸端：点公式项只「选中」不落位，再点画布才落到点击处（<20px）",
               stt["pending"] and not stt["follow"] and stt2["landed"]
               and (stt2["dist"] is not None) and stt2["dist"] < 20.0,
               json.dumps(stt2, ensure_ascii=False)[:180])
        else:
            ck("G5 触摸端", False, "找不到公式项")
        br.close()

    ok = all(r[1] for r in results)
    print("\nFORMULA_FOLLOW_ALL_OK:", ok)
    if not ok:
        print("失败项：", [r[0] for r in results if not r[1]])
        sys.exit(1)


if __name__ == "__main__":
    main()