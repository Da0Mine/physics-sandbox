# -*- coding: utf-8 -*-
"""_probe_r96.py —— R96 验收：左上角工具下拉新增**类别按钮「器件」**（首个器件 = 弹簧）。

用户 R96 原话：
  「再在左上角下拉框增加一个类别按钮，叫做器件，里面是可以拉出各种器件的，首先第一个叫做弹簧，
    也就是那个 kx 组成的弹簧可以从这里面直接拖出」

━━ 这一版钉住的契约 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

组 A（结构 / DOM）：
  A1 #trow 里有类别按钮 [data-tool="device"]。
  A2 子行 #dsub 存在、**初始不展开**（与形状行同一条规则：先点类别按钮才展开）。
  A3 #dsub 里第一个器件就是弹簧（[data-device="spring"]，**title 含「弹簧」** ——
     R97 起 chip 里不再写中文名，改走 title 的原生悬浮提示）。
  A4 **器件表与 DOM 同源**：DEVICES 里每一项都有对应 chip（防止「加了器件忘了加按钮」）。

组 B（点选武装 —— 与画笔/预设物体同一套手感）：
  B1 点「器件」⇒ TOOL.mode==='device' 且 #dsub 展开。
  B2 再点画布 ⇒ 场上多一个弹簧：中心 ≈ 点击点（±2px）、自然长度 == SPR_SPAWN_LEN、两端都没接上物体。
  B3 「单击只放一次」：放下后武装自动解除（mode===null）—— 与 shape/brush 同一条 R57 契约。
  B4 高中模式：放出来的弹簧带 auto 导轨且 |uy|≈0（**水平**）—— 高中规则⑥「没有斜弹簧」不破。
  B5 两行子面板互斥：器件展开时点形状行 ⇒ #dsub 收起、#tsub 展开。

组 C（★用户原话的手势：从面板**直接拖出**）：
  C1 在器件 chip 上按下 → 拖到画布 → 松手 ⇒ 那里多一个弹簧，中心 ≈ 落点（±2px）、len==SPR_SPAWN_LEN。
  C2 拖出是一次性动作：松手后不残留武装（mode===null）、devDrag 清干净。
  C3 负对照：把器件拖到**浮层上**（工具面板）松手 ⇒ 不生成任何东西。
  C4 拖动中真的画了落点虚影，两级尺子：
     C1c drawDeviceGhost 每帧都被调到（管道通）；
     C1d **画布上真的画出了那条线圈** —— 起止点 == 器件两端、锯齿振幅 ≈ 8px
         （hook cvx.moveTo/lineTo/stroke 记笔迹；空画布上每帧唯一一条 stroke 就是虚影）。
         ★ 这一条是变异测试 M-d 逼出来的：只数「函数被调用」时，把 drawDeviceGhost 挖空
         （`if(true)return;`）照样 20 次调用 ⇒ 假绿。尺子必须量到**画出来的东西**。

组 D（同源 / 负对照：新入口不许改动旧语义）：
  D1 **唯一创建咽喉**：点选放出的弹簧 与 拖出放出的弹簧 逐字段相同（len/ks/bounc/anc/dirLock）。
  D2 面板上按下不产生 grab（不许顺手搬动画布上的东西）。
  D3 makeSpring 语义未变：长度钳制 [110,340] 三档 + 高中方向吸附两档（R96 没碰它）。
  D4 器件模式武装时画布归工具所有：在既有弹簧上按下并拖动 ⇒ 只多出一个弹簧，
     **原来那个原地不动**（否则就是「点一下就顺手把物体拖走了」）。

组 E（卫生）：
  E9 全程无 JS 异常。

━━ 能力体检（旧基线）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
`typeof DEVICES==='undefined'` / `typeof placeDevice!=='function'` / 无 [data-tool="device"]
⇒ 整组**大声 SKIP**（并把体检到的实测值原样打出来），绝不 Traceback、绝不假绿。

━━ 本探针**不**覆盖的东西（有意为之）━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
**图标/外观**。R96b 用户反馈「那个器件的图标你咋用这个？这个图标在这里并不适用」，修法是
把类别按钮的图标从「锯齿折线（弹簧）」换成「六角螺母（通用零件）」。这件事**没有机器判据**：
试过的那一条（「类别图标 ≠ 器件 chip 图标」）是白测 —— 被投诉的那一版路径字符串本来就与 chip
不同，照样绿。图标属审美/语义判断，靠 `_shot_r96.py` 出的截图**人眼核对**
（`_r96_icon_zoom.png` = 工具行放大 3 倍）。别在下一轮再给它补一条假判据。

用法： D:/python3.12.1/python.exe _probe_r96.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import Suite

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
print("=" * 122)
print("R96 验收 —— 工具下拉新增类别「器件」（首个器件 = 弹簧，可从面板直接拖出）    基线 = %s" % HTML)
print("=" * 122)

VW, VH = 1400, 900
P_CLICK = (700, 300)      # 器件模式下点画布落点（远离面板/垃圾桶/手柄的空白区）
P_DROP = (760, 430)       # 面板拖出的落点
P_BODY = (500, 320)       # D4 用的「已有弹簧」位置

# ---- 页面内取的观测器（一律只读，不改产品状态）----------------------------------------
SPR_JS = """()=>{
  var a=bodies.filter(function(b){return b.kind==='S'&&!b.dead;});
  return a.map(function(b){
    return {x:b.x,y:b.y,len:b.len,ks:b.ks,bounc:b.bounc,cur:b.cur,
            e0:[b.e0.x,b.e0.y],e1:[b.e1.x,b.e1.y],
            anc:b.anc.map(function(q){return (q&&q.B)?1:0;}),
            lock:b.dirLock?{auto:!!b.dirLock.auto,ux:b.dirLock.ux,uy:b.dirLock.uy}:null};
  });
}"""

FEAT_JS = """()=>{
  return {btn:!!document.querySelector('#trow [data-tool="device"]'),
          sub:!!document.getElementById('dsub'),
          table:(typeof DEVICES!=='undefined'),
          place:(typeof placeDevice==='function'),
          ghost:(typeof drawDeviceGhost==='function'),
          endOut:(typeof endDeviceOut==='function')};
}"""

CHIP_JS = """()=>{
  var b=document.querySelector('#dsub [data-device="spring"]');
  if(!b)return null;
  var r=b.getBoundingClientRect();
  return [r.x+r.width/2,r.y+r.height/2];
}"""

STATE_JS = """()=>({mode:TOOL.mode,cont:!!TOOL.cont,armedKey:TOOL.armedKey,
                    dsub:document.getElementById('dsub').classList.contains('on'),
                    tsub:document.getElementById('tsub').classList.contains('on'),
                    devDrag:TOOL.devDrag?{id:TOOL.devDrag.id,x:TOOL.devDrag.x,y:TOOL.devDrag.y,
                                          moved:!!TOOL.devDrag.moved,over:!!TOOL.devDrag.over}:null})"""

# ★★R138-E④（用户 2026-10-08）：「高中模式」设置项已随「删除高中模式」整体删掉，
#   `.sbtn[data-mode="high"]` 在页面上不存在 ⇒ 旧的 `pg.click('#smenu .sbtn[data-mode=...]')`
#   会**等不到元素直至超时**（Playwright click 是 auto-waiting）⇒ 探针直接炸、后面组 C/D 全丢。
#   改为**直接赋 `PHYS_MODE`** 并**复刻原切换委托的全部副作用**（与 `_verify_r129.py` 同范式）。
#   ★B4 判的是「新放出来的弹簧带 auto 导轨」—— 那由 `makeSpring` 按 PHYS_MODE 现算，
#   与切换副作用无关；但 `dirLock` 补/摘那一步仍照原样复刻，保持与产品「切换」语义等价。
SET_MODE = r"""(m)=>{
  if(typeof PHYS_MODE==='undefined')return {err:'no-physmode'};
  PHYS_MODE=m;
  if(typeof syncModeUI==='function')syncModeUI();
  for(var i=0;i<bodies.length;i++){
    if(bodies[i].kind!=='W')continue;
    if(typeof applyWFrict==='function')applyWFrict(bodies[i]);
    if(typeof applyWBounc==='function')applyWBounc(bodies[i]);
  }
  for(var j=0;j<bodies.length;j++){
    var BW=bodies[j];
    if(BW.kind!=='W'||!BW.mb||BW.dead||BW.mb.isStatic)continue;
    Matter.Body.setAngularVelocity(BW.mb,0);
  }
  for(var k=0;k<bodies.length;k++){
    var S=bodies[k];
    if(S.kind!=='S'||S.dead)continue;
    for(var e=0;e<2;e++){if(S.anc[e]&&S.anc[e].B)springAnchorOffset(S,e);}
    if(PHYS_MODE==='high'){
      if(!S.dirLock){
        var dx=S.e1.x-S.e0.x,dy=S.e1.y-S.e0.y,dd=Math.hypot(dx,dy)||1e-6;
        S.dirLock={mx:S.x,my:S.y,ux:dx/dd,uy:dy/dd,auto:true};
        refreshSpringGeom(S);
      }
    }else if(S.dirLock&&S.dirLock.auto){S.dirLock=null;refreshSpringGeom(S);}
  }
  return {phys:PHYS_MODE};
}"""


def near(p, q, tol):
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol


with Suite(viewport=(VW, VH), html=HTML) as s:
    pg = s.page
    pg.goto(s.url)
    pg.wait_for_timeout(900)

    # ---- 能力体检：老基线没有这一套就直接 SKIP（大声）----------------------------------
    feat = pg.evaluate(FEAT_JS)
    print("\n能力体检：%s" % feat)
    have = feat["btn"] and feat["sub"] and feat["table"] and feat["place"]
    if not have:
        s.skip("R96 全部组", "本基线没有「器件」面板（btn=%s sub=%s table=%s place=%s）"
               % (feat["btn"], feat["sub"], feat["table"], feat["place"]))
        print("\nR96_ALL_OK: %s   SKIP=%s" % (not s.failed, s.skip_report()))
        sys.exit(0 if not s.failed else 1)

    # 给 drawDeviceGhost 装一个只读计数探针（验证「拖动中逐帧都调到了它」）。
    # 它是顶层 function 声明 ⇒ 同名全局绑定可覆盖；drawToolPreview 里调用的是全局名，
    # 所以这一层包装能看到每一次调用，且原函数照旧执行（画面不变）。
    #
    # ★ 但**光有计数是不够的**：变异测试 M-d（在 drawDeviceGhost 里插一句 `if(true)return;`，
    #   即「函数被调用、但什么都没画」）时计数照样是 20 —— 因为包装函数先 ++ 再委派，
    #   原函数有没有画它根本不知道。这是仪器缺陷，不是产品绿。
    #   所以再加一把尺子：**直接记录画布笔迹**（hook cvx.moveTo/lineTo/stroke，攒出每一条
    #   完整路径）。空画布上拖动器件时，每一帧唯一的一条 stroke 就是虚影线圈本身 ——
    #   于是「起止点 == 器件两端、振幅 ≈ 8px」可以直接量出来，M-d 那种「调用但不画」当场红。
    pg.evaluate("""()=>{
      window.__ghostN=0;window.__ghostXY=null;
      var _o=drawDeviceGhost;
      drawDeviceGhost=function(id,x,y){window.__ghostN++;window.__ghostXY=[x,y];return _o(id,x,y);};
      window.__sync=function(){window.__ghostN=0;window.__ghostXY=null;};
      window.__pen={n:0,last:null,cur:[]};
      var _mo=cvx.moveTo.bind(cvx),_lo=cvx.lineTo.bind(cvx),_st=cvx.stroke.bind(cvx);
      cvx.moveTo=function(x,y){window.__pen.cur.push([x,y]);return _mo(x,y);};
      cvx.lineTo=function(x,y){window.__pen.cur.push([x,y]);return _lo(x,y);};
      cvx.stroke=function(){window.__pen.n++;
        if(window.__pen.cur.length>=2)window.__pen.last=window.__pen.cur.slice();
        window.__pen.cur=[];return _st();};
      window.__penSync=function(){window.__pen.n=0;window.__pen.last=null;window.__pen.cur=[];};
    }""")

    # ================================ 组 A 结构 =========================================
    print("\n---- 组 A 结构 / DOM ----")
    s.chk("A1 类别按钮「器件」存在（#trow [data-tool=\"device\"]）", feat["btn"])
    s.chk("A2 #dsub 存在（器件子行）", feat["sub"])
    st0 = pg.evaluate(STATE_JS)
    s.chk("A2b 子行初始不展开（与形状行同规则）", st0["dsub"] is False,
          "dsub.on=%s" % st0["dsub"])
    # R97（用户：「直接用弹簧当做图标，不要再在按钮上写一个弹簧，鼠标悬浮时出现弹簧字样即可」）：
    # 名称从可见文本挪到 title（原生悬浮提示），所以这里改读 title。
    txt = pg.evaluate("""()=>{var b=document.querySelector('#dsub [data-device="spring"]');
                              return b?{t:(b.getAttribute('title')||''),x:b.textContent.trim(),
                                        svg:b.querySelectorAll('svg').length}:null;}""")
    s.chk("A3 第一个器件是弹簧（data-device=spring、title 含「弹簧」、chip 内有图标）",
          txt is not None and "弹簧" in txt["t"] and txt["svg"] == 1,
          "title=%r 可见文字=%r svg数=%s" % (txt["t"], txt["x"], txt["svg"]) if txt else "chip 不存在")
    s.chk("A3b R97：chip 里**不再有可见文字**（名称只走 title 悬浮提示）",
          txt is not None and txt["x"] == "",
          "可见文字=%r" % (txt["x"] if txt else None))
    same = pg.evaluate("""()=>{
      var chips=document.querySelectorAll('#dsub [data-device]');
      var ids=[];for(var i=0;i<chips.length;i++)ids.push(chips[i].getAttribute('data-device'));
      var miss=[];for(var j=0;j<DEVICES.length;j++){
        if(ids.indexOf(DEVICES[j].id)<0)miss.push(DEVICES[j].id);
      }
      return {n:ids.length,ids:ids,miss:miss};
    }""")
    s.chk("A4 器件表与 DOM 同源（表里每项都有 chip）", same["miss"] == [],
          "chips=%d %s miss=%s" % (same["n"], same["ids"], same["miss"]))

    # ★A5 曾经存在，已被**主动删除**（R96b）。原本写的是「类别按钮的图标不许等于任何一个器件
    #   chip 的图标」—— 想给用户那句「这个图标在这里并不适用」留一条回归。但它是个**白测**：
    #   第一版的类别图标（锯齿折线 `M2.8 12h2.5l2.2-5.6…`）与 chip 的图标路径
    #   （`M3 12h2.5l2.1-5.4…`）**本来就是两个不同的字符串** ⇒ 拿被投诉的那一版去跑，它照样绿。
    #   抓不住任何东西的判据 = 噪声（本项目的老规矩：登记前先证明它能红）。
    #   ⇒ 图标属于**审美/语义**判断，没有诚实的机器判据（「必须含闭合多边形」之类只是在复述实现，
    #     不是测行为）。它由 `_shot_r96.py` 生成截图后**人眼核对**（`_r96_icon_zoom.png` 是 3 倍
    #     放大的工具行）。这条纪律写在这里，免得下一轮又想给它补一条假判据。

    # ================================ 组 B 点选 =========================================
    print("\n---- 组 B 点选武装（画笔/预设物体同一套手感）----")
    pg.click("#ttoggle")                     # 先展开工具行（#trow 初始 display:none，点不到里面的按钮）
    pg.wait_for_timeout(150)
    pg.click('#trow [data-tool="device"]')
    pg.wait_for_timeout(120)
    st = pg.evaluate(STATE_JS)
    s.chk("B1 点「器件」⇒ mode==='device' 且 #dsub 展开",
          st["mode"] == "device" and st["dsub"], "mode=%s dsub=%s" % (st["mode"], st["dsub"]))

    pg.evaluate("clearAll()")
    pg.wait_for_timeout(150)
    pg.mouse.click(P_CLICK[0], P_CLICK[1])
    pg.wait_for_timeout(200)
    sp = pg.evaluate(SPR_JS)
    okB2 = len(sp) == 1 and near((sp[0]["x"], sp[0]["y"]), P_CLICK, 2) and abs(sp[0]["len"] - 110) < 0.01 \
        and sp[0]["anc"] == [0, 0]
    s.chk("B2 点画布 ⇒ 多一个弹簧（中心≈点击点、len==SPR_SPAWN_LEN=110、两端未接）", okB2,
          "n=%d %s" % (len(sp), sp[0] if sp else None))
    st = pg.evaluate(STATE_JS)
    s.chk("B3 单击只放一次：放下后武装解除", st["mode"] is None,
          "mode=%s cont=%s" % (st["mode"], st["cont"]))

    # B4 高中模式：auto 导轨 + 水平（工具行此时已经开着，不要再点 #ttoggle —— 那是开关）
    # ★R138-E④：模式按钮已删 ⇒ 模式改程序化（SET_MODE）；**保留**面板开/关两步，
    #   它们仍在验「设置面板能开能关」这条既有覆盖。
    pg.click('#trow [data-tool="settings"]'); pg.wait_for_timeout(150)
    pg.evaluate(SET_MODE, "high"); pg.wait_for_timeout(150)
    pg.click("#sclose"); pg.wait_for_timeout(120)
    pm = pg.evaluate("()=>PHYS_MODE")
    pg.evaluate("clearAll()"); pg.wait_for_timeout(120)
    pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(120)
    pg.mouse.click(P_CLICK[0], P_CLICK[1] - 60); pg.wait_for_timeout(200)
    spH = pg.evaluate(SPR_JS)
    lockH = spH[0]["lock"] if spH else None
    s.chk("B4 高中：放出的弹簧带 auto 导轨且水平（规则⑥）",
          pm == "high" and len(spH) == 1 and lockH is not None and lockH["auto"]
          and abs(lockH["uy"]) < 1e-6,
          "PHYS_MODE=%s n=%d lock=%s" % (pm, len(spH), lockH))
    # 切回大学，后面的组按大学语义跑
    pg.click('#trow [data-tool="settings"]'); pg.wait_for_timeout(150)
    pg.evaluate(SET_MODE, "uni"); pg.wait_for_timeout(150)
    pg.click("#sclose"); pg.wait_for_timeout(120)

    # B5 两行互斥
    st = pg.evaluate(STATE_JS)
    if st["mode"] != "device":       # B4 里点完画布已解除武装，重新武装
        pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(120)
    pg.click('#trow [data-tool="shape"]'); pg.wait_for_timeout(150)
    st = pg.evaluate(STATE_JS)
    s.chk("B5 点形状行 ⇒ #dsub 收起 + #tsub 展开（两行互斥）",
          st["dsub"] is False and st["tsub"] is True,
          "dsub=%s tsub=%s mode=%s" % (st["dsub"], st["tsub"], st["mode"]))
    pg.evaluate("setToolMode(null)"); pg.wait_for_timeout(80)   # 收尾（纯状态复位）

    # ================================ 组 C 面板拖出 =====================================
    print("\n---- 组 C 从面板直接拖出（用户原话手势）----")
    pg.evaluate("clearAll()"); pg.wait_for_timeout(120)
    pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(150)
    chip = pg.evaluate(CHIP_JS)
    s.chk("C0 器件 chip 可见可取到坐标（#dsub 展开后）",
          chip is not None and chip[0] > 5 and chip[1] > 5, "chip=%s" % chip)

    if chip:
        pg.mouse.move(chip[0], chip[1]); pg.wait_for_timeout(50)
        pg.mouse.down(); pg.wait_for_timeout(50)
        d0 = pg.evaluate(STATE_JS)["devDrag"]
        s.chk("C1a 按下未移动 ⇒ 还是「点击」语义（moved 仍为 False）",
              d0 is not None and d0["moved"] is False and d0["id"] == "spring",
              "devDrag=%s" % d0)
        # 真鼠标拖到画布
        midx, midy = (chip[0] + P_DROP[0]) / 2, (chip[1] + P_DROP[1]) / 2
        pg.mouse.move(midx, midy, steps=6); pg.wait_for_timeout(60)
        pg.evaluate("__sync();__penSync();")
        pg.mouse.move(P_DROP[0], P_DROP[1], steps=6)
        pg.wait_for_timeout(220)            # 让渲染循环跑几帧
        d1 = pg.evaluate(STATE_JS)["devDrag"]
        ghostN = pg.evaluate("()=>window.__ghostN")
        ghostXY = pg.evaluate("()=>window.__ghostXY")
        pen = pg.evaluate("()=>({n:window.__pen.n,last:window.__pen.last})")
        s.chk("C1b 拖动中：moved + over 成立，且落点 == 指针位置",
              d1 is not None and d1["moved"] and d1["over"] and near((d1["x"], d1["y"]), P_DROP, 3),
              "devDrag=%s" % d1)
        s.chk("C1c 拖动中逐帧调用落点虚影（drawDeviceGhost 每帧都调到）",
              ghostN > 0 and ghostXY is not None and near(ghostXY, P_DROP, 3),
              "ghostN=%s ghostXY=%s" % (ghostN, ghostXY))
        # ★ 决定性那一把尺子：画布上真的画出了那条线圈。
        # 空画布 + 拖动中 ⇒ 每帧唯一一条 stroke 就是虚影本身；drawSpring 的路径**起止点就是
        # 两端端点**（无锚 ⇒ 不缩进），中段是 ±amp 的锯齿。于是三个量都能硬判：
        #   起点 == (落点-85, 落点)  终点 == (落点+85, 落点)  锯齿振幅 ≈ 8px
        # （M-d 那种「调用了但没画」在这里必然是 last=None ⇒ 红。）
        half = 110 / 2
        p0, p1 = (P_DROP[0] - half, P_DROP[1]), (P_DROP[0] + half, P_DROP[1])
        amp = 0.0
        if pen["last"]:
            amp = max(abs(q[1] - P_DROP[1]) for q in pen["last"])
        okPen = (pen["last"] is not None and len(pen["last"]) >= 6
                 and near(pen["last"][0], p0, 1.2) and near(pen["last"][-1], p1, 1.2)
                 and 5.0 <= amp <= 12.0)
        s.chk("C1d 画布上真的画出了那条线圈（起止点==器件两端、锯齿振幅≈8px）", okPen,
              "strokes=%d pts=%s 首=%s 末=%s amp=%.2f"
              % (pen["n"], len(pen["last"]) if pen["last"] else None,
                 pen["last"][0] if pen["last"] else None,
                 pen["last"][-1] if pen["last"] else None, amp))
        pg.mouse.up(); pg.wait_for_timeout(250)
        sp = pg.evaluate(SPR_JS)
        st = pg.evaluate(STATE_JS)
        s.chk("C1 拖出松手 ⇒ 落点处多一个弹簧（中心≈落点、len==SPR_SPAWN_LEN=110）",
              len(sp) == 1 and near((sp[0]["x"], sp[0]["y"]), P_DROP, 2) and abs(sp[0]["len"] - 110) < 0.01,
              "n=%d %s" % (len(sp), sp[0] if sp else None))
        s.chk("C2 拖出是一次性动作：松手后不残留武装、devDrag 清干净",
              st["mode"] is None and st["devDrag"] is None,
              "mode=%s devDrag=%s" % (st["mode"], st["devDrag"]))

    # C3 负对照：拖到浮层上松手
    pg.evaluate("clearAll()"); pg.wait_for_timeout(120)
    pg.evaluate("setToolMode(null)"); pg.wait_for_timeout(80)   # 先把状态压到「未武装」，免得
                                                               # 上一组的残留武装把这一次点击读成「取消」
    pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(150)
    chip = pg.evaluate(CHIP_JS)
    st = pg.evaluate(STATE_JS)
    s.chk("C3-setup 器件行已展开且 chip 可点（夹具自证）",
          chip is not None and chip[0] > 5 and chip[1] > 5 and st["mode"] == "device",
          "chip=%s mode=%s" % (chip, st["mode"]))
    if chip and chip[0] > 5:
        tt = pg.evaluate("""()=>{var r=document.getElementById('ttoggle').getBoundingClientRect();
                                return [r.x+r.width/2,r.y+r.height/2];}""")
        pg.mouse.move(chip[0], chip[1]); pg.wait_for_timeout(50)
        pg.mouse.down(); pg.wait_for_timeout(50)
        pg.mouse.move(tt[0], tt[1], steps=8); pg.wait_for_timeout(150)
        dOver = pg.evaluate(STATE_JS)["devDrag"]
        pg.mouse.up(); pg.wait_for_timeout(200)
        sp = pg.evaluate(SPR_JS)
        s.chk("C3 负对照：拖到工具面板上松手 ⇒ over=False 且不生成任何东西",
              dOver is not None and dOver["moved"] and dOver["over"] is False and len(sp) == 0,
              "over=%s n=%d" % (dOver["over"] if dOver else None, len(sp)))
    pg.evaluate("setToolMode(null)"); pg.wait_for_timeout(80)

    # ================================ 组 D 同源 / 负对照 ================================
    print("\n---- 组 D 同源 / 负对照（新入口不许改动旧语义）----")
    # D1 点选 vs 拖出：逐字段相同
    pg.evaluate("clearAll()"); pg.wait_for_timeout(120)
    pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(120)
    pg.mouse.click(620, 300); pg.wait_for_timeout(200)        # 点选放出的
    pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(120)
    chip = pg.evaluate(CHIP_JS)
    if chip:
        pg.mouse.move(chip[0], chip[1]); pg.wait_for_timeout(40)
        pg.mouse.down(); pg.mouse.move(chip[0] + 40, chip[1] + 40, steps=4); pg.wait_for_timeout(50)
        pg.mouse.move(900, 380, steps=8); pg.wait_for_timeout(120)
        pg.mouse.up(); pg.wait_for_timeout(220)
    sp = pg.evaluate(SPR_JS)
    fields = ["len", "ks", "bounc", "anc", "lock"]
    diff = []
    if len(sp) == 2:
        for f in fields:
            if sp[0][f] != sp[1][f]:
                diff.append((f, sp[0][f], sp[1][f]))
    s.chk("D1 唯一创建咽喉：点选放出的 == 拖出放出的（len/ks/bounc/anc/dirLock 逐字段）",
          len(sp) == 2 and not diff,
          "n=%d diff=%s" % (len(sp), diff if diff else "无"))

    # D2 面板上按下不产生 grab
    pg.evaluate("clearAll()"); pg.wait_for_timeout(120)
    pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(150)
    chip = pg.evaluate(CHIP_JS)
    if chip:
        pg.mouse.move(chip[0], chip[1]); pg.wait_for_timeout(40)
        pg.mouse.down(); pg.wait_for_timeout(80)
        gk = pg.evaluate("()=>({k:grab.kind,o:(grab.obj&&grab.obj.kind)||null})")
        pg.mouse.move(chip[0] + 60, chip[1] + 60, steps=4); pg.wait_for_timeout(80)
        gk2 = pg.evaluate("()=>({k:grab.kind,o:(grab.obj&&grab.obj.kind)||null})")
        pg.mouse.up(); pg.wait_for_timeout(120)
        s.chk("D2 面板上按下不产生 grab（不许顺手搬走画布上的东西）",
              gk["k"] is None and gk2["k"] is None, "down=%s move=%s" % (gk, gk2))
    pg.evaluate("setToolMode(null)"); pg.wait_for_timeout(80)

    # D3 makeSpring 语义未变（长度钳制 + 高中方向吸附）
    pg.evaluate("clearAll()"); pg.wait_for_timeout(100)
    uni = pg.evaluate("""()=>{
      var r=[],ps=[[100,100,300,100],[100,100,900,100],[100,100,140,100],[100,100,300,180]];
      for(var i=0;i<ps.length;i++){
        var b=makeSpring(ps[i][0],ps[i][1],ps[i][2],ps[i][3]);
        r.push({len:b.len,e1:[b.e1.x,b.e1.y]});
        killBody(b);
      }
      return r;
    }""")
    okU = (abs(uni[0]["len"] - 200) < 0.01 and near(uni[0]["e1"], (300, 100), 0.5)
           and abs(uni[1]["len"] - 340) < 0.01 and near(uni[1]["e1"], (440, 100), 0.5)
           and abs(uni[2]["len"] - 110) < 0.01 and near(uni[2]["e1"], (210, 100), 0.5)
           and abs(uni[3]["len"] - 215.41) < 0.05 and near(uni[3]["e1"], (300, 180), 0.5))
    s.chk("D3a 大学：长度钳制 [110,340] 与方向不吸附（4 档）", okU, "%s" % uni)

    pg.evaluate("PHYS_MODE='high'")
    hi = pg.evaluate("""()=>{
      var r=[],ps=[[100,100,300,180],[100,100,160,300]];
      for(var i=0;i<ps.length;i++){
        var b=makeSpring(ps[i][0],ps[i][1],ps[i][2],ps[i][3]);
        r.push({len:b.len,e1:[b.e1.x,b.e1.y],lock:b.dirLock?{ux:b.dirLock.ux,uy:b.dirLock.uy}:null});
        killBody(b);
      }
      return r;
    }""")
    pg.evaluate("PHYS_MODE='uni'")
    okH = (abs(hi[0]["len"] - 215.41) < 0.05 and near(hi[0]["e1"], (315.41, 100), 0.5)
           and hi[0]["lock"] and abs(hi[0]["lock"]["uy"]) < 1e-9
           and abs(hi[1]["len"] - 208.81) < 0.05 and near(hi[1]["e1"], (100, 308.81), 0.5)
           and hi[1]["lock"] and abs(hi[1]["lock"]["ux"]) < 1e-9)
    s.chk("D3b 高中：就地吸附到最近轴（横/竖两档）+ auto 导轨", okH, "%s" % hi)

    # D4 器件模式武装时画布归工具所有
    pg.evaluate("clearAll()"); pg.wait_for_timeout(120)
    pg.evaluate("()=>{placeDevice('spring',%d,%d);return true;}" % P_BODY)   # 摆一个已有弹簧（不走 UI，只为当靶子）
    pg.wait_for_timeout(150)
    base = pg.evaluate(SPR_JS)
    pg.click('#trow [data-tool="device"]'); pg.wait_for_timeout(120)
    pg.mouse.move(P_BODY[0], P_BODY[1]); pg.wait_for_timeout(50)
    pg.mouse.down(); pg.wait_for_timeout(50)
    pg.mouse.move(P_BODY[0] + 90, P_BODY[1], steps=8); pg.wait_for_timeout(150)
    pg.mouse.up(); pg.wait_for_timeout(200)
    sp = pg.evaluate(SPR_JS)
    stayed = len(base) == 1 and near((base[0]["x"], base[0]["y"]), P_BODY, 1)
    # 放下的新弹簧落在按下点，所以两枚中心都在 P_BODY；关键是**没有任何一枚被拖到 P_BODY+90**
    dragged = any(near((q["x"], q["y"]), (P_BODY[0] + 90, P_BODY[1]), 40) for q in sp)
    s.chk("D4 器件武装时画布归工具：多出一个弹簧、原来那个原地不动（没被顺手拖走）",
          len(sp) == 2 and stayed and not dragged,
          "n=%d 靶仍在原地=%s 有被拖走的=%s" % (len(sp), stayed, dragged))
    pg.evaluate("setToolMode(null)")

    # ================================ 组 E 卫生 =========================================
    print("\n---- 组 E 卫生 ----")
    s.chk("E9 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:3]))

    sr = s.skip_report()
    print("\nR96_ALL_OK: %s   SKIP=%s" % (not s.failed, sr))
    if s.failed:
        print("失败项：%s" % s.failed)
