# -*- coding: utf-8 -*-
"""一次性（_diag_ 纪律：只报 DONE，不入册不删）：复刻用户录屏的操作链，定位轨迹"被关"的那一步。

★用户录屏（rec_2026-10-07-08-20-38.json）的操作链（触屏 UI）：
   ① 1702  从工具栏拖出字符 'm'
   ② 4201  在字符上点一下  →  4202 弹出菜单
   ③ 6464  点「参数」
   ④ 7645  点轨迹胶囊 `.tsw`（开轨迹）
   ⑤ 8695  关面板
   ⑥ 9334  拖字符 …  之后各种拖拽
   ⇒ 关键怀疑：第②步的点击/长按会走 `touchLongPressFire` ⇒ `promoteFreeLetter(_fl)`
     ⇒ 字符变 **贴体字母**（`inBody=true`），而 `stepTrails` 对贴体字母 `continue`、
     `drawTrails` 只画宿主 ⇒ 采样/绘制都转移到"宿主 body"这个**新对象**上。
     若宿主没接住轨迹（或撞墙时宿主走了不继承的那条分支），用户看到的就是"轨迹关闭"。

本台把这条链拆成四段分别量，每段都读 `trailOn / state / inBody / body / 点数 / 退役`：
   D1 自由字符(未 promote) 开轨迹 → 撞顶墙
   D2 自由字符 promote 成贴体 → 开轨迹 → 撞墙（宿主）
   D3 完整复刻 ①②③④ 后再撞墙
   D4 反查：promote 之后 `trailOwner()` 到底把开关写到哪个对象上

★探针纪律：绝不许抛异常；只读产品。
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

JS_SNAP = r"""
()=>{
  function row(o,tag){
    if(!o)return null;
    var w=null;try{w=trailOwner(o);}catch(e){}
    return {tag:tag,
            ch:String(o.ch!=null?o.ch:(o.type!=null?o.type:'')),
            kind:String(o.kind),
            on:(typeof o.trailOn==='undefined')?'undef':String(o.trailOn),
            en:!!trailEnabled(o),
            ownerSame:(w===o),
            ownerOn:w?((typeof w.trailOn==='undefined')?'undef':String(w.trailOn)):'-',
            pts:(o.trail===null?-1:(o.trail?o.trail.length:-2)),
            retired:!!o.trailRetired, dead:!!o.dead,
            inBody:!!o.inBody, hasBody:!!o.body,
            state:String(o.state),
            x:Math.round(o.x!=null?o.x:(o.wx||0)), y:Math.round(o.y!=null?o.y:(o.wy||0))};
  }
  var out={bodies:[],free:[],retiredN:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1};
  for(var i=0;i<bodies.length;i++){var r=row(bodies[i],'B'+i);if(r)out.bodies.push(r);}
  for(var j=0;j<freeL.length;j++){var d=freeL[j];
    if(d&&!d.dead){var r2=row(d,'F'+j);if(r2)out.free.push(r2);}}
  return out;
}
"""


def show(sn, label):
    print("  [%s] retired=%s  bodies=%d free=%d" % (label, sn["retiredN"], len(sn["bodies"]), len(sn["free"])))
    for r in sn["bodies"] + sn["free"]:
        print("      %-3s ch=%-3s kind=%-5s on=%-5s en=%-5s ownerSame=%-5s ownerOn=%-5s pts=%-3s retired=%-5s inBody=%-5s state=%-5s (%s,%s)"
              % (r["tag"], r["ch"], r["kind"], r["on"], r["en"], r["ownerSame"], r["ownerOn"],
                 r["pts"], r["retired"], r["inBody"], r["state"], r["x"], r["y"]))


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1432, "height": 751}, device_scale_factor=2)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        try:
            pg.goto(URL)
            pg.wait_for_timeout(1200)

            # 先确认字母源可用
            probe = pg.evaluate("""()=>({mO:typeof mO, gO:typeof gO, GRAV:typeof GRAV,
                ui:document.body.className, touch:('ontouchstart' in window)})""")
            print("环境: %s" % probe)

            # ==================== D1 ====================
            print()
            print("=" * 78)
            print("D1 自由字符(未 promote) 开轨迹 → 撞顶墙")
            print("=" * 78)
            pg.evaluate("""()=>{
              if(typeof closeParams==='function')closeParams();
              if(typeof clearAll==='function')clearAll();
              GRAV=0;
              freeLetter(mO, 400, 400, 0, 0, false);
              window.__L=mO;
              try{mO.trailOn=1;}catch(e){}
              return true;}""")
            pg.wait_for_timeout(250)
            for _ in range(5):
                pg.evaluate("()=>{var d=window.__L;if(d){d.wy-=26;d.vx=0;d.vy=0;}return true;}")
                pg.wait_for_timeout(140)
            show(pg.evaluate(JS_SNAP), "撞前")
            pg.evaluate("()=>{var d=window.__L;if(d){d.vy=-2600;d.vx=0;}return true;}")
            for k in range(10):
                pg.wait_for_timeout(110)
            show(pg.evaluate(JS_SNAP), "撞后(+1.1s)")
            for _ in range(4):
                pg.evaluate("()=>{var d=window.__L;if(d){d.wy-=26;d.vx=0;d.vy=0;}return true;}")
                pg.wait_for_timeout(150)
            show(pg.evaluate(JS_SNAP), "撞后再动")

            # ==================== D2 ====================
            print()
            print("=" * 78)
            print("D2 promote 成贴体 → 在**宿主**上开轨迹 → 撞墙")
            print("=" * 78)
            d2 = pg.evaluate("""()=>{
              if(typeof closeParams==='function')closeParams();
              if(typeof clearAll==='function')clearAll();
              GRAV=0;
              freeLetter(mO, 400, 400, 0, 0, false);
              window.__L=mO;
              var B=null;
              try{B=promoteFreeLetter(mO);}catch(e){return {err:String(e)};}
              window.__B=B;
              return {promoted:!!B, inBody:!!mO.inBody, hasBody:!!mO.body,
                      Bkind:B?String(B.kind):'-', Bmem:B?(B.mem||[]).length:-1,
                      BmassG:B?!!B.massG:false, Bmb:B?!!B.mb:false};
            }""")
            print("  promote 结果: %s" % d2)
            pg.wait_for_timeout(300)
            show(pg.evaluate(JS_SNAP), "promote 后")
            # 走真实 UI 开轨迹
            pg.evaluate("()=>{openParams(window.__B);return true;}")
            pg.wait_for_timeout(300)
            try:
                pg.click("#ptrail .tsw", timeout=2500)
            except Exception as e:
                print("  ! 点胶囊失败: %s" % str(e)[:100])
            pg.wait_for_timeout(250)
            for _ in range(5):
                pg.evaluate("()=>{var B=window.__B;if(B){B.y-=26;B.vx=0;B.vy=0;}return true;}")
                pg.wait_for_timeout(140)
            show(pg.evaluate(JS_SNAP), "宿主开轨迹后")
            pg.evaluate("()=>{var B=window.__B;if(B){B.vx=2600;B.vy=0;}return true;}")
            for k in range(12):
                pg.wait_for_timeout(110)
            show(pg.evaluate(JS_SNAP), "撞后")
            for _ in range(5):
                pg.evaluate("""()=>{var B=window.__B;
                  if(B&&!B.dead){B.y-=26;B.vx=0;B.vy=0;}
                  var d=window.__L;if(d&&!d.dead){d.wy-=26;d.vx=0;d.vy=0;}
                  return true;}""")
                pg.wait_for_timeout(150)
            show(pg.evaluate(JS_SNAP), "撞后再动")

            # ==================== D4 ====================
            print()
            print("=" * 78)
            print("D4 反查：promote 之后 trailOwner() 把开关写到谁身上")
            print("=" * 78)
            d4 = pg.evaluate("""()=>{
              if(typeof closeParams==='function')closeParams();
              if(typeof clearAll==='function')clearAll();
              GRAV=0;
              freeLetter(mO, 400, 400, 0, 0, false);
              var L=mO;
              var before={Lon:String(L.trailOn), LinBody:!!L.inBody};
              var B=promoteFreeLetter(L);
              var after={Lon:String(L.trailOn), LinBody:!!L.inBody,
                         Bon:String(B?B.trailOn:'-'), sameOwner:(trailOwner(L)===B),
                         ownerIsLetter:(trailOwner(L)===L)};
              /* 模拟「在字母上开开关」：如果实现是把开关写到字母上，那宿主仍是关的 */
              L.trailOn=1;
              var eff={Lon:String(L.trailOn), Bon:String(B?B.trailOn:'-'),
                       Len:!!trailEnabled(L), Ben:!!(B&&trailEnabled(B)),
                       /* 谁真的会被采样：stepTrails 对贴体字母 continue */
                       lettersSampled:!L.inBody};
              return {before:before, after:after, eff:eff};
            }""")
            print("  %s" % d4)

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
