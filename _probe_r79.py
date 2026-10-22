# -*- coding: utf-8 -*-
"""R79 专属探针：一次浏览器会话覆盖本轮全部产品需求条目。

  A  物体参数面板里的数字框不再画原生 spinner（用户：把鼠标悬浮时出现的上下按键删了）
  B  真圆 vs 多边形的**解析**碰撞通道（Task #135）：法线恒径向 / 穿透深度精确 / 与独立口径逐例一致

用户原话（逐条）：
 ① 「对了，把那个每个物体里面的参数调节的框里面的那个上下按键给删了，就是里面鼠标悬浮时
     会出现的那上下按键」
 ② 「然后开始 Task #135」（= 把 R76-D 只压到 1/5 的 48 边形离散误差用解析通道清零）

运行：D:/python3.12.1/python.exe _probe_r79.py [index.html]
判别力：指向 backups/index_20260916_R79_pre.html 应 FAIL（容错写法不抛异常）。

组 A 的判据设计（**为什么用「计算样式 + 规则存在」而不是截图**）：
  那个上下箭头不是我们的 DOM 元素 —— 它是 Chromium 给 `input[type=number]` 画的 **UA 内部
  （shadow）控件**，页面上取不到节点、`elementFromPoint` 也只会返回 input 本身，截图还得
  先制造 hover 再逐像素比，判据脆且说不出根因。能查的、也是唯一决定「画不画」的东西就是
  `appearance` 计算值：`none`/`textfield` ⇒ 浏览器不开绘制通道。
  A1/A2 查两个真实输入框的 computed `appearance`，A3 再查样式表里那条规则**确实存在**
  （防止「碰巧被别的规则关了」这种假通过），三条合起来才是「机制上关掉了」。
  A4 是反向守卫：**不许用「把 type 改成 text」这种省事改法** —— 那会顺手丢掉数字键盘、
  非法字符拦截与 stepUp/stepDown，是拿功能换外观。

组 B 的判据设计（**独立口径，不抄产品实现**）：
  B1 不给产品当裁判的镜子，而是自己写一遍「圆心到多边形边界最近点」的**解析 oracle**（Python），
     拿产品在**随机构型**上产出的 (depth, normal, 接触点) 逐例比对。判据落在三个**推导量**上：
     depth ≡ R − d、normal ≡ ±(圆心−最近点)/d、接触点 ≡ 最近点。全是恒等式，不是标定值。
  B2 力臂 |cross(r, n)| 在**接触生成那一刻**量（不是采样时量 —— 采样发生在 postSolvePosition
     之后，位置已被位置修正动过，实测会平白多出 0.57px 的假力臂）。解析通道下它恒为 0。
  B3 是 oracle 的**自检**：同一次会话里把 CIRCLE_ANALYTIC 关掉，同一个 oracle 必须**报错**
     （48 边形的法线偏径向最多 3.75°、depth 偏 0.048px）。不通过就说明 B1 在量空气。
  B4 端到端：**真实模拟**里逐次接触量力臂。判据是「每一条圆接触的 |cross(r,n)| 恒为 0」——
     它由构型决定、与时间/相位无关，不会因为换了条通道就自动变好看（48 边形下实测可达
     3.47px，比理论上限 1.46 还大）。B4c 是同会话负对照：关掉通道后同一个夹具的力臂必须
     立刻回到 48 边形量级。**刻意不用**「12s 后球陷进槽壁多深」当判据 —— 那个凹槽夹具在
     μ=0（⇒ pair 弹性 = 1）下是**混沌**的：同一份 48 边形基线两次会话给出 −0.377px 与
     −21.066px，拿它当阈值就是把判据钉在噪声上（R78 的教训）。它只在 B4 里当观测打印。

为什么 B1 那一档非要留「圆心在多边形内部」：初版产品代码把这一情形**退回 SAT**，B4b 当场
抓到凹槽夹具 92 条接触里有 2 条落在该分支、力臂 3.47px（= 最坏情形把 48 边形请回来）。
现在产品在这一档走凸多边形标准 MTV（方向 = 圆心→最近点，推出量 = d + R），oracle 也按同一
推导判（`exp_depth = d + R`）。没有这一档就测不到它 —— 而它偏偏是最需要正确法线的时刻。
"""
import os
import sys
import math
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900
OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


# 计算样式的三个口径都取 —— 各浏览器（与各版本）认的名字不一样：
#   · Chromium 认 `appearance`（标准名）与 `-webkit-appearance`（别名）
#   · Firefox 认 `-moz-appearance`
# 只要**任一**为 none/textfield 就算 spinner 被关掉。
APPEAR = """(el)=>{
  var cs=getComputedStyle(el);
  return {std:cs.getPropertyValue('appearance')||cs.appearance||'',
          wk:cs.getPropertyValue('-webkit-appearance')||'',
          moz:cs.getPropertyValue('-moz-appearance')||'',
          type:el.type,
          cls:el.className};
}"""

# 样式表里有没有「显式把 spinner 关掉」的规则。不看具体行号/格式，只认
# 「选择器命中 spin-button 且声明里有 appearance:none」这一件事。
RULE = """()=>{
  var hits=[];
  for(var i=0;i<document.styleSheets.length;i++){
    var rs;try{rs=document.styleSheets[i].cssRules;}catch(e){continue;}
    for(var j=0;j<rs.length;j++){
      var r=rs[j];
      if(r.selectorText&&/spin-button/i.test(r.selectorText)&&/appearance\\s*:\\s*none/i.test(r.cssText))
        hits.push(r.selectorText.replace(/\\s+/g,' '));
    }
  }
  return hits;
}"""

# ---------------------------------------------------------------- 组 B：构型生成
# 在页面里造「随机凸多边形 + 一个圆」并直接问解析通道；返回多边形**实际**顶点（被
# BND_INK 膨胀后的），Python 侧自己算 oracle —— 不拿产品内部的任何中间量当输入。
CASE_JS = r"""(cfg)=>{
  var s=cfg.seed;
  function rnd(){s=(s*1103515245+12345)&0x7fffffff;return s/0x7fffffff;}
  clearAll();
  var cxx=700, cyy=430, N=cfg.n, pts=[], i;
  for(i=0;i<N;i++){
    var a=i/N*6.2832+(rnd()-0.5)*0.5, rr=cfg.pr*(0.55+rnd()*0.9);
    pts.push([cxx+Math.cos(a)*rr, cyy+Math.sin(a)*rr]);
  }
  var B=mkBoundary(pts,{shape:'poly',closed:true});
  if(!B||!B.mb)return {err:'poly'};
  B.fixed=true; Matter.Body.setStatic(B.mb,true);
  var mv=B.mb.vertices, R=cfg.or, k=Math.floor(rnd()*mv.length), q=mv[k], i, px, py;
  if(cfg.mode===1){
    // 圆心在**内部**：取顶点的随机凸组合 ⇒ 对凸多边形必落在严格内部。
    // 这一档覆盖的是「已经很深的互穿」——产品在这里也走解析 MTV（走满到最近面 + R），
    // 不退回 SAT；没有这一档就测不到它。
    var ws=0,wx=0,wy=0;
    for(i=0;i<mv.length;i++){var wt=0.15+rnd();ws+=wt;wx+=mv[i].x*wt;wy+=mv[i].y*wt;}
    px=wx/ws; py=wy/ws;
  }else{
    var dx=q.x-cxx, dy=q.y-cyy, dl=Math.hypot(dx,dy)||1;
    var off=cfg.orr*(0.10+rnd()*1.7);          // 沿「质心->该顶点」方向往外挪
    px=q.x+dx/dl*off; py=q.y+dy/dl*off;
  }
  var cp=[]; for(i=0;i<24;i++){var aa=i/24*6.2832;cp.push([px+Math.cos(aa)*R,py+Math.sin(aa)*R]);}
  var ball=mkBoundary(cp,{shape:'circle',rad:R,closed:true});
  if(!ball||!ball.mb)return {err:'ball'};
  Matter.Sleeping.set(ball.mb,false);
  Matter.Body.setPosition(ball.mb,{x:px,y:py});   // R77：第三参必须省略
  Matter.Body.setAngle(ball.mb,0);
  var col=Matter.Collision.collides(ball.mb,B.mb,null);
  // ⚠ 容错：`_circleR` 是本轮新增字段，往旧基线上跑时不存在 —— 直接读会得到 undefined，
  //   再传回 Python 参与比较就成了 `float < None` 抛异常，判别力验证会**跑不完**而不是判 FAIL。
  //   这里退回 B.rad + BND_INK（旧版也成立的口径）。同理 CIRCLE_ANALYTIC。
  var Rc=(ball.mb._circleR>0)?ball.mb._circleR:(ball.rad+BND_INK);
  var out={poly:[],R:Rc,cx:ball.mb.position.x,cy:ball.mb.position.y,
           ink:BND_INK,ana:(typeof CIRCLE_ANALYTIC!=='undefined')?CIRCLE_ANALYTIC:false,
           cIsB:ball.mb.id>B.mb.id,
           col:col?{depth:col.depth,nx:col.normal.x,ny:col.normal.y,
                    cX:!!col._circleX,cnt:col.supportCount,
                    hasS:!!(col.supports&&col.supports[0]),
                    supS0:!!(col.supports&&col.supports[0]&&col.supports[1]&&col.supports[0]===col.supports[1]),
                    qx:col.supports&&col.supports[0]?col.supports[0].x:null,
                    qy:col.supports&&col.supports[0]?col.supports[0].y:null}:null};
  for(i=0;i<mv.length;i++)out.poly.push([mv[i].x,mv[i].y]);
  return out;
}"""


def oracle(poly, cx, cy):
    """独立实现：圆心到多边形边界最近点 + 是否在多边形内（射线法）。

    刻意**不用**产品的写法（产品那边是同一个数学，但这里要能独立地错 ——
    如果两边共用代码，B3 的自检就永远不会失败）。
    """
    n = len(poly)
    bd = float("inf"); q = None
    for i in range(n):
        ax, ay = poly[i]; bx, by = poly[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        L2 = ex * ex + ey * ey
        t = 0.0 if L2 == 0 else ((cx - ax) * ex + (cy - ay) * ey) / L2
        t = 0.0 if t < 0 else (1.0 if t > 1 else t)
        qx, qy = ax + ex * t, ay + ey * t
        d2 = (cx - qx) ** 2 + (cy - qy) ** 2
        if d2 < bd:
            bd = d2; q = (qx, qy)
    inside = False
    for i in range(n):
        ax, ay = poly[i]; bx, by = poly[(i - 1) % n]
        if (ay > cy) != (by > cy):
            if cx < (bx - ax) * (cy - ay) / (by - ay) + ax:
                inside = not inside
    return math.sqrt(bd), q, inside


with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": VW, "height": VH})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(800)

    # ---------------------------------------------------------------- A
    print("组 A 物体参数面板：数字框不画原生 spinner")
    pg.evaluate("()=>clearAll()"); pg.wait_for_timeout(200)
    pg.evaluate("""()=>{
      var B=mkBoundary([[400,300],[500,300],[500,400],[400,400]],{shape:'poly',closed:true});
      window.__A=B;openParams(B);}""")
    pg.wait_for_timeout(280)

    st1 = pg.evaluate(APPEAR, pg.query_selector("#prows .prow input[type=number]"))
    vals1 = [st1["std"], st1["wk"], st1["moz"]]
    off1 = any(v.strip().lower() in ("none", "textfield") for v in vals1)
    chk("A1 主参数行数字框的 spinner 已关（computed appearance）",
        off1, "class=%s appearance=%s" % (st1["cls"], vals1))

    # 「配对 ▾」展开后才有 .ppc 输入框 —— 它跟主参数行是两处样式，必须各查一次
    # （R73-A 就吃过这个亏：`.prow input[type=number]` 把 `.ppc` 压成整行宽）。
    dd = pg.query_selector("#prows .pdd")
    if dd:
        dd.click(); pg.wait_for_timeout(250)
    st2 = pg.evaluate(APPEAR, pg.query_selector("#prows .ppairs .ppc") or pg.query_selector("#prows .ppc"))
    vals2 = ["<没找到>"] if st2 is None else [st2["std"], st2["wk"], st2["moz"]]
    off2 = st2 is not None and any(v.strip().lower() in ("none", "textfield") for v in vals2)
    chk("A2 逐对表输入框（.ppc）的 spinner 也已关（两处样式不许漂移）",
        st2 is not None and off2 and "ppc" in st2["cls"],
        "class=%s appearance=%s" % (st2["cls"] if st2 else "-", vals2))

    rules = pg.evaluate(RULE)
    chk("A3 样式表里确实有 ::-webkit-inner/outer-spin-button 的 appearance:none 规则"
        "（不是碰巧被别的规则关掉）",
        len(rules) >= 1, "命中 %d 条：%s" % (len(rules), rules))

    # 反向守卫：不许用「把 type 改成 text」换外观 —— 那会丢掉数字键盘/非法字符拦截/stepUp。
    pg.evaluate("()=>closeParams()"); pg.wait_for_timeout(120)
    pg.evaluate("""()=>{
      var B=mkBoundary([[400,300],[500,300],[500,400],[400,400]],{shape:'poly',closed:true});
      window.__A=B;openParams(B);}""")
    pg.wait_for_timeout(250)
    sem = pg.evaluate("""()=>{
      var inp=document.querySelector('#prows .prow input[type=number]');
      var before=inp.value;
      inp.stepUp();
      var stepped=inp.value;
      inp.dispatchEvent(new Event('change',{bubbles:true}));
      var B=window.__A;
      return {type:inp.type,before:before,stepped:stepped,hasStep:typeof inp.stepUp==='function',
              mass:B.mass,mMul:B.mMul,step:inp.step};
    }""")
    chk("A4 数字输入语义被保留：type 仍是 number、stepUp() 可用且 onchange 真写进物体"
        "（不许用改成 text 的省事改法换外观）",
        sem["type"] == "number" and sem["hasStep"] and sem["stepped"] != sem["before"],
        "type=%s step=%s %s→%s 应用后 B.mass=%s B.mMul=%s"
        % (sem["type"], sem["step"], sem["before"], sem["stepped"], sem["mass"], sem["mMul"]))
    pg.evaluate("()=>closeParams()")

    # ---------------------------------------------------------------- B1/B2/B3
    print("组 B（Task #135）解析圆碰撞通道：法线恒径向、穿透深度精确、与独立 oracle 逐例一致")

    CASES = []
    for i in range(48):
        cfg = {"seed": 1000 + i * 7919, "n": 3 + (i % 5), "pr": 90 + (i % 4) * 35,
               "or": 12 + (i % 5) * 5, "orr": 12 + (i % 5) * 5,
               "mode": (1 if i % 4 == 3 else 0)}    # 1/4 的用例把圆心塞进多边形内部
        CASES.append(cfg)

    def run_cases(analytic):
        rows = []
        pg.evaluate("(v)=>{CIRCLE_ANALYTIC=v;}", analytic)
        for cfg in CASES:
            r = pg.evaluate(CASE_JS, cfg)
            if "err" in r:
                continue
            d, q, ins = oracle(r["poly"], r["cx"], r["cy"])
            R = r["R"]
            if ins:
                exp_hit = True                      # 圆心在内部 ⇒ 一定重叠
                exp_depth = d + R                   # MTV：走满 d 到面，再走 R
                sep = ((q[0] - r["cx"]) / d, (q[1] - r["cy"]) / d) if d > 1e-12 else (0.0, 0.0)
            else:
                exp_hit = d < R
                exp_depth = R - d
                sep = ((r["cx"] - q[0]) / d, (r["cy"] - q[1]) / d) if d > 1e-12 else (0.0, 0.0)
            # 约定：正常量 = 「圆分离应走的方向」取反再按谁是 A/B 定号 ——
            # 圆是 B 时 normal = −sep，圆是 A 时 normal = +sep（详见 index.html 的符号注释）。
            sgn = -1.0 if r["cIsB"] else 1.0
            exp_n = (sgn * sep[0], sgn * sep[1])
            rows.append({"r": r, "d": d, "q": q, "inside": ins, "exp_hit": exp_hit,
                         "got": r["col"], "exp_depth": exp_depth, "exp_n": exp_n})
        return rows

    rows_on = run_cases(True)
    outside = [x for x in rows_on if not x["inside"]]
    insides = [x for x in rows_on if x["inside"]]
    hits = [x for x in rows_on if x["exp_hit"]]

    # --- B1：与 oracle 一致（**两档都判**：圆心在外 = 常规接触；圆心在内 = 深互穿的 MTV）
    verdict_bad = [x for x in rows_on if x["exp_hit"] != bool(x["got"])]
    depth_err = 0.0; norm_err = 0.0; pt_err = 0.0
    for x in hits:
        g = x["got"]
        depth_err = max(depth_err, abs(g["depth"] - x["exp_depth"]))
        norm_err = max(norm_err, math.hypot(g["nx"] - x["exp_n"][0], g["ny"] - x["exp_n"][1]))
        pt_err = max(pt_err, math.hypot(g["qx"] - x["q"][0], g["qy"] - x["q"][1]))
    chk("B1a oracle 用例够多且非空（圆心在外 %d / 在内 %d，应相交 %d 例）"
        % (len(outside), len(insides), len(hits)),
        len(outside) >= 24 and len(insides) >= 8 and len(hits) >= 24,
        "总用例 %d，圆心在外 %d，在内 %d，应相交 %d" % (len(rows_on), len(outside), len(insides), len(hits)))
    chk("B1b 判「碰/不碰」与独立 oracle **逐例一致**（含 d ∈ (R−0.048, R) 的临界带）",
        not verdict_bad,
        "不一致 %d 例%s" % (len(verdict_bad),
                          "" if not verdict_bad else "：%s" % [
                              (round(x["d"], 4), x["inside"]) for x in verdict_bad[:3]]))
    chk("B1c 穿透深度 ≡ 外面 R−d / 内面 d+R（最大偏差 < 1e-6 px）",
        depth_err < 1e-6, "最大偏差 %.3e px（应恒等）" % depth_err)
    chk("B1d 法线 ≡ 圆分离方向取反（单位向量偏差 < 1e-9）",
        norm_err < 1e-9, "最大偏差 %.3e（sin 意义下就是力臂/R）" % norm_err)
    chk("B1e 接触点 ≡ 边界最近点（偏差 < 1e-6 px）", pt_err < 1e-6, "最大偏差 %.3e px" % pt_err)

    # --- B2：力臂恒 0 + supportCount=1（单点接触）+ 两个支撑槽位互异（否则触发 Pair.update
    #     的交换分支、热启动冲量每帧丢一次）
    lev = []
    for x in hits:
        g = x["got"]
        r = x["r"]
        lev.append(abs((g["qx"] - r["cx"]) * g["ny"] - (g["qy"] - r["cy"]) * g["nx"]))
    chk("B2a 接触力臂 cross(r,n) 恒为 0（最大 < 1e-9 px；48 边形上限 R·sin(π/48)≈1.46px）",
        lev and max(lev) < 1e-9, "最大 %.3e px，均值 %.3e" % (max(lev or [9]), sum(lev) / max(1, len(lev))))
    ok_cnt = all(x["got"]["cnt"] == 1 for x in hits)
    ok_sup = all(x["got"]["supS0"] is False for x in hits)
    chk("B2b 支撑点取单点（supportCount=1）且两个槽位**互异**（避免 Pair.update 每帧交换 contacts）",
        ok_cnt and ok_sup,
        "supportCount 全为 1=%s；supports[0]!==supports[1] 恒成立=%s" % (ok_cnt, ok_sup))
    chk("B2c 逐例都走了解析通道（_circleX 标记齐全）",
        all(x["got"]["cX"] for x in hits), "%d/%d" % (sum(1 for x in hits if x["got"]["cX"]), len(hits)))

    # --- B3：oracle 自检 —— 关掉解析通道后，同一个 oracle 必须报错，否则 B1 在量空气
    rows_off = run_cases(False)
    hits_off = [x for x in rows_off if x["exp_hit"] and x["got"]]
    de_off = 0.0; ne_off = 0.0; lev_off = 0.0
    for x in hits_off:
        g = x["got"]
        de_off = max(de_off, abs(g["depth"] - x["exp_depth"]))
        ne_off = max(ne_off, math.hypot(g["nx"] - x["exp_n"][0], g["ny"] - x["exp_n"][1]))
        lev_off = max(lev_off, abs((g["qx"] - x["r"]["cx"]) * g["ny"] - (g["qy"] - x["r"]["cy"]) * g["nx"]))
    chk("B3 oracle 自检：把 CIRCLE_ANALYTIC 关掉后同一个 oracle **必须**报错"
        "（48 边形法线偏径向最多 3.75°、力臂最多 R·sin(π/48)≈1.46px）",
        len(hits_off) >= 16 and ne_off > 1e-3 and lev_off > 0.1,
        "关掉后：法线最大偏差 %.4f（≈%.2f°）力臂最大 %.4f px  depth 最大偏差 %.4f px（%d 例）"
        % (ne_off, math.degrees(math.asin(min(1, ne_off))), lev_off, de_off, len(hits_off)))

    pg.evaluate("()=>{CIRCLE_ANALYTIC=true;clearAll();}")

    # ---------------------------------------------------------------- B4：真实模拟中的接触力臂
    # ⚠ 这里**刻意不**用「12s 后球陷进槽壁多深」当判据。凹槽夹具在 μ=0 ⇒ pair 弹性 = 1
    #   （R76 的极值语义）下是一个**混沌**系统：同一份 48 边形基线，两次会话分别给出
    #   最深穿透 −0.377px 与 −21.066px。拿它当阈值就是把判据钉在噪声上（R78 的教训）。
    #   改成量「真实模拟里每一条圆接触的力臂」—— 它由构型决定、与时间/相位无关，且恒等式明确：
    #   解析通道下 |cross(r,n)| ≡ 0，48 边形下最大可达 R·sin(π/48) ≈ 1.46px。
    #   量测点在**接触生成那一刻**：包在 Matter.Collision.collides 外层，
    #   事后采样会平白多出 ~0.57px 的假力臂（采样发生在 postSolvePosition 之后，
    #   位置已被位置修正动过）。
    LIVE = open(os.path.join(HERE, "_diag_r75_live.py"), encoding="utf-8").read()
    LIVE_SETUP = LIVE.split('JS_SETUP = r"""', 1)[1].split('"""', 1)[0]
    HOOK_JS = r"""()=>{
      window.__H={lev:0,levC:0,n:0,nCircle:0,minGap:1e9};
      window.__G=[];
      if(!window.__hookPatched){
        var _cc=Matter.Collision.collides;
        // 圆体的识别用 `circleRadius`（两版都有）而不是 `_circleR`（本轮新增）——
        // 否则往基线上跑时 nCircle=0，B4 会以「夹具没建起来」这种不相干的理由 FAIL，
        // 而不是因为力臂真的不为 0。判别力必须落在被测性质上。
        function isCir(x){return !!x&&((x._circleR>0)||(x.circleRadius>0));}
        Matter.Collision.collides=function(a,b,p){
          var c=_cc(a,b,p);
          if(c){
            var cir=isCir(a)?a:(isCir(b)?b:null);
            if(cir){
              window.__H.nCircle++;
              if(c._circleX)window.__H.n++;
              if(c.supports&&c.supports[0]&&c.normal){
                var q=c.supports[0];
                var lv=Math.abs((q.x-cir.position.x)*c.normal.y-(q.y-cir.position.y)*c.normal.x);
                if(lv>window.__H.lev)window.__H.lev=lv;
                if(c._circleX&&lv>window.__H.levC)window.__H.levC=lv;
              }
            }
          }
          return c;
        };
        var _sm=window.stepMatter;
        window.stepMatter=function(dt){
          _sm(dt);
          var g=window.__g;
          if(!g||!g.ball||!g.host||!g.ball.mb||!g.host.mb)return;
          var ball=g.ball.mb,host=g.host.mb;
          var best=1e9,hp=host.parts||[host],h0=(hp.length>1)?1:0,i,j;
          for(i=h0;i<hp.length;i++){
            var pv=hp[i].vertices;if(!pv)continue;
            for(j=0;j<pv.length;j++){
              var A=pv[j],B2=pv[(j+1)%pv.length];
              var ex=B2.x-A.x,ey=B2.y-A.y,L2=ex*ex+ey*ey;
              var t=L2>0?((ball.position.x-A.x)*ex+(ball.position.y-A.y)*ey)/L2:0;
              t=t<0?0:(t>1?1:t);
              var qx=A.x+ex*t,qy=A.y+ey*t;
              var dd=Math.hypot(ball.position.x-qx,ball.position.y-qy);
              if(dd<best)best=dd;
            }
          }
          var gp=best-(ball._circleR||22.325);
          if(gp<window.__H.minGap)window.__H.minGap=gp;
          window.__G.push(gp);
        };
        window.__hookPatched=true;
      }
      return true;}"""

    def live(tag, analytic):
        pg.evaluate("(v)=>{CIRCLE_ANALYTIC=v;clearAll();window.__g=null;}", analytic)
        pg.wait_for_timeout(250)
        pg.evaluate("(a)=>{window.__LX=a[0];window.__LY=a[1];}", [440.0, 320.0])
        st = pg.evaluate(LIVE_SETUP)
        if "err" in st:
            return None, None
        pg.evaluate(HOOK_JS)
        pg.wait_for_timeout(12200)
        return pg.evaluate("()=>window.__H"), pg.evaluate("()=>{var g=window.__G;window.__G=[];return g;}")

    h_on, g_on = live("ON", True)
    chk("B4a 凹槽夹具建立（真实模拟 + 逐次接触量测）",
        bool(h_on) and h_on["nCircle"] >= 20, "圆接触 %s 次" % (h_on["nCircle"] if h_on else 0))
    if h_on:
        chk("B4b 真实模拟中每一条圆接触的力臂恒为 0（最大 < 1e-9 px；48 边形上限 ≈1.46px）",
            h_on["nCircle"] >= 20 and h_on["lev"] < 1e-9,
            "圆接触 %d 条，力臂 max=%.3e（解析通道 %d 条，其 max=%.3e）"
            % (h_on["nCircle"], h_on["lev"], h_on["n"], h_on["levC"]))
        print("       观测（**不作判据**，夹具混沌）：球心到槽壁最深穿透 = %.3fpx" % h_on["minGap"])

    h_off, g_off = live("OFF", False)
    if h_off:
        chk("B4c 负对照：同会话关掉通道后同一夹具的力臂立刻回到 48 边形量级（>0.1px）"
            "—— 说明 B4b 量的是这条通道，不是恒等于 0 的空断言",
            h_off["nCircle"] >= 20 and h_off["lev"] > 0.1,
            "圆接触 %d 条，力臂 max=%.4f px" % (h_off["nCircle"], h_off["lev"]))
        print("       观测（同上）：OFF 最深穿透 = %.3fpx" % h_off["minGap"])

    pg.evaluate("()=>{CIRCLE_ANALYTIC=true;}")
    chk("B5 全程无 JS 异常", not errs, str(errs[:2]))
    br.close()

print("================================")
print("R79: pass=%d fail=%d" % (OK, len(FAILED)))
if FAILED:
    print("失败项：", FAILED)
print("R79_ALL_OK: %s" % (not FAILED))
