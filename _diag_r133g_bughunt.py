# -*- coding: utf-8 -*-
"""一次性（_diag_ 纪律：只报 DONE，不入册不删）：R133g「撞墙后轨迹自动关闭」真因定位。

★为什么要单独做这一台（与 `_verify_r133_trail_ui.py` U16 的差异）：
  U16 判「撞碎继承」时，夹具注释自己写着「用 mg + **GRAV=0 悬空** —— 其它公式体撞墙会
  `shatter('split')` ⇒ 都会污染读数」，且它是**直接调 `shatter(B,'split')`**，**绕过了撞墙**。
  ⇒ U16 绿只证明「函数被直接调用时继承生效」，**不证明「真撞墙这条路」也对**。
  本台把两条路分开量：
    A 路 = 走产品真实撞墙（`walls()` → `shatterIfFast` → `shatter`）
    B 路 = 直接调 `shatter(B,'split')`（U16 的口径，作为对照）
    C 路 = 自由字母撞墙（`walls()` 之外那条：`d.wy<20` 钳位）
  并逐步打印 `trailOn / trailEnabled / 点数 / trailRetired`，定位是哪一步把轨迹弄没的。

★探针纪律：绝不许抛异常；只读产品，不写产品文件。
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

# 读一个"实体清单"：bodies + 非贴体 freeL，各自轨迹状态
JS_SNAP = r"""
()=>{
  function row(o,tag){
    if(!o)return null;
    return {tag:tag, ch:String(o.ch!=null?o.ch:(o.type!=null?o.type:'')), 
            on:(typeof o.trailOn==='undefined')?'undef':String(o.trailOn),
            en:!!trailEnabled(o),
            pts:(o.trail===null?-1:(o.trail?o.trail.length:-2)),
            retired:!!o.trailRetired, dead:!!o.dead,
            x:Math.round(o.x!=null?o.x:(o.wx||0)), y:Math.round(o.y!=null?o.y:(o.wy||0)),
            vx:Math.round(o.vx||0), vy:Math.round(o.vy||0)};
  }
  var out={bodies:[],free:[],retiredN:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1,
           trailTime:+(typeof trailTime==='number'?trailTime:0).toFixed(2)};
  for(var i=0;i<bodies.length;i++)out.bodies.push(row(bodies[i],'B'+i));
  for(var j=0;j<freeL.length;j++){
    var d=freeL[j];
    if(d&&!d.inBody&&!d.body)out.free.push(row(d,'F'+j));
  }
  return out;
}
"""


def show(pg, label, sn):
    print("  [%s] retired=%s" % (label, sn["retiredN"]))
    for r in sn["bodies"]:
        if r:
            print("      B %-3s ch=%-3s on=%-5s en=%-5s pts=%-3s retired=%-5s dead=%-5s (%s,%s) v=(%s,%s)"
                  % (r["tag"], r["ch"], r["on"], r["en"], r["pts"], r["retired"], r["dead"],
                     r["x"], r["y"], r["vx"], r["vy"]))
    for r in sn["free"]:
        print("      F %-3s ch=%-3s on=%-5s en=%-5s pts=%-3s retired=%-5s dead=%-5s (%s,%s) v=(%s,%s)"
              % (r["tag"], r["ch"], r["on"], r["en"], r["pts"], r["retired"], r["dead"],
                 r["x"], r["y"], r["vx"], r["vy"]))


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 860})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        try:
            pg.goto(URL)
            pg.wait_for_timeout(1200)

            # ============ A 路：组合体**真撞墙** ============
            print("=" * 78)
            print("A 路：mg 组合体 —— 走产品真实撞墙（walls → shatterIfFast → shatter('split'))")
            print("=" * 78)
            a0 = pg.evaluate("""()=>{
              if(typeof closeParams==='function')closeParams();
              if(typeof clearAll==='function')clearAll();
              GRAV=0;                                   /* 悬空，避免落地干扰；只撞侧墙 */
              var S=spawnWhole(WHOLE_PRESETS[0], 300, 300);
              window.__S=S;
              return {preset:String(WHOLE_PRESETS[0]), kind:String(S.kind),
                      massG:!!S.massG, memLen:(S.mem||[]).length,
                      hasHalf:!!S.hasHalf, vCount:S.vCount||0,
                      hasC:!!S.hasC, cCount:S.cCount||0,
                      mb:!!S.mb};
            }""")
            print("  夹具: %s" % a0)
            pg.wait_for_timeout(400)

            # 走真实 UI：开参数面板 → 点轨迹胶囊
            pg.evaluate("()=>{openParams(window.__S);return true;}")
            pg.wait_for_timeout(300)
            try:
                pg.click("#ptrail .tsw", timeout=2500)
            except Exception as e:
                print("  ! 点胶囊失败: %s" % str(e)[:120])
            pg.wait_for_timeout(300)

            # 位移几次让它采到点
            for _ in range(5):
                pg.evaluate("()=>{var B=window.__S;if(B){B.y-=24;B.vx=0;B.vy=0;}return true;}")
                pg.wait_for_timeout(140)
            pg.wait_for_timeout(300)
            show(pg, "撞墙前", pg.evaluate(JS_SNAP))

            # ★ 给一个远超 SHATTER_SPEED(1100) 的侧向速度 → 撞右墙
            print("  --- 注入 vx=2600 撞右墙 ---")
            pg.evaluate("()=>{var B=window.__S;if(B){B.vx=2600;B.vy=0;}return true;}")
            for k in range(14):
                pg.wait_for_timeout(90)
                sn = pg.evaluate(JS_SNAP)
                hasB = len(sn["bodies"])
                print("    +%dms bodies=%d free=%d retired=%d" % ((k + 1) * 90, hasB, len(sn["free"]), sn["retiredN"]))
                if hasB == 0 and sn["free"]:
                    break
            pg.wait_for_timeout(500)
            show(pg, "撞墙后", pg.evaluate(JS_SNAP))

            # 撞碎后再动一动：碎片如果继承到轨迹，点数应该重新开始涨
            print("  --- 撞后位移 6 次（碎片若继承轨迹，点数应重新增长） ---")
            for _ in range(6):
                pg.evaluate("""()=>{for(var i=0;i<freeL.length;i++){
                    var d=freeL[i];if(d&&!d.inBody&&!d.body){d.wy-=26;d.vx=0;d.vy=0;}}
                  var S=window.__S;if(S&&S.trail){S.y-=26;S.vx=0;S.vy=0;} return true;}""")
                pg.wait_for_timeout(150)
            pg.wait_for_timeout(300)
            show(pg, "撞后位移完", pg.evaluate(JS_SNAP))

            # ============ B 路：直接调 shatter（U16 口径，对照） ============
            print()
            print("=" * 78)
            print("B 路（对照 / U16 口径）：mg + GRAV=0，**直接调** shatter(B,'split')")
            print("=" * 78)
            pg.evaluate("""()=>{
              if(typeof closeParams==='function')closeParams();
              if(typeof clearAll==='function')clearAll();
              GRAV=0;
              var S=spawnWhole(WHOLE_PRESETS[0], 300, 300);
              window.__S2=S; return true;}""")
            pg.wait_for_timeout(400)
            pg.evaluate("()=>{openParams(window.__S2);return true;}")
            pg.wait_for_timeout(300)
            try:
                pg.click("#ptrail .tsw", timeout=2500)
            except Exception:
                pass
            pg.wait_for_timeout(250)
            for _ in range(5):
                pg.evaluate("()=>{var B=window.__S2;if(B){B.y-=24;B.vx=0;B.vy=0;}return true;}")
                pg.wait_for_timeout(140)
            show(pg, "直接拆前", pg.evaluate(JS_SNAP))
            pg.evaluate("""()=>{var B=window.__S2;
              var g=(B.mem&&B.mem.length)?B.mem[B.mem.length-1]:null;
              try{shatter(B,'split');}catch(e){return 'ERR:'+e;} return true;}""")
            pg.wait_for_timeout(400)
            show(pg, "直接拆后", pg.evaluate(JS_SNAP))

            # ============ C 路：自由字母撞墙 ============
            print()
            print("=" * 78)
            print("C 路：自由字母撞墙（walls() 之外那条：d.wy<20 钳位）")
            print("=" * 78)
            c0 = pg.evaluate("""()=>{
              if(typeof closeParams==='function')closeParams();
              if(typeof clearAll==='function')clearAll();
              GRAV=0;
              /* 用产品自己的字母表造一个自由字符（挑一个非赋予型：'r'） */
              var src=null;
              try{
                if(typeof LETTERS!=='undefined'&&LETTERS.length){
                  for(var i=0;i<LETTERS.length;i++){if(String(LETTERS[i].ch)==='r'){src=LETTERS[i];break;}}
                }
              }catch(e){}
              if(!src&&typeof DOCK!=='undefined'&&DOCK.length)src=DOCK[0];
              if(!src&&typeof LETTERS!=='undefined')src=LETTERS[0];
              if(!src)return {err:'no-letter-source'};
              window.__LB=src;
              return {ch:String(src.ch), state:String(src.state), inBody:!!src.inBody};
            }""")
            print("  字母源: %s" % c0)
            if "err" not in c0:
                pg.evaluate("""()=>{
                  var d=window.__LB;
                  freeLetter(d, 300, 300, 0, 0, false);
                  d.trailOn=1;
                  return true;}""")
                pg.wait_for_timeout(300)
                for _ in range(5):
                    pg.evaluate("()=>{var d=window.__LB;if(d){d.wy-=24;d.vx=0;d.vy=0;}return true;}")
                    pg.wait_for_timeout(140)
                show(pg, "字母撞墙前", pg.evaluate(JS_SNAP))
                print("  --- 注入 vy=-2600 撞顶墙 ---")
                pg.evaluate("()=>{var d=window.__LB;if(d){d.vy=-2600;d.vx=0;}return true;}")
                for k in range(12):
                    pg.wait_for_timeout(120)
                    sn = pg.evaluate(JS_SNAP)
                    print("    +%dms free=%d retired=%d" % ((k + 1) * 120, len(sn["free"]), sn["retiredN"]))
                show(pg, "字母撞墙后", pg.evaluate(JS_SNAP))
                for _ in range(5):
                    pg.evaluate("()=>{var d=window.__LB;if(d){d.wy-=24;d.vx=0;d.vy=0;}return true;}")
                    pg.wait_for_timeout(150)
                show(pg, "字母撞后位移完", pg.evaluate(JS_SNAP))

            print()
            print("PAGEERRORS: %d" % len(errs))
            for e in errs[:6]:
                print("   !", e[:160])
        except Exception as ex:
            print("!! 探针自身异常（已捕获）: %s" % ex)
        finally:
            try:
                b.close()
            except Exception:
                pass
    print("DONE")


main()
