# -*- coding: utf-8 -*-
"""_diag_ 定位台 R133i：**自由字母原地提升成体 ⇒ 轨迹被静默关掉**（用户报「字符用力撞到墙壁后，轨迹会自动关闭」的真因）。

★为什么前几轮修了 R133f（retire 残影）/ R133g（trailInherit 继承）还是「存在」：
  那两条修的都是**撞碎那一刻**。真因在**撞碎之后的一步**：
    · `shatter(B,'split')` 把体拆成自由字母 L，并 `trailInherit(L,B)` ⇒ `L.trailOn=1`（轨迹正常，R133g 已修对）；
    · 用户**接着拖动这个字母 L 并松手** ⇒ `pointerup` 的 `grab.kind==='letter'` 分支走到
      `else if(isMass(L)||L.type==='G')` ⇒ **`L.body=nb; L.inBody=true;`** 把 L **原地提升成一个新体 nb**；
    · 而轨迹的采样与绘制都按 `trailOwner()` **归一**（贴体字母由宿主体代表）⇒ 归一后读的是
      `nb.trailOn === undefined` ⇒ `trailEnabled` 回落 `TRAIL_CFG.on`（默认 **false**）
      ⇒ **轨迹当场关闭**，且 L 身上那条已采的点再也没人画（L 不再被采样）＝「自动关闭」。
  ★录屏铁证：`rec_2026-10-07-08-20-38.json` 的 `fl[1]`（碎出的 m）在 **t=15448.5** 多出
    `"bd":1`（= `recSnap` 的 `if(L.body)lo.bd=1`）——那正是用户 **t=14345 down → t=15443 up**
    这一次拖动**松手后 5ms**。撞墙只是「让字母诞生的那一下」，真正关掉轨迹的是**这次松手**。

本台复刻整条链（全部真实鼠标）：
  D1 调色板拖出 m → 体 B（**无 mb**，与录屏同型）
  D2 右键 → 「参数」→ 轨迹胶囊 `.tsw` 打开 → 关面板         ← 用户开轨迹
  D3 猛甩撞顶墙（复刻录屏 t=12.46→13.02s）→ 碎出自由字母 L  ← 撞墙
  D4 读 L：`trailOn / trail.length / trailEnabled`
  D5 **拖动 L 到别处并松手**（复刻录屏 t=14.35→15.44s）      ← 真因那一步
  D6 读：L.body / L.inBody / 宿主体 nb 的 trailOn / trail 点数 / `trailEnabled(trailOwner(L))`

判据（挂**产品级语义**，不挂实现位）：
  P1 提升前后「轨迹是否在画」必须一致：`trailEnabled(trailOwner(L))` 不能由 true 变 false；
  P2 提升前后「已被采到、且会被画出来的点数」不能从 N 掉到 0（点必须**过户**给新宿主，不是丢掉）；
  P3 不能两边都留点（同一段路径画两遍）。

探针纪律：只读产品（除真实用户手势本身）、自身异常一律捕获、末行只报 DONE。
"""
import io
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
# ★L071 双版本标定法：第二个参数可指定**另一份产品**（例如 backups/ 里修复前的备份），
#   用来给这把尺子做负对照 —— 判别力必须"对旧版红、对新版绿"，否则尺子本身不可信。
PROD = sys.argv[2] if len(sys.argv) > 2 else "index.html"
URL = "file:///" + os.path.join(HERE, PROD).replace("\\", "/")
TAG = os.path.basename(PROD).replace(".html", "")

JS_STATE = r"""
()=>{
  function rect(el){if(!el)return null;try{var r=el.getBoundingClientRect();
    return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)];}catch(e){return null;}}
  function owner(ent){try{return trailOwner(ent);}catch(e){return null;}}
  function rowB(B,i){
    var g=[],m=[];
    try{for(var q=0;q<(B.glyphs||[]).length;q++)g.push(String((B.glyphs[q]&&B.glyphs[q].ch)||'?'));}catch(e){}
    try{for(var q2=0;q2<(B.mem||[]).length;q2++)m.push(String((B.mem[q2]&&B.mem[q2].ch)||'?'));}catch(e2){}
    return {b:i, kind:String(B.kind), mem:m.join(''), massG:(B.massG&&B.massG.ch)||null,
            glyphs:g.join(''), hasMb:!!B.mb, dead:!!B.dead,
            x:Math.round(B.x||0), y:Math.round(B.y||0), sp:Math.round(Math.hypot(B.vx||0,B.vy||0)),
            on:(typeof B.trailOn==='undefined')?'undef':String(B.trailOn),
            en:(function(){try{return !!trailEnabled(B);}catch(e){return null;}})(),
            frozen:(function(){try{return !!trailFrozen(B);}catch(e){return null;}})(),
            pts:(B.trail===null?-1:(B.trail?B.trail.length:-2)),
            retired:!!B.trailRetired};
  }
  function rowF(d,i){
    return {f:i, ch:String(d.ch), st:String(d.state), dead:!!d.dead,
            inBody:!!d.inBody, hasBody:!!d.body,
            bodyIdx:(function(){try{return d.body?bodies.indexOf(d.body):-1;}catch(e){return -9;}})(),
            bodyMassG:(d.body&&d.body.massG&&d.body.massG.ch)||null,
            wx:Math.round(d.wx||0), wy:Math.round(d.wy||0),
            on:(typeof d.trailOn==='undefined')?'undef':String(d.trailOn),
            en:(function(){try{return !!trailEnabled(d);}catch(e){return null;}})(),
            enOwner:(function(){try{return !!trailEnabled(trailOwner(d));}catch(e){return null;}})(),
            pts:(d.trail===null?-1:(d.trail?d.trail.length:-2)),
            ptsOwner:(function(){try{var o=trailOwner(d);
              if(!o)return -8; return (o.trail===null?-1:(o.trail?o.trail.length:-2));}catch(e){return -9;}})(),
            ownerSame:(function(){try{return trailOwner(d)===d;}catch(e){return null;}})(),
            rect:rect(d.el)};
  }
  var bs=[],fs=[];
  for(var i=0;i<bodies.length;i++){if(bodies[i]&&!bodies[i].dead)bs.push(rowB(bodies[i],i));}
  for(var j=0;j<freeL.length;j++){if(freeL[j]&&!freeL[j].dead)fs.push(rowF(freeL[j],j));}
  /* 「这一帧真正会被画出来的点数」—— 与 drawTrails 的遍历口径同源（bodies + 非贴体 freeL） */
  var drawn=0;
  try{
    for(var a=0;a<bodies.length;a++){var B1=bodies[a];
      if(B1&&B1.trail&&B1.trail.length>=2&&trailEnabled(B1))drawn+=B1.trail.length;}
    for(var b2=0;b2<freeL.length;b2++){var D=freeL[b2];
      if(!D||D.dead||D.inBody||D.body)continue;
      if(D.trail&&D.trail.length>=2&&trailEnabled(D))drawn+=D.trail.length;}
    if(typeof retiredTrails!=='undefined')for(var c=0;c<retiredTrails.length;c++){
      var R=retiredTrails[c]; if(R&&R.trail&&R.trail.length>=2)drawn+=R.trail.length;}
  }catch(e3){}
  return {nb:bodies.length, nfl:freeL.length, drawn:drawn, bodies:bs, free:fs,
          retiredN:(typeof retiredTrails!=='undefined')?retiredTrails.length:-1};
}
"""

JS_ELEM_AT = r"""
([sel])=>{
  var list=document.querySelectorAll(sel||'.char');
  var out=[];
  for(var i=0;i<list.length;i++){
    var r=list[i].getBoundingClientRect();
    if(r.width<2||r.height<2)continue;
    var st=getComputedStyle(list[i]);
    if(st.display==='none'||st.visibility==='hidden')continue;
    out.push({txt:String(list[i].textContent||'').slice(0,4),
      cx:Math.round(r.left+r.width/2), cy:Math.round(r.top+r.height/2),
      rect:[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)],
      inPanel:!!list[i].closest('#panel')});
  }
  return out;
}
"""


def brief(st):
    """压成一行，便于比对"""
    b = []
    for r in st["bodies"]:
        b.append("b%d[%s|%s%s] on=%s en=%s pts=%s (%d,%d)v%d"
                 % (r["b"], r["kind"], r["mem"], r["massG"] or "", r["on"],
                    "T" if r["en"] else "F", r["pts"], r["x"], r["y"], r["sp"]))
    f = []
    for r in st["free"]:
        f.append("f%d:%s st=%s inB=%s hasB=%s(bi=%s,mg=%s) on=%s en=%s enOwn=%s pts=%s ptsOwn=%s own=%s (%d,%d)"
                 % (r["f"], r["ch"], r["st"], "T" if r["inBody"] else "F", "T" if r["hasBody"] else "F",
                    r["bodyIdx"], r["bodyMassG"], r["on"], "T" if r["en"] else "F",
                    "T" if r["enOwner"] else "F", r["pts"], r["ptsOwner"], "T" if r["ownerSame"] else "F",
                    r["wx"], r["wy"]))
    return "nb=%s nfl=%s drawn=%s ret=%s | %s | %s" % (
        st["nb"], st["nfl"], st["drawn"], st["retiredN"], "  ".join(b) or "-", "  ".join(f) or "-")


def main():
    out = {"steps": {}}
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1432, "height": 751}, device_scale_factor=2)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(1500)
        pg.evaluate("()=>{var t=document.getElementById('panelToggle');if(t)t.click();}")
        pg.wait_for_timeout(500)

        def say(tag, st=None):
            if st is None:
                st = pg.evaluate(JS_STATE)
            print("  %-22s %s" % (tag, brief(st)))
            out["steps"][tag] = st
            return st

        # ---------- D1 调色板拖出 m ----------
        pal = pg.evaluate(JS_ELEM_AT, [".char"])
        mbtn = next((c for c in pal if c["txt"] == "m" and c["inPanel"]), None)
        print("D1 调色板 m:", mbtn)
        if not mbtn:
            print("!! 调色板里没有 m，中止"); br.close(); print("DONE"); return
        pg.mouse.move(mbtn["cx"], mbtn["cy"]); pg.wait_for_timeout(60)
        pg.mouse.down(); pg.wait_for_timeout(50)
        for k in range(1, 9):
            pg.mouse.move(mbtn["cx"] + (919 - mbtn["cx"]) * k / 8.0,
                          mbtn["cy"] + (368 - mbtn["cy"]) * k / 8.0)
            pg.wait_for_timeout(30)
        pg.mouse.up(); pg.wait_for_timeout(400)
        st = say("D1 拖出m落成体")

        # ---------- D2 右键 → 参数 → 开轨迹 → 关面板 ----------
        cs = pg.evaluate(JS_ELEM_AT, [".char"])
        oncanvas = [c for c in cs if not c["inPanel"]]
        if not oncanvas:
            print("!! 画布上没有字符，中止"); br.close(); print("DONE"); return
        tgt = oncanvas[0]
        pg.mouse.move(tgt["cx"], tgt["cy"]); pg.wait_for_timeout(80)
        pg.mouse.down(button="right"); pg.wait_for_timeout(60); pg.mouse.up(button="right")
        pg.wait_for_timeout(400)
        items = pg.evaluate(JS_ELEM_AT, [".menu-item"])
        pitem = next((it for it in items if (it["txt"] or "").startswith("参数")), None)
        print("D2 菜单项:", [i["txt"] for i in items], "-> 参数:", bool(pitem))
        if not pitem:
            print("!! 右键菜单没出来，中止"); br.close(); print("DONE"); return
        pg.mouse.move(pitem["cx"], pitem["cy"]); pg.wait_for_timeout(60)
        pg.mouse.down(); pg.wait_for_timeout(60); pg.mouse.up(); pg.wait_for_timeout(350)
        say("D2 开参数面板")

        sws = pg.evaluate(JS_ELEM_AT, [".tsw"])
        print("   轨迹胶囊:", sws)
        if not sws:
            print("!! 面板里没有轨迹胶囊，中止"); br.close(); print("DONE"); return
        sw = sws[0]
        pg.mouse.move(sw["cx"], sw["cy"]); pg.wait_for_timeout(60)
        pg.mouse.down(); pg.wait_for_timeout(60); pg.mouse.up(); pg.wait_for_timeout(300)
        st_open = say("D2b 开启轨迹后")

        closes = pg.evaluate(JS_ELEM_AT, ["#pclose"])
        if closes:
            c = closes[0]
            pg.mouse.move(c["cx"], c["cy"]); pg.wait_for_timeout(60)
            pg.mouse.down(); pg.wait_for_timeout(60); pg.mouse.up(); pg.wait_for_timeout(300)
        say("D3 关面板后")

        # ---------- D3 猛甩撞顶墙 ----------
        cs = pg.evaluate(JS_ELEM_AT, [".char"])
        oncanvas = [c for c in cs if not c["inPanel"] and (c["txt"] or "").startswith("m")]
        if not oncanvas:
            oncanvas = [c for c in cs if not c["inPanel"]]
        cur = oncanvas[0]
        print("D4 甩出前字符:", cur)
        # ★按录屏**真实节奏**甩：那里每步间隔 41~49ms（≈2.5 帧）、末三步 dy=−59.5/−278.5/−180.5。
        #   我上一版用 7ms 步距，产品侧根本没攒出速度（实测松手后 sp 只有 217，远低于
        #   SHATTER_SPEED=1100 ⇒ 撞墙只弹回、不碎，D5 因此没有「碎出的自由字母」可拖）。
        JS_GRAB = "()=>({k:grab.kind,svx:Math.round(grab.svx||0),svy:Math.round(grab.svy||0)})"
        hitok = False
        for att in range(1, 4):
            cs = pg.evaluate(JS_ELEM_AT, [".char"])
            oncanvas = [c for c in cs if not c["inPanel"] and (c["txt"] or "").startswith("m")]
            if not oncanvas:
                oncanvas = [c for c in cs if not c["inPanel"]]
            cur = oncanvas[0]
            cx, cy = cur["cx"], cur["cy"]
            pg.mouse.move(cx, cy); pg.wait_for_timeout(90)
            pg.mouse.down(); pg.wait_for_timeout(60)
            for k in range(1, 4):                     # 预热（产生速度样本）
                pg.mouse.move(cx + 8 * k, cy + 14 * k); pg.wait_for_timeout(30)
            mx, my = cx + 24, cy + 42
            for dx2, dy2, w2 in ((20, -90, 42), (10, -150, 49), (12, -150, 41)):
                mx += dx2; my += dy2
                pg.mouse.move(mx, my); pg.wait_for_timeout(w2)
            g = pg.evaluate(JS_GRAB)
            print("   第%d次甩 松手前 grab=%s 鼠标=(%.0f,%.0f)" % (att, g, mx, my))
            pg.mouse.up()
            pg.wait_for_timeout(900)
            st_try = pg.evaluate(JS_STATE)
            if st_try["nfl"] > 0:
                hitok = True
                break
            print("      ↳ 没碎（%s），重试" % brief(st_try))
        st_hit = say("D4 撞顶墙后(碎)")
        print("   撞碎成功:", hitok)

        # ---------- D5 拖动碎出的自由字母并松手（真因那一步）----------
        cs = pg.evaluate(JS_ELEM_AT, [".char"])
        oncanvas = [c for c in cs if not c["inPanel"]]
        print("D5 可拖的字符:", oncanvas)
        if not oncanvas:
            print("!! 没有可拖字符，中止"); br.close(); print("DONE"); return
        # 挑「离顶墙最近」的那个（= 刚碎出来的那个）
        pick = sorted(oncanvas, key=lambda c: c["cy"])[0]
        print("D5 选中:", pick)
        x0, y0d = pick["cx"], pick["cy"]
        pg.mouse.move(x0, y0d); pg.wait_for_timeout(80)
        pg.mouse.down(); pg.wait_for_timeout(60)
        for k in range(1, 9):
            pg.mouse.move(x0 + (x0 - 40 - x0) * k / 8.0, y0d + (y0d + 260 - y0d) * k / 8.0)
            pg.wait_for_timeout(60)
        pre = pg.evaluate(JS_STATE)
        out["steps"]["D5 松手前(按住中)"] = pre
        print("  %-22s %s" % ("D5 松手前(按住中)", brief(pre)))
        pg.mouse.up()
        pg.wait_for_timeout(500)
        post = say("D5 松手后(提升)")

        # ---------- 判据 ----------
        # ★取「同一只 m 字母」前后两态：松手前它是自由的（inBody=F），松手后它成了贴体字母。
        #   不能用「必须有宿主」当筛选条件 —— 那正是被测量的变化本身（旧版就因此判不了）。
        def pick_m(st):
            for r in st["free"]:
                if r["ch"] == "m":
                    return r
            return None

        Lpre = pick_m(pre)
        Lpost = pick_m(post)
        print()
        print("=" * 78)
        print("判据（产品级语义）")
        print("=" * 78)
        p1 = p2 = None
        if Lpre and Lpost:
            print("  松手前: inBody=%s hasBody=%s on=%s enOwner=%s pts=%s ptsOwner=%s"
                  % (Lpre["inBody"], Lpre["hasBody"], Lpre["on"], Lpre["enOwner"],
                     Lpre["pts"], Lpre["ptsOwner"]))
            print("  松手后: inBody=%s hasBody=%s on=%s enOwner=%s pts=%s ptsOwner=%s"
                  % (Lpost["inBody"], Lpost["hasBody"], Lpost["on"], Lpost["enOwner"],
                     Lpost["pts"], Lpost["ptsOwner"]))
            p1 = (bool(Lpre["enOwner"]) == bool(Lpost["enOwner"]))
            print("P1 提升前后「轨迹是否在画」一致：%s → %s ⇒ %s"
                  % (Lpre["enOwner"], Lpost["enOwner"], "PASS" if p1 else "FAIL"))
            p2 = (post["drawn"] >= max(2, pre["drawn"]))
            print("P2 「这一帧真正会被画出来的点数」不能归零：%s → %s ⇒ %s"
                  % (pre["drawn"], post["drawn"], "PASS" if p2 else "FAIL"))
        else:
            print("P1/P2 无法判定 —— Lpre=%s Lpost=%s" % (Lpre, Lpost))
        p3 = (sum(1 for r in post["free"] if r["pts"] > 1) == 0
              and sum(1 for r in post["bodies"] if r["pts"] > 1) <= 1)
        print("P3 同一段路径不能画两遍（源清点、宿主独占）：free 带点=%s / bodies 带点=%s ⇒ %s"
              % (sum(1 for r in post["free"] if r["pts"] > 1),
                 sum(1 for r in post["bodies"] if r["pts"] > 1), "PASS" if p3 else "FAIL"))
        print("drawn（真正会被画出来的点数）：碎出后=%s → 提升前=%s → 提升后=%s"
              % (st_hit["drawn"], pre["drawn"], post["drawn"]))
        out["verdict"] = {"P1": p1, "P2": p2, "P3": p3,
                          "drawn_after_shatter": st_hit["drawn"],
                          "drawn_before_promote": pre["drawn"],
                          "drawn_after_promote": post["drawn"]}
        print()
        print("PAGEERRORS:", len(errs))
        for e in errs[:6]:
            print("   !", e[:150])
        br.close()
    try:
        io.open("_diag_r133i_lettersplit_trail__%s.json" % TAG, "w", encoding="utf-8").write(
            json.dumps(out, ensure_ascii=False, indent=1))
    except Exception as ex:
        print("dump fail", ex)
    print("PRODUCT:", PROD)
    print("DONE")


main()
