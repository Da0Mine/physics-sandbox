# -*- coding: utf-8 -*-
"""录屏回放器（工具）：把 `sandbox-rec` 录屏 JSON 的**操作序列**重放到产品上，
边放边记录**轨迹/实体状态时间线**，逐点对照录屏 `el` 记保真度，并在指定时刻截图。

用法：
    python _replay_rec.py <rec.json> [--target index.html] [--speed 1.0] [--label 名字]
                          [--shots DIR] [--shot-at "7500,13025,13600,14200"] [--video DIR]
                          [--preroll] [--no-anchor] [--no-fallback] [--no-expand]
                          [--dump out.json] [--mark-every 30]

设计要点（为什么这么做）：
  · **指针事件必须落在 `elementFromPoint` 命中的那个元素上** —— 产品在 `.char`（字符）
    与 `#cv`（画布）上挂的是**不同的** pointerdown 入口，统一发给 document 会把
    「点在字符上」退化成「点在画布上」，复刻就失真。
  · ★**按实体锚定（`--anchor`，默认开）**：录屏每次 `down` 都记了当时指针底下的元素
    （`DIV.char` / `CANVAS#cv`）。回放时若坐标漂移导致命中的元素与录屏不符，就按
    「画布上那个字符的当前中心 − 录屏坐标」算一个**全局偏移**，加到后续所有指针坐标上 ——
    手势的**相对运动**因此逐帧保持原样（拖拽物理只认相对位移）。没有这一层，前面任何一次
    拖拽的累积误差都会让最后一次「抓起字符猛甩」整个落空，撞墙碎根本复现不出来。
  · `pointerType` 用真实鼠标（Playwright）：合成 `PointerEvent` 的按键语义与真实鼠标不同
    （右键菜单弹不出来），保真度远低于真事件。
  · ★为什么录屏要「只比 fl 不比 bs」：`recSnap` 对 `!mb && 非杆 && 非场源` 的体**直接
    continue**，而从调色板拖出来的字符体恰恰**没有 Matter 镜像** ⇒ 它在录屏里**全程不可见**。

探针纪律：只读产品（除「真实用户手势」本身）；自身异常一律捕获，绝不打断产品。
"""
import io
import json
import os
import re
import sys
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

JS_HOOK = r"""
()=>{
  window.__TL=[];
  window.__mark=function(tag){
    function row(o,t2){
      if(!o)return null;
      var w=null;try{w=trailOwner(o);}catch(e){}
      return {tag:t2, ch:String(o.ch!=null?o.ch:(o.type!=null?o.type:'')),
              on:(typeof o.trailOn==='undefined')?'undef':String(o.trailOn),
              en:!!trailEnabled(o),
              ownerSame:(w===o),
              pts:(o.trail===null?-1:(o.trail?o.trail.length:-2)),
              retired:!!o.trailRetired, dead:!!o.dead,
              inBody:!!o.inBody, hasBody:!!o.body,
              state:String(o.state),
              x:Math.round(o.x!=null?o.x:(o.wx||0)),
              y:Math.round(o.y!=null?o.y:(o.wy||0)),
              vx:Math.round(o.vx||0), vy:Math.round(o.vy||0)};
    }
    var s={tag:tag, tt:+(typeof trailTime==='number'?trailTime:0).toFixed(2), ents:[]};
    for(var i=0;i<bodies.length;i++){var r=row(bodies[i],'B'+i);if(r)s.ents.push(r);}
    for(var j=0;j<freeL.length;j++){var d=freeL[j];if(d&&!d.dead){var r2=row(d,'F'+j);if(r2)s.ents.push(r2);}}
    s.retiredN=(typeof retiredTrails!=='undefined')?retiredTrails.length:-1;
    s.drawn=0;
    for(var k=0;k<s.ents.length;k++){var r3=s.ents[k];if(r3.en&&r3.pts>=2&&!r3.dead)s.drawn++;}
    window.__TL.push(s);
    return s;
  };
  window.__frameMark=true;
  (function loop(){
    if(window.__frameMark&&window.__mark)window.__mark('frame');
    requestAnimationFrame(loop);
  })();
  return true;
}
"""

JS_EXPAND = r"""
()=>{
  /* ★触屏模式初始化即给 #panel 加 `touch-panel-folded`（translateY(-110%)，整个面板
     移出视口上方）—— 录屏里用户的面板是**展开**的（能拖 dock 字母），所以回放前
     必须走产品自己的把手把它展开，否则所有坐标只能命中 CANVAS#cv，拖拽全部落空。 */
  var tg=document.getElementById('panelToggle');
  var folded=document.body.classList.contains('touch-panel-folded');
  if(folded&&tg){tg.click();}
  return {foldedBefore:folded, foldedAfter:document.body.classList.contains('touch-panel-folded'),
          panelCls:String((document.getElementById('panel')||{}).className||'')};
}
"""

JS_FRAME_SNAPSHOT = r"""
()=>{
  var bs=[],fl=[];
  for(var i=0;i<bodies.length;i++){var B=bodies[i];bs.push({x:Math.round(B.x),y:Math.round(B.y)});}
  for(var j=0;j<freeL.length;j++){var d=freeL[j];
    if(d&&!d.dead&&!d.inBody&&!d.body)fl.push({ch:String(d.ch!=null?d.ch:''),
        x:Math.round(d.wx||0),y:Math.round(d.wy||0),vx:Math.round(d.vx||0),vy:Math.round(d.vy||0)});}
  return {nbs:bs.length, nfl:fl.length, bs:bs, fl:fl};
}
"""

JS_GRAB = r"""
()=>{
  try{return {k:String(grab.kind), svx:Math.round(grab.svx||0), svy:Math.round(grab.svy||0),
              x:Math.round(grab.x||0), y:Math.round(grab.y||0)};}
  catch(e){return {err:String(e)};}
}
"""

JS_CHARS = r"""
([txt,inPanel])=>{
  var out=[];
  var nodes=document.querySelectorAll('.char');
  for(var i=0;i<nodes.length;i++){
    var e=nodes[i];
    var ip=!!e.closest('#panel');
    if(!!inPanel!==ip)continue;
    var s=String(e.textContent||'').trim();
    if(txt&&s.indexOf(String(txt).trim())<0)continue;
    var r=e.getBoundingClientRect();
    if(r.width<2||r.height<2)continue;
    var st=getComputedStyle(e);
    if(st.display==='none'||st.visibility==='hidden')continue;
    out.push({txt:s.slice(0,4), cx:r.left+r.width/2, cy:r.top+r.height/2,
              rect:[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]});
  }
  return out;
}
"""

JS_FALLBACK_CLICK = r"""
([sel,x,y])=>{
  /* 坐标回放落空时的兜底：录屏的 `el` 字段（"BUTTON#sclose.fmclose" / "DIV.menu-item" /
     "svg" …）本身就是元素标识 ⇒ 按它查找**可见**元素，挑离录屏坐标最近的那个点。
     ★这只是补「按钮点击」，拖拽（down→move→up）仍必须走真实坐标。 */
  function parse(s){
    s=String(s||'');
    var m=s.match(/^([a-zA-Z]+)/); var tag=m?m[1].toLowerCase():'*';
    var idm=s.match(/#([A-Za-z0-9_\-]+)/); var id=idm?idm[1]:null;
    var cls=[]; var re=/\.([A-Za-z0-9_\-]+)/g,mm;
    while((mm=re.exec(s)))cls.push(mm[1]);
    var q=tag;
    if(id)q+='#'+id;
    for(var i=0;i<cls.length;i++)q+='.'+cls[i];
    return {q:q, tag:tag};
  }
  var pr=parse(sel), q=pr.q;
  var list=[];
  try{list=Array.prototype.slice.call(document.querySelectorAll(q));}catch(e){list=[];}
  if(!list.length){try{list=Array.prototype.slice.call(document.querySelectorAll(pr.tag));}catch(e2){}}
  list=list.filter(function(e){
    var r=e.getBoundingClientRect();
    if(r.width<1||r.height<1)return false;
    var st=getComputedStyle(e);
    return st.display!=='none'&&st.visibility!=='hidden'&&st.pointerEvents!=='none';
  });
  if(!list.length)return {ok:false, q:q, n:0};
  var best=null,bd=1e9;
  for(var j=0;j<list.length;j++){
    var r2=list[j].getBoundingClientRect();
    var cx=r2.left+r2.width/2, cy=r2.top+r2.height/2;
    var d=Math.hypot(cx-x,cy-y);
    if(d<bd){bd=d;best=list[j];}
  }
  var rr=best.getBoundingClientRect();
  try{best.click();}catch(e3){return {ok:false,q:q,n:list.length,err:String(e3)};}
  return {ok:true, q:q, n:list.length, dist:Math.round(bd),
          at:[Math.round(rr.left),Math.round(rr.top),Math.round(rr.width),Math.round(rr.height)]};
}
"""


def _parse_el_ok(rec_el, got):
    """★R133i：**别只比 tag**。录屏的 `el` 形如 `DIV.char` / `DIV.menu-item` / `DIV.pval`，
    只比 `DIV` 会让三者互相"匹配" ⇒ 命中率被虚报（实测 16 条 DIV 里有一半其实落空在画布上）。
    口径加严：**tag + #id + 第一个 class** 三者都要在回放侧命中的字符串里出现。"""
    rec = str(rec_el or "").strip()
    got = str(got or "").lower()
    if not rec:
        return True
    m = re.match(r"^([A-Za-z]+)(?:#([A-Za-z0-9_\-]+))?(?:\.([A-Za-z0-9_\-]+))?", rec)
    if not m:
        return True
    tag, eid, cls = m.group(1).lower(), m.group(2), m.group(3)
    if tag not in got:
        return False
    if eid and eid.lower() not in got:
        return False
    if cls and cls.lower() not in got:
        return False
    return True


def _hit(pg, x, y):
    try:
        return pg.evaluate("""([x,y])=>{
            var e=document.elementFromPoint(x,y);
            if(!e)return 'null';
            return (String(e.tagName)+'.'+String(e.className||'')+'#'+String(e.id||'')).slice(0,52);
        }""", [x, y])
    except Exception:
        return "?"


def _chars(pg, txt, in_panel):
    try:
        return pg.evaluate(JS_CHARS, [txt or "", bool(in_panel)])
    except Exception:
        return []


def _drag(pg, x0, y0, x1, y1, steps=8, dt=28, hold=40):
    """普通拖拽（慢速）：用于「从调色板拖出字符」这类不需要速度的手势。"""
    pg.mouse.move(x0, y0); pg.wait_for_timeout(60)
    pg.mouse.down(); pg.wait_for_timeout(hold)
    for k in range(1, steps + 1):
        pg.mouse.move(x0 + (x1 - x0) * k / steps, y0 + (y1 - y0) * k / steps)
        pg.wait_for_timeout(dt)
    pg.mouse.up(); pg.wait_for_timeout(320)


def _fling(pg, cx, cy, tx, ty, steps=3, dt=44):
    """猛甩（快速）：先小幅预热产生速度样本，再按**录屏的真实节奏**大步扫到位并松手。

    ★★R133i：步间隔必须 ~42~49ms、单步位移要够大。
      用户的录屏里那记「529px 的甩」逐点长这样（`rec_2026-10-07-08-20-38.json`）：
        t=12928 (−35.5,−59.5) / t=12976 (−61.0,−278.5) / t=13018 (+1.5,−180.5)，每步 41~49ms。
      产品按「pointer 位移 ÷ 时间戳差」算 `grab.svx/svy`，松手时用它给体赋初速度。
      初版我写了 8ms 步距 ⇒ 实测松手后体速只有 **217px/s**，而 `SHATTER_SPEED=1100`
      ⇒ 撞墙只弹回、**不碎** ⇒ 整条「撞碎 → 轨迹继承 → 拖动提升」的链子当场断在前面。"""
    pg.mouse.move(cx, cy); pg.wait_for_timeout(90)
    pg.mouse.down(); pg.wait_for_timeout(55)
    for k in range(1, 4):
        pg.mouse.move(cx + 8 * k, cy + 14 * k); pg.wait_for_timeout(30)
    for f in (0.42, 0.78, 1.0):
        pg.mouse.move(cx + (tx - cx) * f, cy + (ty - cy) * f)
        pg.wait_for_timeout(dt)
    pg.mouse.up(); pg.wait_for_timeout(260)


def _preroll(pg, x0, y0):
    """⚠**已弃用（默认不开）** —— 保留代码只为留证据，别再用它。

    R133i 实测结论：这个函数**好心办坏事**。它想复原录屏 `init.fl[0]` 的「画布上一个孤零零的
    自由字符 m」（(225.2,96.8)），但走真实手势只能拖出一个**体**（从调色板拖出来的字符一律
    落成 `kind:null` 的无 mb 体）—— 于是回放一开始画布上就多了一个不相干的 m 体。
    后果：录屏里 t=1703 那次「从调色板拖出 m」在回放时被 `findMergeTarget` **并进了这个
    多余的体**（实测 `nb` 全程恒为 1，位置停在 preroll 那个体的坐标上），
    随后 t=4202 的右键（录屏里落在字符上）在回放里落到**空画布** ⇒ 右键菜单弹不出来
    ⇒ 下面所有依赖面板的点击（`.tsw` / `.pval` / `#pclose`）全部作废。
    ⇒ 正确口径：**从空画布开始，让事件自己把场景建出来**（录屏的 `init.bs` 本来就是空的）。"""
    try:
        pal = _chars(pg, "m", True)
        if not pal:
            print("  [preroll] 调色板里找不到 m，跳过"); return False
        p = pal[0]
        print("  [preroll] 调色板 m @ (%d,%d)" % (p["cx"], p["cy"]))
        _drag(pg, p["cx"], p["cy"], 520, 300)
        cs = _chars(pg, "m", False)
        if not cs:
            print("  [preroll] 拖出后画布上没有 m，跳过"); return False
        c = cs[0]
        # 猛甩撞左墙（左墙位置 ≈ hw-8，取 24）
        _fling(pg, c["cx"], c["cy"], 24, c["cy"])
        pg.wait_for_timeout(900)
        cs = _chars(pg, "m", False)
        cs = [q for q in cs if q["cx"] < 200]
        if not cs:
            print("  [preroll] 没碎出靠左的自由字符（撞墙速度不够？）")
        else:
            q = cs[0]
            print("  [preroll] 碎出的自由字符 @ (%d,%d)" % (q["cx"], q["cy"]))
            _drag(pg, q["cx"], q["cy"], x0, y0)
        print("  [preroll] 结果: %s" % json.dumps(pg.evaluate(JS_FRAME_SNAPSHOT), ensure_ascii=False))
        return True
    except Exception as ex:
        print("  [preroll] 异常（已捕获）: %s" % ex)
        return False


def fmt(s, label):
    parts = []
    for r in s["ents"]:
        parts.append("%s:%s%s on=%s en=%s pts=%s%s%s" % (
            r["tag"], r["ch"] or "·", ("(body)" if r["hasBody"] else ""),
            r["on"], "T" if r["en"] else "F", r["pts"],
            " RET" if r["retired"] else "",
            " inBody" if r["inBody"] else ""))
    return "%-22s tt=%-7s ret=%-2s drawn=%-2s | %s" % (
        label, s["tt"], s["retiredN"], s.get("drawn", -1), "  ".join(parts) or "-")


def run(rec_path, speed=1.0, target=None, mark_every=1, verbose=True, expand_panel=True,
        dump=None, shot_dir=None, shot_at=(), anchor=True, fallback_click=True, preroll=False,
        label="", video_dir=None):
    d = json.load(io.open(rec_path, encoding="utf-8"))
    ev = d.get("events") or []
    env = d.get("env") or {}
    frames = d.get("frames") or []
    iw = int(env.get("iw") or 1432)
    ih = int(env.get("ih") or 751)
    dpr = int(env.get("dpr") or 2)
    prod = target or os.path.join(HERE, "index.html")
    url = "file:///" + os.path.abspath(prod).replace("\\", "/")
    tag_label = label or os.path.basename(prod).replace(".html", "")

    print("=" * 82)
    print("回放: %s" % os.path.basename(rec_path))
    print("  env : ver=%s ui=%s touch=%s iw=%d ih=%d dpr=%d savedAt=%s nb=%s nfl=%s"
          % (env.get("ver"), env.get("ui"), env.get("touch"), iw, ih, dpr,
             d.get("savedAt"), env.get("nb"), env.get("nfl")))
    print("  产品: %s  (%s)" % (prod, tag_label))
    print("  events=%d frames=%d initT=%s  anchor=%s preroll=%s"
          % (len(ev), len(frames), d.get("initT"), anchor, preroll))

    timeline = []
    physlog = []
    errs = []
    shots = []
    struct = []
    lateness = []          # ★R133i：每个事件的「落后计划多少 ms」——甩不出速度的第一嫌疑
    maxlate = [0.0]
    grablog = []           # ★R133i：每次 `up` 前读产品侧 `grab.svx/svy`（= 松手赋给体的初速度）
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        vctx = None
        vid_path = None
        if video_dir:
            # ★R133i：把整段回放录成视频（用户要的是「回放**演示**」，视频比静帧更直接）。
            #   用独立 context：`record_video_size` 必须与 viewport 同尺寸，否则会被拉伸。
            try:
                vctx = br.new_context(viewport={"width": iw, "height": ih},
                                      device_scale_factor=dpr,
                                      record_video_dir=video_dir,
                                      record_video_size={"width": iw, "height": ih})
                pg = vctx.new_page()
            except Exception as _ve:
                print("  ! 开录像失败（退回普通页面）: %s" % _ve)
                vctx = None
                pg = br.new_page(viewport={"width": iw, "height": ih}, device_scale_factor=dpr)
        else:
            pg = br.new_page(viewport={"width": iw, "height": ih}, device_scale_factor=dpr)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        try:
            pg.goto(url)
            pg.wait_for_timeout(1500)
            pg.evaluate(JS_HOOK)
            if expand_panel:
                ex = pg.evaluate(JS_EXPAND)
                print("  面板展开: %s" % json.dumps(ex, ensure_ascii=False))
                pg.wait_for_timeout(600)

            if preroll:
                _preroll(pg, 225.2, 96.8)

            hitdiag = []
            t0 = None
            wall0 = time.time()
            frac = [0.0, 0.0]
            shots_done = set()
            last_xy = [None, None]      # ★R133i：指针当前位置，用来避免多补零位移样本

            for idx, e in enumerate(ev):
                ty = e.get("ty")
                t = float(e.get("t") or 0)
                x = e.get("x")
                y = e.get("y")
                btn = e.get("btn", 0)
                if btn is None:
                    btn = 0
                rec_el = str(e.get("el") or "")

                if t0 is None:
                    t0 = t
                target_wall = (t - t0) / 1000.0 / max(0.05, speed)
                now = time.time() - wall0
                if target_wall > now:
                    pg.wait_for_timeout(int((target_wall - now) * 1000))
                    late = 0.0
                else:
                    late = now - target_wall
                if late > maxlate[0]:
                    maxlate[0] = late
                lateness.append((t, ty, round(late * 1000)))

                # —— 锚定：录屏说指针在字符上，就把它锚到画布上那个字符的当前中心 ——
                if anchor and x is not None and rec_el.startswith("DIV.char"):
                    cs = _chars(pg, e.get("txt"), False)
                    if cs:
                        # ★R133i：取**离录屏坐标最近**的那个 char，不能盲取 cs[0]
                        #   —— 画布上可能同时有好几个同名 char（这里就有 m 体 + 碎出的 m），
                        #   取错一个算出的全局偏移就是错的，反而把后面所有坐标带偏
                        #   （实测旧版带 anchor 的命中率 20/37 反而低于不带 anchor 的 22/37）。
                        cur = min(cs, key=lambda c: (c["cx"] - x) ** 2 + (c["cy"] - y) ** 2)
                        if ty == "down":
                            frac = [cur["cx"] - x, cur["cy"] - y]
                        if frac != [0.0, 0.0]:
                            x = x + frac[0]
                            y = y + frac[1]

                if ty == "move" and x is not None:
                    pg.mouse.move(x, y)
                    last_xy[0], last_xy[1] = x, y
                elif ty == "down" and x is not None:
                    bn = "right" if btn == 2 else "left"
                    pg.mouse.move(x, y)
                    last_xy[0], last_xy[1] = x, y
                    pg.mouse.down(button=bn)
                    got = _hit(pg, x, y)
                    fb = None
                    if fallback_click and not _parse_el_ok(rec_el, got):
                        tg = rec_el.split("#")[0].split(".")[0].strip().upper()
                        if tg not in ("DIV", "CANVAS", ""):
                            fb = pg.evaluate(JS_FALLBACK_CLICK, [rec_el, x, y])
                    hitdiag.append((t, "down", rec_el, got, bn, fb))
                elif ty == "up" and x is not None:
                    bn = "right" if btn == 2 else "left"
                    # ★★R133i：**位置没变就别补那次 `move`**。
                    #   真实用户是「指针停住 ⇒ 抬手」，浏览器只发 `pointerup`，不插 `pointermove`；
                    #   而 Playwright 的 `mouse.up` 本身也只看当前位置。若在这里硬补一次
                    #   `mouse.move(x,y)`（坐标与上一条 move 相同 ⇒ 位移 0），产品会拿这个
                    #   **零位移样本**当"当前速度"⇒ `grab.svy` 归零 ⇒ 松手时赋给体的初速度为 0
                    #   ⇒ 撞墙只弹回、不碎。实测：t=4315.9 那记猛甩 svy=0（应为 −1807），
                    #   而同一记在录屏现场是碎的。这是**回放器**的失真，不是产品缺陷。
                    if last_xy[0] is None or abs(last_xy[0] - x) > 0.5 or abs(last_xy[1] - y) > 0.5:
                        pg.mouse.move(x, y)
                    last_xy[0], last_xy[1] = x, y
                    # ★R133i：松手**之前**读产品侧 `grab.svx/svy` —— 它就是松手时赋给体的初速度。
                    #   甩不出 `SHATTER_SPEED`（1100）时，别急着怀疑产品，先看这一个数。
                    g = None
                    try:
                        g = pg.evaluate(JS_GRAB)
                    except Exception:
                        pass
                    pg.mouse.up(button=bn)
                    if g is not None:
                        grablog.append({"t": t, "bn": bn, "grab": g})
                        if verbose:
                            print("        ↳ 松手前 grab=%s" % json.dumps(g, ensure_ascii=False))
                    got = _hit(pg, x, y)
                    fb = None
                    if fallback_click and not _parse_el_ok(rec_el, got):
                        tg = rec_el.split("#")[0].split(".")[0].strip().upper()
                        if tg not in ("DIV", "CANVAS", ""):
                            fb = pg.evaluate(JS_FALLBACK_CLICK, [rec_el, x, y])
                    hitdiag.append((t, "up", rec_el, got, bn, fb))
                elif ty == "menu" and x is not None:
                    pg.mouse.move(x, y)
                    pg.mouse.down(button="right")
                    pg.wait_for_timeout(40)
                    pg.mouse.up(button="right")
                    hitdiag.append((t, "menu", rec_el, _hit(pg, x, y), "right", None))
                elif ty == "key":
                    k = e.get("key")
                    if k:
                        try:
                            pg.keyboard.press(k)
                        except Exception:
                            pass

                if idx % max(1, mark_every) == 0 or ty in ("down", "up"):
                    s = pg.evaluate("()=>window.__mark('ev%d:%s')" % (idx, ty))
                    if s:
                        timeline.append(s)
                        if verbose:
                            print("  t=%-8.1f %-5s (%s,%s) %-26s %s"
                                  % (t, ty, x, y, rec_el[:26], fmt(s, "")))

                if idx % 25 == 0 or ty in ("down", "up"):
                    snap = pg.evaluate(JS_FRAME_SNAPSHOT)
                    mk = pg.evaluate("()=>window.__mark('phys')")
                    physlog.append((t, snap, mk))

                if shot_dir:
                    for st in shot_at:
                        if st not in shots_done and t >= st:
                            shots_done.add(st)
                            p = os.path.join(shot_dir, "t%07d_%s.png" % (int(st), tag_label))
                            try:
                                pg.screenshot(path=p)
                                shots.append({"t": st, "file": p,
                                              "state": pg.evaluate("()=>window.__mark('shot')")})
                                print("  [shot] t=%s -> %s" % (st, os.path.basename(p)))
                            except Exception as _se:
                                print("  ! 截图失败 %s" % _se)

            # 收尾前多放一会儿，让「撞碎后的那段」跑完
            pg.wait_for_timeout(1200)
            # ★R133i：录屏最后一个事件之后仍有「末尾时刻」的截图需求（例如 t=7500 看终态）。
            #   原来这里是个 `if st not in shots_done: continue` 的空转（什么都不做，等于没有收尾截图），
            #   现在补成真的截 —— 事件放完、状态已稳定，正好拍「残局」。
            for st in shot_at:
                if st in shots_done:
                    continue
                shots_done.add(st)
                p = os.path.join(shot_dir, "t%07d_%s.png" % (int(st), tag_label))
                try:
                    pg.screenshot(path=p)
                    shots.append({"t": st, "file": p,
                                  "state": pg.evaluate("()=>window.__mark('shot-tail')")})
                    print("  [shot] t=%s -> %s (收尾)" % (st, os.path.basename(p)))
                except Exception as _se:
                    print("  ! 收尾截图失败 %s" % _se)
            pg.evaluate("()=>{window.__frameMark=false;return true;}")
            struct = pg.evaluate(
                "()=>{var o=[],p=null;for(var i=0;i<window.__TL.length;i++){var s=window.__TL[i];"
                "var k=JSON.stringify(s.ents)+'|'+s.retiredN+'|'+s.drawn;"
                "if(k!==p){o.push(s);p=k;}}return o;}")

            if dump:
                try:
                    io.open(dump, "w", encoding="utf-8").write(
                        json.dumps({"timeline": timeline, "hits": hitdiag, "phys": physlog,
                                    "shots": shots, "struct": struct,
                                    "lateness": lateness, "maxLateMs": round(maxlate[0] * 1000),
                                    "grab": grablog,
                                    "source": os.path.basename(rec_path), "target": prod},
                                   ensure_ascii=False, indent=1))
                    print("  （时间线已存 %s）" % dump)
                except Exception as _de:
                    print("  ! 存盘失败: %s" % _de)

            print()
            print("-" * 82)
            print("命中元素诊断（回放 vs 录屏记录的 el）")
            print("-" * 82)
            nmatch = 0
            for (t, typ, r_el, got, bn, fb) in hitdiag:
                ok = _parse_el_ok(r_el, got)
                if ok:
                    nmatch += 1
                extra = ""
                if fb:
                    extra = "  ⟶回退点击 sel=%s ok=%s dist=%s" % (fb.get("q"), fb.get("ok"), fb.get("dist"))
                print("  %s t=%-8.1f %-5s[%-5s] 录屏=%-30s 回放=%s%s"
                      % ("  " if ok else "≠ ", t, typ, bn, str(r_el)[:30], str(got)[:40], extra))
            print("  命中一致: %d / %d" % (nmatch, len(hitdiag)))

            print()
            print("-" * 82)
            print("轨迹/实体状态变化（只在有变化时打印）")
            print("-" * 82)
            prev = None
            for s in struct:
                cur = {r["tag"]: r for r in s["ents"]}
                if prev is not None:
                    for k in prev:
                        if k not in cur:
                            print("  [%s] %s **消失** (曾 on=%s en=%s pts=%s)"
                                  % (s["tag"], k, prev[k]["on"], prev[k]["en"], prev[k]["pts"]))
                    for k in cur:
                        if k not in prev:
                            print("  [%s] %s 出现 on=%s en=%s pts=%s"
                                  % (s["tag"], k, cur[k]["on"], cur[k]["en"], cur[k]["pts"]))
                    for k in cur:
                        if k in prev:
                            a, b = prev[k], cur[k]
                            for f in ("on", "en", "retired", "inBody", "state"):
                                if a.get(f) != b.get(f):
                                    print("  [%s] %s %s: %s -> %s"
                                          % (s["tag"], k, f, a.get(f), b.get(f)))
                prev = cur

            print()
            print("-" * 82)
            print("结构对照（回放 vs 录屏 frames）：★录屏的 `bs` 只装有 Matter 体的物体，")
            print("从调色板拖出来的字符体**没有 mb** ⇒ 在录屏里全程不可见 —— 只看 `fl`。")
            print("-" * 82)
            for (t, snap, mk) in physlog:
                rec = None
                for f in frames:
                    if f.get("t", 0) >= t:
                        rec = f
                        break
                rn_fl = len((rec or {}).get("fl") or [])
                rn_bs = len((rec or {}).get("bs") or [])
                print("  t=%-8.1f 回放: nb=%d nfl=%d drawn=%s   录屏: bs=%d fl=%d"
                      % (t, snap["nbs"], snap["nfl"], (mk or {}).get("drawn", -1), rn_bs, rn_fl))

            print()
            print("-" * 82)
            print("节拍诊断（回放按录屏相对时间发事件；「落后」= 该事件比计划晚了多少 ms）")
            print("-" * 82)
            worst = sorted(lateness, key=lambda r: -r[2])[:8]
            for (lt, lty, lms) in worst:
                print("  落后 %5d ms  t=%-8.1f %s" % (lms, lt, lty))
            print("  最大落后 %.0f ms / 事件数 %d" % (maxlate[0] * 1000, len(lateness)))
            print()
            print("-" * 82)
            print("松手瞬间的产品侧 `grab` 速度（= 赋给体的初速度；撞碎阈值 SHATTER_SPEED=1100）")
            print("-" * 82)
            for r in grablog:
                g = r["grab"]
                sp = 0
                try:
                    sp = int((g.get("svx", 0) ** 2 + g.get("svy", 0) ** 2) ** 0.5)
                except Exception:
                    pass
                print("  t=%-8.1f [%-5s] kind=%-6s svx=%-6s svy=%-6s |v|=%d %s"
                      % (r["t"], r["bn"], g.get("k"), g.get("svx"), g.get("svy"), sp,
                         "≥阈值" if sp >= 1100 else ""))

            print()
            print("PAGEERRORS: %d" % len(errs))
            for e in errs[:8]:
                print("   !", str(e)[:160])
        except Exception as ex:
            print("!! 回放器自身异常（已捕获）: %s" % ex)
        finally:
            try:
                if vctx is not None:
                    # ★视频是**关 context 时才落盘**的：先关、再取路径、再改名。
                    #   （`pg.video` 必须在关闭前抓住引用，关掉之后再访问可能就没了。）
                    vid = None
                    try:
                        vid = pg.video
                    except Exception:
                        vid = None
                    try:
                        vctx.close()
                    except Exception:
                        pass
                    if vid is not None:
                        try:
                            src = vid.path()
                            if src and os.path.exists(src):
                                dst = os.path.join(video_dir, "%s.webm" % tag_label)
                                try:
                                    if os.path.exists(dst):
                                        os.remove(dst)
                                    os.rename(src, dst)
                                except Exception:
                                    dst = src
                                print("  [video] %s" % dst)
                        except Exception as _ve2:
                            print("  ! 取视频路径失败: %s" % _ve2)
                br.close()
            except Exception:
                pass
    print("DONE")
    return {"struct": struct, "shots": shots}


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    rec = args[0]
    sp, tgt, me, dump, exp, fbk, pre, anc, lab = 1.0, None, 1, None, True, True, False, True, ""
    shot_dir, shot_at, videod = None, [], None
    i = 1
    while i < len(args):
        a = args[i]
        if a == "--speed" and i + 1 < len(args):
            sp = float(args[i + 1]); i += 2
        elif a == "--target" and i + 1 < len(args):
            tgt = args[i + 1]; i += 2
        elif a == "--label" and i + 1 < len(args):
            lab = args[i + 1]; i += 2
        elif a == "--mark-every" and i + 1 < len(args):
            me = int(args[i + 1]); i += 2
        elif a == "--dump" and i + 1 < len(args):
            dump = args[i + 1]; i += 2
        elif a == "--shots" and i + 1 < len(args):
            shot_dir = args[i + 1]; i += 2
        elif a == "--video" and i + 1 < len(args):
            videod = args[i + 1]; i += 2
        elif a == "--shot-at" and i + 1 < len(args):
            shot_at = [float(v) for v in str(args[i + 1]).split(",") if v.strip()]
            i += 2
        elif a == "--preroll":
            pre = True; i += 1
        elif a == "--no-anchor":
            anc = False; i += 1
        elif a == "--no-expand":
            exp = False; i += 1
        elif a == "--no-fallback":
            fbk = False; i += 1
        else:
            i += 1
    if shot_dir:
        try:
            os.makedirs(shot_dir, exist_ok=True)
        except Exception:
            pass
    if videod:
        try:
            os.makedirs(videod, exist_ok=True)
        except Exception:
            pass
    run(rec, speed=sp, target=tgt, mark_every=me, expand_panel=exp, dump=dump,
        shot_dir=shot_dir, shot_at=shot_at, anchor=anc, fallback_click=fbk, preroll=pre,
        label=lab, video_dir=videod)
