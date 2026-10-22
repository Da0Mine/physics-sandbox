# -*- coding: utf-8 -*-
"""R57 verify —— 用户 9 项修正里、靠「几何 + 真实鼠标」才能验的部分。

本套件覆盖：
  #51 (R57-2) 拖弧两端手柄调整长度时，**整条弧处于固定状态**，松开才解除
  #52 (R57-3) 弧可以超过 180°（旧代码一到 180° 就「跳回原点、变成小小一截」）
  #56 (R57-7) 符号面板新增 k 和 x
  #57 (R57-8) vt 拼出来是**线条**（杆）、kx 拼出来是**弹簧**，且弹簧满足完整行为规格

#50（单击画一次/双击连续）与 #53/#55（只有线才响应、画笔模式悬浮）由
_probe_r57_tooltap.py / _smoke_r53.py / _smoke_r54.py 覆盖；#54（抖动）由
_probe_r57_jitter.py 覆盖。

运行：D:/python3.12.1/python.exe _verify_r57.py
"""
import os, sys, math, time
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file:///" + os.path.abspath(BASE).replace("\\", "/")
print("基线文件: %s" % BASE)
VW, VH = 1400, 900
ok = 0; fail = 0; skip = 0; errs = []


def chk(name, cond, msg):
    global ok, fail
    if cond:
        ok += 1; print("PASS %s | %s" % (name, msg))
    else:
        fail += 1; print("FAIL %s | %s" % (name, msg))


def chk_pre(name, pre_ok, cond, msg, pre_msg=""):
    """带**前提门**的判据：前提不成立时记 SKIP，而不是判红。

    ★★为什么需要它（本轮 flaky 根因，2026-10-04）：
      `57-4a` 守的是「**处于原长时**弹簧不产生净力」。但夹具把方块摆到
      `H.y = S.e1.y + 55` 的那一刻，`S.e1` 还带着弹簧自身的摆动 —— 等 120ms 后
      弹簧荡到别处，`cur` 早就不是 `L₀` 了（实测 `cur=193.0~196.2` vs `L₀=200`，
      即**压缩 4~7px**）。压缩态当然有净力把宿主往外顶 ⇒ 改前也绿/改后偶红，
      5 次里 2 红 3 绿，**与产品无关**。
      ⇒ 前提（`|cur−L₀|` 足够小）不成立时，这条尺子**量不到它要守的东西**，
        记 SKIP 是诚实的；硬判红则是把仪器缺陷记成产品缺陷（违反纪律
        「夹具浮在出厂默认上 = 仪器缺陷」的同类错误）。"""
    global ok, fail, skip
    if not pre_ok:
        skip += 1
        print("SKIP %s | 前提不成立 → 本尺量不到目标：%s" % (name, pre_msg))
        return
    if cond:
        ok += 1; print("PASS %s | %s" % (name, msg))
    else:
        fail += 1; print("FAIL %s | %s" % (name, msg))


# ---------------------------------------------------------------- helpers
JS_MKARC = """
(cfg)=>{
  var r=shapeArcPts(cfg.cx,cfg.cy,cfg.rx,cfg.ry,cfg.a0,cfg.a1);
  var B=mkBoundary(r.pts,{shape:'arc',closed:false,ell:r.ell});
  window.__ARC=B;
  return {x:B.x,y:B.y,n:B.pts.length};
}
"""
JS_SWEEP = """
()=>{var B=window.__ARC;return {sw:B.ell.a1-B.ell.a0,n:B.pts.length,
     hw:B.hw,hh:B.hh,y:B.y,x:B.x,static:!!(B.mb&&B.mb.isStatic),lock:!!B.editLock};}
"""
JS_PT = """
(a)=>{var B=window.__ARC,e=B.ell,wc=arcWorldCenter(B);
     return [wc.x+Math.cos(a)*e.rx, wc.y+Math.sin(a)*e.ry];}
"""


def hover_endpoint(pg, which, tries=6):
    """把指针挪到弧端点手柄上（端点位置每帧在刷新，所以迭代逼近）。"""
    ep = None
    for _ in range(tries):
        ep = pg.evaluate("(w)=>{var p=arcEndWorld(window.__ARC,w);return [p.x,p.y];}", which)
        pg.mouse.move(ep[0], ep[1])
        pg.wait_for_timeout(60)
        on = pg.evaluate(
            "()=>[ark[0].classList.contains('on'),ark[1].classList.contains('on'),arcHov?arcHov.wshape:null]")
        if on[0] and on[1] and on[2] == 'arc':
            return ep, True
    return ep, False


def drag_arc_endpoint(pg, which, a_from, a_to, steps=26):
    """按住端点手柄，把角度从 a_from 连续（小步）拖到 a_to。返回拖完后的状态。"""
    for i in range(steps + 1):
        a = a_from + (a_to - a_from) * i / steps
        p = pg.evaluate(JS_PT, a)
        if i == 0:
            pg.mouse.move(p[0], p[1]); pg.mouse.down()
        else:
            pg.mouse.move(p[0], p[1])
        pg.wait_for_timeout(18)
    return pg.evaluate(JS_SWEEP)


def dock_pos(pg, ch):
    """面板里那个字母的屏幕中心（用于模拟「从面板拖一个字母出来」）。"""
    return pg.evaluate("""(ch)=>{var els=[...document.querySelectorAll('#panel .char')];
      for(var i=0;i<els.length;i++){var e=els[i];
        if(e.textContent===ch&&e.style.display!=='none'){var r=e.getBoundingClientRect();
          return [r.x+r.width/2,r.y+r.height/2];}}return null;}""", ch)


def drag_letter(pg, ch, tx, ty):
    p = dock_pos(pg, ch)
    if p is None:
        print("   !! 面板里没有 '%s'" % ch); return False
    pg.mouse.move(p[0], p[1]); pg.mouse.down()
    pg.mouse.move((p[0] + tx) / 2, (p[1] + ty) / 2, steps=8)
    pg.mouse.move(tx, ty, steps=8); pg.wait_for_timeout(40); pg.mouse.up()
    # 从面板拖出来的自由字母会带着拖拽速度滑一段再停 —— 必须等它安定，否则「瞄着看得见的
    # 那个字母丢过去」也会因为对方已经滑走而落空（这是取样时机问题，不是产品 bug）。
    pg.wait_for_timeout(1200)
    return True


def reset_spring_fixture(pg):
    """把「横线 + 弹簧 + 方块宿主」复位到**真静定**起点（规格④⑥ 的共用前置）。

    三个东西必须一起摆正，缺一个都会留下残余瞬态，把随后的抓取搞砸：
      · 位置：宿主按自己的锚偏移 (0,-55) 就位（不能直接摆到 e1 上 —— 那里与弹簧 8px 厚的
        Matter 镜像板重叠，会被求解器弹开，实测宿主 y 位移 179.9，压根不是拖动造成的）；
      · **姿态**：锚偏移是宿主本地坐标，而 57-4b/5/6 会把宿主甩成任意转角（实测残留
        -272.2°）。只摆位置的话，同帧 springSyncEnds 就按本地偏移重算
        e1 = pos + R(th)·(0,-55) = (555.0, 252.8)，把硬写进去的原长 200 变成 260.4 ——
        弹簧当帧判定「伸长了 60px」，弹力把宿主甩走（0.6s 漂 77px，th 转到 -119.8°）。
        抓取窗口只有 SPR_GRAB=16px，鼠标恰好落在这段漂移里的那一次就抓空
        （现象：57-7 报「0 次平移调用」）。th 归零后 pos+R(0)·(0,-55) = (500,200) = e0 同高，
        cur == len，才是真静定；
      · 速度：线速度/角速度都清零，否则同样的漂移换个方向发生。
    """
    pg.evaluate("""()=>{
      var S=window.__SP,H=window.__HOST,a=S.anc[1];
      H.x=S.e0.x+S.len;H.y=S.e0.y+55;H.vx=0;H.vy=0;H.th=0;H.om=0;
      if(H.mb){Matter.Body.setPosition(H.mb,{x:H.x,y:H.y});
               Matter.Body.setAngle(H.mb,0);
               Matter.Body.setVelocity(H.mb,{x:0,y:0});Matter.Body.setAngularVelocity(H.mb,0);
               Matter.Sleeping.set(H.mb,false);}
      springSetEnd(S,1,H.x,H.y-55);
      if(a){a.ox=0;a.oy=-55;}
      springSyncEnds(S);
      window.__sd=[];
      return [S.cur,S.len];}
    """)


def settle_spring(pg, timeout=4.0, tol=None, need=6, cur_tol=None):
    """等弹簧**真的**安定下来（中心点在连续 need 帧里不动），而不是等一个固定毫秒数。

    前面几段攒下的形变要好几帧才耗散完，需要等多久取决于机器负载；等不对就会在漂移中途
    去抓，SPR_GRAB 只有 16px 必空。

    判据要对着「它到底在防什么」来定：防的是「按下的那一瞬，线已经跑出抓取带」。

    ★★2026-10-04 修（57-7 偶发「0 次平移调用」空抓的根因；失败现场的自诊断串就在手边）：
      那次报的是「抓取前弹簧**已站住**（耗时 1386ms，6 帧内中心漂移 7.75px，判据 <8.0px）」
      —— **判据 8.0、实测 7.75，卡在门槛边缘就退出了**。但那**不是稳态**：
      6 帧窗（≈100ms）太短，容易整段落在摆动的**转折点**上（速度瞬时近 0、马上反向）
      ⇒「漂移看起来小」而实际立刻又走开 ⇒ 从读坐标到 mouse.down() 投递完的那 ~3 帧里，
      中心已漂出 SPR_GRAB=16px ⇒ 抓空。
      ⇒ 本函数加两个**正交**的加固（默认值保持旧行为不变，由调用方按需开启）：
        ① `need` 6 → 12（窗口 100ms → 200ms）：信噪比翻倍，转折点藏不住；
        ② `cur_tol`（新增）：抓空的物理本质是「**弹簧在摆**」——摆动时长度也在变。
           只盯中心位置会漏掉「中心暂时不动、但长度还在变」的构型；同时要求 |Δcur| 稳定
           才对准症状。
      为什么 tol 不一起收到 4.0：见下方「两版被实测否掉」第 2 条 —— 12 帧窗 + tol=4.0 时
      退出漂移 3.88px 正好卡门槛。6.0 = 实测稳态微摆 3.88px 的 ~1.55× 余量。

    （两版都被实测否掉了，记在这里免得再走一次：
      · tol=0.3px + 12 帧窗 —— 真稳态根本达不到（静定后 12 帧内仍有 ~1.4px 的求解器微摆），
        于是每次都跑满 4s 超时、白等 8s，而且报告里把「超时」写成了「已站住」；
      · tol=4.0px + 12 帧窗 —— 2874ms 才退出、退出时漂移 3.88px，正好卡在门槛上，换个负载
        就会翻到超时。窗口太长（200ms）是把「点击延迟」估大了 4 倍，才逼出这种临界值。）

    返回 {mx, n, mc, ms, settled, tol, need, cur_tol}：settled=False 表示超时未达标，
    调用方须如实描述（**不许把它写成「已站住」**）。
    """
    if tol is None:
        tol = 8.0                      # = SPR_GRAB/2，见上
    t0 = time.time()
    st = None
    settled = False
    while time.time() - t0 < timeout:
        st = pg.evaluate("""()=>{var S=window.__SP;
          window.__sd.push([S.x,S.y,S.cur]);
          if(window.__sd.length>%d)window.__sd.shift();
          var mx=0,mc=0;
          for(var i=1;i<window.__sd.length;i++){
            var d=Math.max(Math.abs(window.__sd[i][0]-window.__sd[0][0]),
                           Math.abs(window.__sd[i][1]-window.__sd[0][1]));
            if(d>mx)mx=d;
            var dc=Math.abs(window.__sd[i][2]-window.__sd[0][2]);
            if(dc>mc)mc=dc;}
          return {mx:mx,n:window.__sd.length,mc:mc};}""" % need)
        ok_pos = st["n"] >= need and st["mx"] < tol
        ok_cur = (cur_tol is None) or (st["n"] >= need and st["mc"] < cur_tol)
        if ok_pos and ok_cur:
            settled = True
            break
        pg.wait_for_timeout(50)
    if st is None:
        st = {"mx": -1, "n": 0, "mc": -1}
    st["ms"] = int((time.time() - t0) * 1000)
    st["settled"] = settled
    st["tol"] = tol
    st["need"] = need
    st["cur_tol"] = cur_tol
    return st


def drop_on_free(pg, ch, other):
    """把面板里的 ch 拖到「当前看得见的 other 自由字母」身上。"""
    base = pg.evaluate("""(c)=>{var d=freeL.filter(function(q){return q.ch===c;})[0];
      if(!d)return null;var r=d.el.getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2];}""", other)
    if base is None:
        print("   !! 画布上没有自由的 '%s'" % other); return False
    return drag_letter(pg, ch, base[0] + 30, base[1])


with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": VW, "height": VH})
    # ★★R131-63：无头 Chromium 报 `navigator.maxTouchPoints=10` ⇒ 产品 uiTouch() 真
    #   ⇒ body 挂 touch-panel-folded ⇒ 面板 translateY(-110%) 升到视口上方 ⇒
    #   下面 dock_pos/drop_on_free 用 getBoundingClientRect() 取到的字母坐标 y<0，
    #   鼠标点在窗口外 ⇒ 「拖不出字母」⇒ 57-vt / 57-kx 全假红（实测 rods=0、freeL=[]）。
    #   桌面浏览器 maxTouchPoints 本就是 0，这里覆写 = **忠实模拟桌面环境**。
    #   说明与实测见 _harness.py 的 _DESKTOP_INIT 与 _diag_r182/r185.py。
    pg.add_init_script(
        "Object.defineProperty(navigator,'maxTouchPoints',{get:()=>0,configurable:true});"
        "Object.defineProperty(navigator,'msMaxTouchPoints',{get:()=>0,configurable:true});")
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(450)

    # ★★R136（用户拍板「电脑版也默认收起」）：覆写 maxTouchPoints 之后**面板仍是收起的**
    #   （折叠类不再跟 touch-ui 同进同退）⇒ 上面那条老解释的结论已过期，必须显式展开，
    #   否则同一个「y<0 ⇒ 拖不出字母 ⇒ 全假红」会原样复现。这一句只是把测量前提做出来；
    #   轮询到面板真的回到视口内（不靠固定 sleep 猜 0.3s 过渡跑完没有）。
    pg.evaluate("()=>{var t=document.getElementById('panelToggle');"
                "if(document.body.classList.contains('touch-panel-folded')&&t)t.click();}")
    _open_ok = False
    for _ in range(25):
        pg.wait_for_timeout(60)
        _st = pg.evaluate("()=>{var b=document.body,p=document.getElementById('panel');"
                          "return [b.classList.contains('touch-panel-folded'),"
                          "p?p.getBoundingClientRect().top:-1];}")
        if (not _st[0]) and _st[1] > 0:
            _open_ok = True
            break
    chk("R136 夹具前提：面板已展开（两版初始都收起）", _open_ok,
        "面板仍是折叠态/未回位 ⇒ 下面按屏幕坐标拖字母必假红")

    # 关掉重力：本套件测的是「手柄拖拽 / 角度 / 拼接 / 弹簧状态机」的几何与状态，
    # 不需要自由落体干扰。测完恢复（#51 那段会临时再打开，用来证明「固定」真的在起作用）。
    pg.evaluate("()=>{window.__G=GRAV;GRAV=0;}")
    pg.wait_for_timeout(80)

    # ================================================================ #52 弧 > 180°
    pg.evaluate(JS_MKARC, {"cx": 700, "cy": 420, "rx": 200, "ry": 150, "a0": 0, "a1": math.pi / 2})
    pg.wait_for_timeout(150)
    base = pg.evaluate(JS_SWEEP)
    diag0 = math.hypot(base['hw'] * 2, base['hh'] * 2)
    chk("52a) 默认弧 = 90°（a0=0, a1=π/2）", abs(base['sw'] - math.pi / 2) < 1e-6, "sweep=%.4f" % base['sw'])

    ep, latched = hover_endpoint(pg, 1)
    chk("52b) 悬浮弧端点 -> 黄色角度手柄出现", latched, "latch=%s ep=(%.0f,%.0f)" % (latched, ep[0], ep[1]))

    # 把 a1 从 π/2 拖到 4.0 rad（≈229°，明确超过 180°）。小步走，让 arcSetAngle 逐帧累积。
    drag_arc_endpoint(pg, 1, math.pi / 2, 4.0)
    pg.mouse.up(); pg.wait_for_timeout(140)
    st2 = pg.evaluate(JS_SWEEP)
    chk("52c) 扫过角可以超过 180°（拖到 ~229°）",
        abs(st2['sw'] - 4.0) < 0.12, "sweep=%.3f rad (%.1f°), want 4.000" % (st2['sw'], math.degrees(st2['sw'])))
    chk("52d) 超过 180° 后没有「跳回原点变一小截」",
        st2['n'] > 40, "pts=%d (90° 时 %d；180° 时约 36) — 40 段以上才说明是长弧不是残弧"
        % (st2['n'], base['n']))
    diag1 = math.hypot(st2['hw'] * 2, st2['hh'] * 2)
    chk("52e) 弧的包围盒随扫过角变大（不是原地缩成小截）",
        diag1 > diag0 * 1.25, "bbox 对角 %.0f -> %.0f" % (diag0, diag1))

    drag_arc_endpoint(pg, 1, 4.0, 0.5)
    pg.mouse.up(); pg.wait_for_timeout(140)
    st4 = pg.evaluate(JS_SWEEP)
    chk("52f) 反向拖回 0.5 rad（跨 180° 连续收缩，无跳变）",
        abs(st4['sw'] - 0.5) < 0.06, "sweep=%.3f rad" % st4['sw'])

    drag_arc_endpoint(pg, 1, 0.5, -0.9)
    pg.mouse.up(); pg.wait_for_timeout(140)
    st6 = pg.evaluate(JS_SWEEP)
    chk("52g) 扫过角下限钳制 MIN=0.15（拖成负角也不会翻转/消失）",
        abs(st6['sw'] - 0.15) < 1e-6 and st6['n'] == 21, "sweep=%.4f pts=%d" % (st6['sw'], st6['n']))

    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(80)

    # ================================================================ #51 拖手柄期间整条弧固定
    # 注意：判据必须用**可见几何**（bndPts 的世界包围盒），不能用 B.x/B.y。
    # buildMatterBody 会把 B 的原点重定到新复合体的质心（并同步补偿 B.pts/B.ell，所以画面
    # 一像素都不动）——重建一次 B.y 就会跳几十像素，那是内部坐标，不是弧在动。
    JS_BBOX = """
    ()=>{var B=window.__ARC,wp=bndPts(B),xs=[],ys=[];
         for(var i=0;i<wp.length;i++){xs.push(wp[i][0]);ys.push(wp[i][1]);}
         return {x0:Math.min.apply(null,xs),x1:Math.max.apply(null,xs),
                 y0:Math.min.apply(null,ys),y1:Math.max.apply(null,ys),
                 static:!!(B.mb&&B.mb.isStatic),lock:!!B.editLock,sw:B.ell.a1-B.ell.a0};}
    """
    pg.evaluate(JS_MKARC, {"cx": 700, "cy": 260, "rx": 190, "ry": 130, "a0": math.pi, "a1": math.pi * 1.5})
    pg.wait_for_timeout(150)
    pg.evaluate("()=>{window.__ARC.fixed=false;}")     # 没被右键固定过，本来就该是动态体
    c0 = pg.evaluate(JS_BBOX)
    chk("51a) 初始：弧是动态体（没固定过）", c0['static'] is False, "static=%s" % c0['static'])

    ep, latched = hover_endpoint(pg, 1)
    chk("51b) 悬浮端点就绪", latched, "latch=%s" % latched)

    pg.mouse.move(ep[0], ep[1]); pg.mouse.down()
    hold_pt = pg.evaluate(JS_PT, math.pi + 0.6)
    pg.mouse.move(hold_pt[0], hold_pt[1]); pg.wait_for_timeout(150)
    held0 = pg.evaluate(JS_BBOX)
    chk("51c) 按住端点期间：editLock=true 且 Matter 体被置为 static",
        held0['lock'] and held0['static'], "lock=%s static=%s" % (held0['lock'], held0['static']))
    chk("51d) 拖拽中扫过角确实跟着变了（手柄真的在起作用）",
        abs(held0['sw'] - 0.6) < 0.06, "sweep=%.3f (want 0.600)" % held0['sw'])

    pg.evaluate("()=>{GRAV=window.__G;}")
    pg.wait_for_timeout(800)
    held1 = pg.evaluate(JS_BBOX)
    dvis = max(abs(held1['x0'] - held0['x0']), abs(held1['x1'] - held0['x1']),
               abs(held1['y0'] - held0['y0']), abs(held1['y1'] - held0['y1']))
    chk("51e) 按住不放 + 打开重力 0.8s：可见弧纹丝不动（证明是 editLock 在托着它）",
        dvis < 1.5, "可见包围盒最大漂移=%.2fpx  y0: %.2f -> %.2f" % (dvis, held0['y0'], held1['y0']))

    pg.mouse.up(); pg.wait_for_timeout(160)
    rel = pg.evaluate(JS_BBOX)
    chk("51f) 松开后：editLock=false、static=false",
        (not rel['lock']) and (not rel['static']), "lock=%s static=%s" % (rel['lock'], rel['static']))
    pg.wait_for_timeout(700)
    after = pg.evaluate(JS_BBOX)
    chk("51g) 松开后弧恢复自由落体（证明固定确实被解除了）",
        after['y0'] - rel['y0'] > 10,
        "可见 y0: %.2f -> %.2f (Δ=%.2f)" % (rel['y0'], after['y0'], after['y0'] - rel['y0']))

    pg.evaluate("()=>{GRAV=window.__G;}"); pg.wait_for_timeout(60)
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(80)

    # ================================================================ #56 符号面板新增 k / x
    dock = pg.evaluate("""()=>{
      var out=[];
      for(var i=0;i<panel.children.length;i++){
        var e=panel.children[i];
        if(e.classList&&e.classList.contains('char'))out.push(e.textContent);
      }
      return out;
    }""")
    chk("56a) 符号面板出现 k", 'k' in dock, "panel=%s" % (dock,))
    chk("56b) 符号面板出现 x", 'x' in dock, "panel=%s" % (dock,))
    chk("56c) k/x 在 DOCK_ORDER 里（有固定格位，不会被黑洞吃掉后重排）",
        pg.evaluate("()=>DOCK_ORDER['k']!=null && DOCK_ORDER['x']!=null"),
        "k=%s x=%s" % (pg.evaluate("()=>DOCK_ORDER['k']"), pg.evaluate("()=>DOCK_ORDER['x']")))
    chk("56d) k/x 进了黑洞可吃字符表 BH_CHARS",
        pg.evaluate("()=>BH_CHARS.indexOf('k')>=0 && BH_CHARS.indexOf('x')>=0"),
        "BH_CHARS=%s" % (pg.evaluate("()=>BH_CHARS.join('')"),))

    # ================================================================ #57 vt -> 线条 / kx -> 弹簧
    # ---- vt：两个方向都要成杆（用户报的「不是线条，而是 x」）----
    for first, second in (("v", "t"), ("t", "v")):
        pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(250)
        drag_letter(pg, first, 560, 380)
        drop_on_free(pg, second, first)
        rods = pg.evaluate("()=>bodies.filter(function(b){return b.kind==='T';}).length")
        left = pg.evaluate("()=>freeL.map(function(d){return d.ch;})")
        chk("57-vt) 先 %s 后 %s -> 一根线条（杆），不是两个字母叠着" % (first, second),
            rods == 1 and left == [], "rods=%d 残留自由字母=%s" % (rods, left))

    # ---- kx -> 弹簧 ----
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(250)
    drag_letter(pg, 'k', 560, 380)
    drop_on_free(pg, 'x', 'k')
    sp0 = pg.evaluate("""()=>{var B=null;for(var i=0;i<bodies.length;i++)if(bodies[i].kind==='S'){B=bodies[i];break;}
      if(!B)return null;return {len:B.len,cur:+B.cur.toFixed(2),ks:B.ks,
        e0:[Math.round(B.e0.x),Math.round(B.e0.y)],e1:[Math.round(B.e1.x),Math.round(B.e1.y)],
        anc:[!!B.anc[0],!!B.anc[1]],free:freeL.length};}""")
    chk("57-kx) k 与 x 拼成一根弹簧（kind 'S'）",
        sp0 is not None and sp0['free'] == 0, "%s" % (sp0,))
    chk("57-kx2) 新弹簧是「原长」状态、两端都还没接上东西",
        sp0 is not None and abs(sp0['cur'] - sp0['len']) < 0.5 and sp0['anc'] == [False, False],
        "len=%s cur=%s anc=%s" % (sp0['len'], sp0['cur'], sp0['anc']) if sp0 else "no spring")

    # ---- 规格① 没接上物体时自身固定（轻质无重力），只有鼠标能拖 ----
    pg.evaluate("()=>{window.__SP=bodies.filter(function(b){return b.kind==='S';})[0];}")
    y0 = pg.evaluate("()=>window.__SP.y")
    pg.wait_for_timeout(900)
    y1 = pg.evaluate("()=>window.__SP.y")
    chk("57-1) 没接上物体时弹簧自身固定不下落（轻质、无重力）",
        abs(y1 - y0) < 1.0, "y: %.2f -> %.2f" % (y0, y1))

    mid = pg.evaluate("()=>[window.__SP.x,window.__SP.y]")
    pg.mouse.move(mid[0], mid[1]); pg.mouse.down()
    pg.mouse.move(mid[0] + 90, mid[1] - 70, steps=6); pg.wait_for_timeout(80); pg.mouse.up()
    pg.wait_for_timeout(150)
    moved = pg.evaluate("()=>[window.__SP.x,window.__SP.y]")
    chk("57-2) 鼠标可以拖动弹簧本体",
        abs(moved[0] - (mid[0] + 90)) < 8 and abs(moved[1] - (mid[1] - 70)) < 8,
        "(%.0f,%.0f) -> (%.0f,%.0f)，期望 (%.0f,%.0f)"
        % (mid[0], mid[1], moved[0], moved[1], mid[0] + 90, mid[1] - 70))

    # ---- 规格②③④ 端点锚定 / 随宿主运动 / 弹力 / 整体拖动 / 铁砧不可拖 ----
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(250)
    pg.evaluate("""()=>{
      // 关掉重力：把这一节变成纯粹的「弹力」实验台。否则宿主自己就在下落，弹力被重力掩盖。
      GRAV=0;
      // 一小段停在空中的横线当锚点（W + 固定态），只覆盖 x∈[200,340]，y=200
      var pts=[];for(var i=0;i<=7;i++)pts.push([200+i*20,200]);
      var W=mkBoundary(pts,{shape:'poly',closed:false});
      W.fixed=true;if(W.mb)Matter.Body.setStatic(W.mb,true);
      window.__WALL=W;
      // 弹簧在同一高度、横线右侧：e0 在横线上、e1 悬空
      window.__SP=makeSpring(300,200,500,200);
      // 动态宿主 = 一个画出来的小方块（W 图形），这才是用户说的「其他物体」的真实形态。
      // 旧版本用「字母刚体」当宿主是个陷阱：GD() 造出的字母**同时还在 freeL 里**，会被自由
      // 字母那段（积分 + 落地钳制）推着走，宿主自己就掉下去了（实测 0.6s 内 y 从 200 掉到
      // 6 贴地）。于是 cur 被竖直方向的位移撑大，看起来像「弹簧越拉越长、力是反的」，
      // 其实弹簧根本没参与。
      // 方块要挂在 e1 正下方而不是压在 e1 上：弹簧在 Matter 里有一根 8px 厚的静态镜像板，
      // 方块中心若落在 e1 就会和它重叠、被求解器弹开，57-4a「原地不动」直接失真。
      // 上边缘留 11px 空隙（板占 y∈[196,204]，方块从 y=215 起）刚好不接触。
      var sq=[[460,215],[540,215],[540,295],[460,295]];
      var H=mkBoundary(sq,{shape:'poly',closed:true});
      H.mass=1;window.__HOST=H;
      return 1;
    }""")
    pg.wait_for_timeout(150)
    e0 = pg.evaluate("()=>[window.__SP.e0.x,window.__SP.e0.y]")
    mid = pg.evaluate("()=>[window.__SP.x,window.__SP.y]")
    dxm, dym = 300 - e0[0], 200 - e0[1]
    pg.mouse.move(mid[0], mid[1]); pg.mouse.down()
    pg.mouse.move(mid[0] + dxm, mid[1] + dym, steps=6); pg.wait_for_timeout(80); pg.mouse.up()
    pg.wait_for_timeout(180)
    anc = pg.evaluate("""()=>{var S=window.__SP;return {anc:[!!S.anc[0],!!S.anc[1]],
      e0:[Math.round(S.e0.x),Math.round(S.e0.y)],e1:[Math.round(S.e1.x),Math.round(S.e1.y)]};}""")
    chk("57-3) 拖动后端点压到物体上 -> 该端被固定（拴住），另一端仍自由",
        anc['anc'][0] and not anc['anc'][1],
        "anc=%s（e0 落在横线上，e1 在横线右侧外面）e0=%s e1=%s" % (anc['anc'], anc['e0'], anc['e1']))

    # 把另一端也接到动态宿主身上（宿主先就位到 e1 处，让锚偏移 = 0），再把宿主沿轴拉开
    pg.evaluate("""()=>{
      var S=window.__SP,H=window.__HOST;
      // ★★2026-10-04 修（57-4a flaky 根因之二）：锚偏移 55 → 8.5。
      //   旧版把方块摆到 e1 下方 55px。力矩接进弹簧通道后，「力作用在 e1、方块质心在下方 55px」
      //   ⇒ 任何横向扰动都转成**绕锚点自转**（实测宿主转角 -635° / -654°，即疯狂打转）。
      //   自转必然带来横向位移 ⇒ 57-4a 要求的「原地不动」在该构型下**物理上不可能成立**
      //   —— 尺子在量一个不存在的静止态，改前也偶红。
      //   8.5px 的依据：弹簧的 Matter 静态镜像板厚 8px（springMirror 3782 行
      //   `Bodies.rectangle(B.x,B.y,max(8,B.cur),8)`）⇒ 板占 y∈[e1.y-4, e1.y+4]，
      //   方块上边缘取 e1.y+8.5 恰好留 4.5px 不接触；锚偏移小到 8.5px ⇒ 横向力几乎过质心。
      H.x=S.e1.x;H.y=S.e1.y+8.5;H.vx=0;H.vy=0;
      if(H.mb){Matter.Body.setPosition(H.mb,{x:H.x,y:H.y});
               Matter.Body.setVelocity(H.mb,{x:0,y:0});Matter.Sleeping.set(H.mb,false);}
      S.anc[1]={B:H};springAnchorOffset(S,1);
      springSyncEnds(S);
      window.__L0=S.len;
      // R60b：锚点的**本地偏移**要在拴住的这一刻记下来，供 57-4b 独立复算期望落点。
      // 旧断言写的是「e1.x == H.x」，那隐含「宿主只平移不旋转」—— 力矩接进弹簧通道之后
      // 不再成立（挂在上边缘的方块被横向拉开时本来就会摆）。正确的契约是
      // 「e1 == 宿主位姿 × 本地偏移」，即世界 = pos + R(th)·local。
      window.__ANC=[S.anc[1].ox,S.anc[1].oy];
      window.__E1A=[S.e1.x,S.e1.y];
      return 1;
    }""")
    pg.wait_for_timeout(120)
    # ---- 57-4a：等长（cur==L₀）时不应该有净力 ----
    # ★2026-10-04：判据**恢复原样**（固定毫秒 + 位移 <2px），只加一道**前提门**。
    #
    #   为什么不重造尺子（四次返工全失败，别再走一遍）：
    #     ① 锚偏移 55px 原版：方块挂 e1 下方 55px ⇒ 力矩通道让它**绕锚自转**
    #        （实测宿主转角 -635°/-654°）⇒ 自转必带位移 ⇒「原地不动」物理上不成立；
    #     ② 锚偏移 8.5px（贴 e1）：5 次全绿，但**变异体证伪**——给产品加寄生净力
    #        `f += 1.2`（_mut_r57/mut_parasitic.html）仍全绿 ⇒ 改前绿改后绿 = 尺子失效；
    #     ③ 改判「窗口内 max|F|」：读到 225~359 假红。根因 `f = keff*(dEff−L₀) + D·vrel`
    #        （index.html 4531）——阻尼项正比相对速度，弹簧摆动穿越 L₀ 的瞬间 vrel 极大，
    #        阻尼力被误当「原长净力」。中位数分离法也失败（阻尼项**不零均值**：
    #        产品中位 180.6 / 变异体 124.9）；
    #     ④ 加「静止」前提 + 位移静止判据 + 6s 静定：产品 max|F|=84~102、变异体 83~109
    #        —— **两区间重叠**，分辨不出（该夹具 cur 微摆从不归零，6s 仍超时）。
    #   ⇒ 该规格改由 **_tmp_r57_energy.py 独立验证**（干净重建夹具、GRAV=0、静置）：
    #     产品 **170 帧全程 x 恒 500.000、cur 恒 200.00**（极差 0.00px）⇒「原长无净力」成立。
    #
    #   ⇒ **2026-10-04 定案（用户拍板「改值得改的地方」）**：本块加一道**显式静定**，
    #     把这条规格从「恒 SKIP（等于没被覆盖）」变成「真的量到」。
    #     物理依据：净力 f = keff*(cur−L₀) + D·vrel（index.html 4531）⇒ 静定后 vrel→0
    #     ⇒ cur **必然**收敛到 L₀。所以只要真的等它停，前提必然成立，无需 SKIP 兜底。
    #     ★静定失败记 **FAIL 而非 SKIP**：夹具是标准构型（横线 + 弹簧 + 方块、GRAV=0），
    #       若 8s 内停不下来 ⇒ 阻尼异常（真缺陷）或夹具几何坏（仪器缺陷）——**两者都必须
    #       让人看见**，不能当「前提不成立」轻轻放过（否则「弹簧永不静止」这类真回归会被吞掉）。
    _t4a0 = time.time()
    _pre4a = None
    while time.time() - _t4a0 < 8.0:
        _pre4a = pg.evaluate("""()=>{var S=window.__SP,L0=window.__L0;
          window.__sq4=window.__sq4||[];
          window.__sq4.push([S.cur,S.x,S.y]);
          if(window.__sq4.length>10)window.__sq4.shift();
          var mc=0,mx=0;
          for(var i=1;i<window.__sq4.length;i++){
            mc=Math.max(mc,Math.abs(window.__sq4[i][0]-window.__sq4[0][0]));
            mx=Math.max(mx,Math.hypot(window.__sq4[i][1]-window.__sq4[0][1],
                                      window.__sq4[i][2]-window.__sq4[0][2]));}
          return {n:window.__sq4.length,mc:mc,mx:mx,cur:S.cur,L0:L0};}""")
        if (_pre4a["n"] >= 10 and abs(_pre4a["cur"] - _pre4a["L0"]) <= 1.0
                and _pre4a["mc"] < 0.6 and _pre4a["mx"] < 1.5):
            break
        pg.wait_for_timeout(50)
    _s4a_ms = int((time.time() - _t4a0) * 1000)
    _s4a_ok = bool(_pre4a and _pre4a["n"] >= 10
                   and abs(_pre4a["cur"] - _pre4a["L0"]) <= 1.0
                   and _pre4a["mc"] < 0.6 and _pre4a["mx"] < 1.5)
    pg.evaluate("()=>{window.__sq4=[];}")
    hold = pg.evaluate("()=>[window.__SP.cur,window.__HOST.x]")
    pg.wait_for_timeout(400)
    hold2 = pg.evaluate("()=>[window.__SP.cur,window.__HOST.x]")
    _L0v = pg.evaluate("()=>window.__L0")
    chk("57-4a) 两端都拴住且处于原长时，弹簧不产生净力（宿主原地不动）",
        _s4a_ok and abs(hold2[1] - hold[1]) < 2.0,
        "静定 %dms 后 cur=%.2f（L₀=%.1f），宿主 x: %.1f -> %.1f（位移 %.2fpx，判据 <2.0）"
        % (_s4a_ms, hold2[0], _L0v, hold[1], hold2[1], abs(hold2[1] - hold[1]))
        if _s4a_ok else
        "★静定失败（8s 未收敛）：cur=%.2f（L₀=%.1f）、10 帧内 Δcur=%.2f / 中心漂移 %.2fpx"
        " —— 弹簧停不下来，查阻尼或夹具几何（**不是**前提不成立）"
        % (_pre4a["cur"] if _pre4a else -1, _pre4a["L0"] if _pre4a else -1,
           _pre4a["mc"] if _pre4a else -1, _pre4a["mx"] if _pre4a else -1))

    JS_SAMPLE = """
    (ms)=>{ window.__trace=[]; var t0=performance.now();
      (function tk(){ var S=window.__SP,H=window.__HOST;
        window.__trace.push([+S.cur.toFixed(2),+H.x.toFixed(2),+S.e0.x.toFixed(2),+S.e1.x.toFixed(2),
                             +(H.th||0).toFixed(4),+S.e1.y.toFixed(2),+H.y.toFixed(2)]);
        if(performance.now()-t0<ms)requestAnimationFrame(tk); })();
      return 1; }
    """
    # 把宿主沿轴拉远 180px：弹簧伸长，弹力把宿主拽回来
    # （搬完位置立刻 springSyncEnds，否则 rAF 采样的第一帧读到的还是搬动前的 cur ——
    #   上一轮就是栽在这：tr2[0][0]=200 = L₀，判据「首次就伸长」直接判红）
    pull = pg.evaluate("""()=>{var H=window.__HOST,S=window.__SP;
      H.x=S.e1.x+180;H.vx=0;H.vy=0;
      if(H.mb){Matter.Body.setPosition(H.mb,{x:H.x,y:H.y});
               Matter.Body.setVelocity(H.mb,{x:0,y:0});Matter.Sleeping.set(H.mb,false);}
      springSyncEnds(S);
      return H.x;}""")
    pg.evaluate(JS_SAMPLE, 420)
    pg.wait_for_timeout(520)
    tr2 = pg.evaluate("()=>window.__trace")
    L0 = pg.evaluate("()=>window.__L0")
    an = pg.evaluate("()=>window.__ANC")
    e1a = pg.evaluate("()=>window.__E1A")
    # 独立复算期望落点：world = pos + R(th)·local（R(th)=[[c,-s],[s,c]]）
    def anc_err(row):
        c, s = math.cos(row[4]), math.sin(row[4])
        ex = row[1] + an[0] * c - an[1] * s
        ey = row[6] + an[0] * s + an[1] * c
        return max(abs(row[3] - ex), abs(row[5] - ey))
    err = max(anc_err(t) for t in tr2) if (tr2 and an) else 1e9
    span = (max(t[3] for t in tr2) - min(t[3] for t in tr2)) if tr2 else 0
    chk("57-4b) 端点拴住后弹簧随宿主运动（e0 钉在横线上不动，e1 跟着宿主位姿走）",
        len(tr2) > 3 and abs(tr2[-1][2] - 300) < 1.5 and err < 1.5 and span > 100,
        "e0 恒定 %.2f（横线上）；e1 全程跟踪独立复算 pos+R(th)·local，最大误差 %.2fpx；"
        "e1.x 扫过 %.1fpx（宿主转角 %+.1f°）"
        % (tr2[-1][2] if tr2 else 0, err, span, (tr2[-1][4] * 57.2958) if tr2 else 0)
        if tr2 else "no trace")
    chk("57-5) 宿主被拉开 -> 弹簧伸长（cur > L₀），弹力把宿主往回拽",
        len(tr2) > 3 and tr2[0][0] > L0 + 40 and tr2[-1][1] < tr2[0][1] - 20,
        "cur 首次=%.1f > L₀=%.0f；宿主 x: %.1f -> %.1f（被弹力拉回）"
        % (tr2[0][0], L0, tr2[0][1], tr2[-1][1]) if tr2 else "no trace")
    chk("57-6) 弹力做功后形变量回落（cur 朝 L₀ 收敛）",
        len(tr2) > 3 and tr2[-1][0] < tr2[0][0] - 20,
        "cur: %.1f -> %.1f (L₀=%.0f)" % (tr2[0][0], tr2[-1][0], L0) if tr2 else "no trace")

    # 规格④ 拖动已固定的弹簧 = 一起拖动整个整体
    # 复位到真静定起点（位置 + 姿态 + 速度一起摆正），再等它安定。
    # 为什么必须连姿态一起摆、为什么不能用固定毫秒 —— 见 reset_spring_fixture / settle_spring。
    reset_spring_fixture(pg)
    # 把安定判据带进 57-7 的诊断串：万一以后又出现「抓空」，一眼就能看出当时弹簧是否已经站住，
    # 不用再去加打印重跑（定位「0 次平移调用」就为此多跑了一轮）。不作为通过条件 ——
    # 纯粹是让失败信息自带现场。
    # ★★2026-10-04：调用参数改严（need 6→12、tol 8.0→6.0、新增 cur_tol=3.0）。
    #   依据是失败现场的原话：「抓取前弹簧**已站住**（6 帧内中心漂移 7.75px，判据 <8.0px）」——
    #   **7.75 贴着 8.0 就退出了**，那不是稳态而是摆动的转折点（推导见 settle_spring 的 docstring）。
    #   timeout 4.0→6.0：need=12 要凑够 200ms 窗，原 4s 有时不够（超时会如实报出，不假装站住）。
    #   ★cur_tol 最终**不启用**（函数仍支持它）：改完累计连跑 9 次，实测 Δcur =
    #     1.10 / 1.23 / 1.29 / 1.33 / 1.35 / 1.47 / 1.77 / 2.15 / **2.62** —— 波动达 2.4 倍，
    #     任何紧阈值都会贴边（取 1.5 那次贴 1.47、取 3.0 那次贴 2.62），而贴边就会偶尔白等满 6s。
    #     它本想抓「宿主在自转」（中心不动但长度变），但实测 `cur` 的**稳态微摆**本身就有
    #     1~2.6px（与中心微摆同量级）⇒ 紧阈值区分不了「稳态」与「自转」。
    #     ⇒ 主防线回到 **need=12（窗口 200ms）**：它才是把中心漂移从 7.75px 压到 0.62~1.31px
    #       的那一刀（对照：旧 need=6 时 7.75px 正贴着 8.0px 门槛退出）。
    _st = settle_spring(pg, timeout=6.0, need=12, tol=6.0)
    # ---- R71b 改造：57-7 原本是「固定 hold 50ms 后，量宿主的绝对位移是否 ≈(60,40)」。
    # 高负载下 16 次里挂 6 次（宿主位移 (38,28) 或 (28,68)）。根因不是产品：弹簧的 e0 锚在
    # **静定铁砧**上，springMoveRig 故意不移动静定端的端点（57-8 就是守这个），于是每拖一步
    # 弹簧被拉长一点 -> 弹力把宿主往回拽 + 绕挂点摆动。这个瞬态的大小只取决于「这几帧里物理
    # 跑了几步」，也就是墙钟时间 —— 量成绝对位移就注定与负载耦合。
    # 改法：把判据钉在**同步时刻**。包装 springMoveRig，在它返回的那一行（还没进任何物理帧）
    # 记下本次 (dx,dy) 与宿主的实际位移。规格④要的「整体一起走」这条刚性耦合在这一刻精确
    # 成立，与负载无关；弹力造成的摆动发生在之后的物理帧里，本来就不该算进这个判据。
    pg.evaluate("""()=>{
      window.__rig=[];window.__rigDX=0;window.__rigDY=0;window.__rigErr=0;
      if(window.__rigWrap)return 1;
      window.__rigWrap=1;
      var _orig=window.springMoveRig;
      window.springMoveRig=function(B,dx,dy){
        var H=window.__HOST,hx0=H?H.x:0,hy0=H?H.y:0;
        _orig(B,dx,dy);
        if(H){
          var ddx=H.x-hx0,ddy=H.y-hy0;
          window.__rig.push([+dx.toFixed(3),+dy.toFixed(3),+ddx.toFixed(3),+ddy.toFixed(3)]);
          var e=Math.max(Math.abs(ddx-dx),Math.abs(ddy-dy));
          if(e>window.__rigErr)window.__rigErr=e;
        }
        window.__rigDX+=dx;window.__rigDY+=dy;
      };
      return 1;}""")
    before = pg.evaluate("()=>[window.__SP.x,window.__SP.y,window.__HOST.x,window.__HOST.y,window.__WALL.x,window.__WALL.y]")
    mid = pg.evaluate("()=>[window.__SP.x,window.__SP.y]")
    pg.mouse.move(mid[0], mid[1]); pg.mouse.down()
    pg.mouse.move(mid[0] + 60, mid[1] + 40, steps=6)
    # ★R106 判据重写（尺子过期，不是放松阈值）：
    #   旧判据「累计 (dx,dy) == 指针位移 (60,40)」在 R106-2 之后失效 —— 子步投影**每个子步**
    #   都调一次 springMoveRig（实测 734 次），多出来的量正是**停顿期补偿掉的重力下沉**，
    #   也就是规格④真正想要的那件事。旧的轮询因此永远等不到条件、跑满 3s。
    #   ★更根本的问题：这条判据量的是「函数被调了几次 / 传进去多少」（内部量），不是产物
    #   （MEMORY §2：尺子量「产物」不量「函数被调」）。
    #   新判据（两条都量产物）：
    #     ① 每次调用时宿主的位移 == (dx,dy)（规格④「刚性同步平移」，与负载无关 —— 原判据保留）
    #     ② ★指针**停住不动** 300ms 后，「被抓住的那一点」仍在指针下（漂移 ≤3px）——
    #        这正是 R106-2 的判词：改前整体会一路沉下去（实测 199px 级）。
    #        用「相对指针」而不是「宿主绝对位移」：宿主的绝对位移里混着弹簧的弹力摆动
    #        （R71b 那条注释说的就是它），那部分本来就不该算进这条判据。
    rig = pg.evaluate("()=>({n:__rig.length,dx:__rigDX,dy:__rigDY,err:__rigErr})")
    pg.wait_for_timeout(300)
    hold = pg.evaluate("""()=>{
      var S=window.__SP,g=(typeof grab!=='undefined')?grab:null;
      if(!S||!g)return [-1,0,0,0,0];
      var th=S.th||0,c=Math.cos(th),s=Math.sin(th);
      var glx=(g.glx!=null)?g.glx:(g.gx||0),gly=(g.gly!=null)?g.gly:(g.gy||0);
      var wx=S.x+glx*c-gly*s,wy=S.y+glx*s+gly*c;
      return [+Math.hypot(wx-pointer.x,wy-pointer.y).toFixed(3),+wx.toFixed(2),+wy.toFixed(2),
              +pointer.x.toFixed(2),+pointer.y.toFixed(2)];}""")
    after = pg.evaluate("()=>[window.__SP.x,window.__SP.y,window.__HOST.x,window.__HOST.y,window.__WALL.x,window.__WALL.y]")
    pg.mouse.up()
    pg.wait_for_timeout(150)
    dH = (after[2] - before[2], after[3] - before[3])
    chk("57-7) 拖动已固定的弹簧 -> 整个装配体一起走（宿主与弹簧刚性同步平移 + 握着不动不许沉）",
        rig is not None and rig["n"] > 0 and rig["err"] < 0.01 and hold[0] >= 0 and hold[0] <= 3.0,
        "%d 次平移调用；每次调用的宿主位移与 (dx,dy) 最大偏差 %.4fpx；"
        "★停顿 300ms 后被抓材料点相对指针的漂移 %.3fpx（判据 ≤3.0；材料点 (%s,%s) 指针 (%s,%s)）；"
        "抓取前弹簧%s（耗时 %dms，%d 帧内中心漂移 %.2fpx，判据 <%.1fpx；信息 Δcur %.2fpx）"
        "（信息：累计 (dx,dy)=(%.1f,%.1f)，宿主绝对位移 (%.1f,%.1f)，含弹力摆动，不作判据）"
        % (rig["n"] if rig else -1, rig["err"] if rig else -1,
           hold[0], hold[1], hold[2], hold[3], hold[4],
           "已站住" if _st["settled"] else "**超时未站住**",
           _st["ms"], _st["need"], _st["mx"], _st["tol"], _st.get("mc", -1),
           rig["dx"] if rig else 0, rig["dy"] if rig else 0, dH[0], dH[1]))
    chk("57-8) 拴在边界（铁砧）上的一端拖不动、边界自身也不被拖走",
        abs(after[4] - before[4]) < 0.5 and abs(after[5] - before[5]) < 0.5,
        "边界 %s -> %s" % (before[4:], after[4:]))

    # 规格⑥ 双击整体 -> 解散回 k / x
    # 双击的第二下必须落在弹簧上（抓取容差 SPR_GRAB 只有 16px），所以先用同一套复位把它按到
    # 静定态：上一段刚拖动完，弹簧带着形变、宿主带着转角，弹力会让它一直往回缩 / 甩。
    # R69 那版在这里写死等 600ms（前身是 300ms，实测 5 次里 1 次失败）—— 那是同一个根因的
    # 创可贴：漂移什么时候停取决于负载，等固定毫秒只是把窗口挪过去。改成等真安定。
    reset_spring_fixture(pg)
    settle_spring(pg)
    # ⚠ 2026-09-18（R96b 期间 core 偶发一次 FLAKY：`{'sp': 1, 'k': 0, 'x': 0}`；单跑 3/3 绿，
    #   之后 12 次 4 路并发也全绿 —— 至今只见过那 1 次）：**双击本身是一次墙钟手势**，产品侧要
    #   同时满足三条（见 index.html 的 pointerup / dblState 分支）：
    #       dblState.body === 弹簧(同一个体)  &&  |指针 − 上次落点| < 14px  &&  两次 up 相差 < 500ms
    #   只断言「结果没解散」是把两种完全不同的东西混在一个红里：**产品没解散** vs **这两下没送达**。
    #   已排除的假说（`_diag_r96c_dblgap.py` 实测，别再走一遍）：**不是**「夹具在两次点击之间插的
    #   那一次 evaluate 把页面侧间隔撑过 500ms」—— 3 路负载下页面侧 up→up 只有 149~168ms，
    #   夹不夹那次往返都一样。
    #   ⇒ 改法（只改测试，判据本身一个字没松）：
    #     · 每次点击前**重取活坐标**（弹簧可能在残余微摆里挪了位置）；
    #     · 把「这一对到底送到位没有」用**产品自己的口径**量出来（`dblState.body` 是不是它、
    #       `pointer` 到弹簧线段的距离有没有超出 SPR_GRAB、页面侧间隔够不够小）；
    #     · **送不到位 ⇒ 再点一次**（人遇到双击不生效也是再双击一次）；
    #       **送到位了却没解散 ⇒ 立刻停手并报红**（那才是真产品问题，再点多少次都是掩盖）。
    #     于是 FLAKY 与真回归被分开：只有后者会红。
    DIS = """()=>({sp:bodies.filter(function(b){return b.kind==='S';}).length,
      k:freeL.filter(function(d){return d.ch==='k';}).length,
      x:freeL.filter(function(d){return d.ch==='x';}).length})"""
    # 产品口径的两条读数：这一下落在弹簧上了吗 / 离弹簧线段多远（抓取带 SPR_GRAB=16px）
    HIT = """()=>{var S=window.__SP;
      return {same:(dblState.body===S),
              miss:segPointDist(S.e0.x,S.e0.y,S.e1.x,S.e1.y,pointer.x,pointer.y)};}"""
    GAP = "()=>({gap:performance.now()-dblState.t,same:(dblState.body===window.__SP)})"

    dis = pg.evaluate(DIS)
    clicks = 0
    notes = []
    for attempt in range(3):
        live = pg.evaluate("()=>[window.__SP.x,window.__SP.y]")
        pg.mouse.move(live[0], live[1]); pg.mouse.down(); pg.mouse.up()
        clicks += 1
        h1 = pg.evaluate(HIT)
        pg.wait_for_timeout(130)
        g2 = pg.evaluate(GAP)                       # 第二下「按下去之前」的页面侧间隔
        live = pg.evaluate("()=>[window.__SP.x,window.__SP.y]")
        pg.mouse.move(live[0], live[1]); pg.mouse.down(); pg.mouse.up()
        clicks += 1
        pg.wait_for_timeout(320)
        dis = pg.evaluate(DIS)
        delivered = (h1["same"] and h1["miss"] < 16.0 and g2["same"] and g2["gap"] < 450)
        notes.append("试%d{same1=%s miss1=%.2fpx gap=%.0fms same2=%s}=%s"
                     % (attempt + 1, h1["same"], h1["miss"], g2["gap"], g2["same"],
                        "送到位" if delivered else "没送到位"))
        if dis["sp"] == 0:
            break                                   # 解散了，收工
        if delivered:
            break                                   # 送到位却没解散 = 产品问题，不回退不重试
    chk("57-9) 双击整体 -> 解散，弹簧消失、k 和 x 各自回到画布上",
        dis['sp'] == 0 and dis['k'] == 1 and dis['x'] == 1,
        "%s | 点击 %d 次 | %s" % (dis, clicks, "  ".join(notes)))

    print("PAGEERRORS:", errs)
    print("R57  统计: pass=%d fail=%d skip=%d" % (ok, fail, skip))
    if skip:
        print("  注意：有 %d 条因**前提不成立**记 SKIP（不是产品红，但也没被覆盖）" % skip)
    print("R57_ALL_OK:", fail == 0)
    br.close()
