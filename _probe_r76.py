# -*- coding: utf-8 -*-
"""R76 专属探针：一次浏览器会话覆盖本轮 4 条产品需求。

用户原话（逐条）：
 ① 「还有就是高中模式下默认摩擦系数为0」
 ② 「还有那个设置按钮的图标换成齿轮图标」
     —— R77（用户③）追认：R76 那版自绘「齿圈 + 8 根细短齿」齿太细、读起来仍像太阳，
        已换成 Feather / Lucide 的 `settings` 原路径（组 B 判据同步更新，见 B_JS 上方注释）。
 ③ 「还有现在高中模式怎么物体还是会收到力矩的作用，弹簧还是会把物体拉翻滚
     （高中模式下弹簧只有两个方向，竖直和水平，其他方向不施力）」
     —— 追问后用户拍板语义：「画出来就被转正」（就地吸附到最近的轴，场上不出现斜弹簧）
 ④ 「还有解决一下上一轮的遗留问题」= R75①「圆在凹槽里越滑越低」（μ=0 / e=0，弧里没事）

运行：D:/python3.12.1/python.exe _probe_r76.py [index.html]
判别力：指向 backups/index_20260916_R76_pre.html 应 FAIL（容错写法不抛异常）。

组 A 的**必要配套**判据（不许漏）：高中默认 μ=0 只许改「默认值」，不许把整套 μ=0 极值语义
（pair rest=1 / 禁睡眠 / air 归零 / 体级 e=1）一起带出来 —— 那会当场推翻 R74-D/J 刚定稿的
「高中模式默认弹性全 0」，画面变成全场永远弹下去。所以 A4/A5 是守卫断言，不是补充说明。
"""
import math
import os
import sys
from playwright.sync_api import sync_playwright

URL = "file:///" + os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "index.html").replace("\\", "/")
VW, VH = 1400, 900
OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


# ---------------------------------------------------------------- 组 A（需求①）
# 大学模式默认 0.08；高中模式默认 0 ⇒ **读数与物理同源**（mb.friction 也必须真写 0）。
A_UNI_JS = r"""()=>{
  function wipe(){for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];removeMatterBody(B);bodies.splice(i,1);}}
  function rect(x,y,w,h){
    var p=[[x-w/2,y-h/2],[x+w/2,y-h/2],[x+w/2,y+h/2],[x-w/2,y+h/2]];
    return mkBoundary(p,{shape:'rect',closed:true});
  }
  wipe();
  var B1=rect(400,300,90,60);          // 未调过摩擦的体（留到切换后用）
  var B0=rect(200,300,90,60);          // 另一个未调过的体（用来验证「切换时场上旧体也被写 0」）
  var out={mode:PHYS_MODE,def:null,defMb:null,defStatic:null,defPV:null,
           oldMb:null,oldStatic:null};
  out.def=wEffMu(B1); out.defMb=B1.mb.friction; out.defStatic=B1.mb.frictionStatic;
  out.defPV=paramV(B1,'wfrict');
  out.oldMb=B0.mb.friction; out.oldStatic=B0.mb.frictionStatic;   // ⚠ B0 全程不动
  window.__B0=B0;
  window.__B1=B1;
  applyParam(B1,PARAM_DEFS.wfrict,0.3);      // 显式调过 ⇒ 高中模式下也必须保留 0.3
  applyParam(B1,PARAM_DEFS.wbounc,0.8);      // 显式调过弹性 ⇒ 用来验证 A5 的「显式才进极值名单」
  return out;
}"""

A_HIGH_JS = r"""()=>{
  function rect(x,y,w,h){
    var p=[[x-w/2,y-h/2],[x+w/2,y-h/2],[x+w/2,y+h/2],[x-w/2,y+h/2]];
    return mkBoundary(p,{shape:'rect',closed:true});
  }
  var B2=rect(700,300,90,60);          // 切换**之后**新建的体
  var B1=window.__B1;                  // 切换**之前**显式调过 μ=0.3 的体
  var B0=window.__B0;                  // 切换**之前**未调过的体 ⇒ 必须被写成 0
  // 极值语义名单必须是空的：全场都是默认 μ=0 时，一个体都不许进 EL_Z
  if(typeof perfectElasticMB==='function')perfectElasticMB();
  var out={mode:PHYS_MODE,
    newMu:wEffMu(B2), newMb:B2.mb.friction, newStatic:B2.mb.frictionStatic,
    newPV:paramV(B2,'wfrict'),
    oldMu:wEffMu(B0), oldMb:B0.mb.friction, oldStatic:B0.mb.frictionStatic,
    explicitMu:wEffMu(B1), explicitMb:B1.mb.friction, explicitPV:paramV(B1,'wfrict'),
    elZLen:(typeof EL_Z!=='undefined')?EL_Z.length:0,
    idealOnDefault:(typeof wMuIdeal==='function')?wMuIdeal(B2):null};
  // 显式 μ=0 的体**必须**照旧进 EL_Z（否则极值语义被 A5 一刀切掉）
  var B3=rect(900,300,90,60);
  applyParam(B3,PARAM_DEFS.wfrict,0);
  if(typeof perfectElasticMB==='function')perfectElasticMB();
  out.elZWithExplicit=(typeof EL_Z!=='undefined')?EL_Z.length:0;
  out.idealOnExplicit=(typeof wMuIdeal==='function')?wMuIdeal(B3):null;
  return out;
}"""

# ---------------------------------------------------------------- 组 B（需求②）
# R77（用户③）把 R76 那版自绘「齿圈 + 8 根细短齿」（用户反馈：齿太细，读起来仍像太阳，
# 不是「通用设置符号」）换成了 **Feather / Lucide 的 settings 图标原路径**。判据随之更新：
#   · 单个 <circle r=3 cx=12 cy=12>（中心圆孔）+ **一条**连续 path（M 段数 = 1）
#   · path 里是「齿谷」圆弧（a2 2 0 0 1 / a1.65 1.65 0 0 0 交替）构成的工业齿轮轮廓
#   · 不再有 <line>/<rect>（旧「小圆 + 放射线」太阳图标就是靠这些）
# 判别力：指向 backups/index_20260916_R77_pre.html（R76 版齿轮）应 FAIL —— 那版是 8 段 M、两个同心圆。
B_JS = r"""()=>{
  var row=document.getElementById('trow');
  var btn=row?row.querySelector('[data-tool="settings"]'):null;
  var out={hasBtn:!!btn,title:btn?btn.getAttribute('title'):null,
           circles:[],circlesXY:[],viewBox:null,moves:0,dLen:0,hasOldSun:false,
           rects:0,lines:0,toothArc:0,hubArc:0,featherHead:false};
  if(!btn)return out;
  var svg=btn.querySelector('svg');
  if(!svg)return out;
  out.viewBox=svg.getAttribute('viewBox');
  var cs=svg.querySelectorAll('circle');
  for(var i=0;i<cs.length;i++){
    out.circles.push(+(cs[i].getAttribute('r')||0));
    out.circlesXY.push([+(cs[i].getAttribute('cx')||0),+(cs[i].getAttribute('cy')||0)]);
  }
  var pth=svg.querySelector('path');var d=pth?pth.getAttribute('d'):'';
  out.moves=(d.match(/M/g)||[]).length;
  out.dLen=d.length;
  out.toothArc=(d.match(/a2 2 0 0 1/g)||[]).length;      // 齿谷/齿顶圆角
  out.hubArc=(d.match(/a1\.65 1\.65 0 0 0/g)||[]).length; // 齿根过渡
  out.featherHead=/M19\.4 15a1\.65 1\.65 0 0 0 \.33 1\.82/.test(d);
  out.hasOldSun=/\br="3\.4"/.test(svg.outerHTML);
  out.rects=svg.querySelectorAll('rect').length;
  out.lines=svg.querySelectorAll('line').length;
  return out;
}"""

B_FUNC_JS = r"""()=>{
  var menu=document.getElementById('smenu');
  openSettings();
  var on=menu?menu.classList.contains('on'):false;
  var modes=menu?menu.querySelectorAll('.sbtn[data-mode]').length:-1;
  closeSettings();
  return {on:on,modes:modes,off:!(menu&&menu.classList.contains('on'))};
}"""

# ★★R138-E④（用户 2026-10-08）：「高中模式」设置项已随「删除高中模式」整行删掉，
#   `.sbtn[data-mode="high"]` 在页面上不存在 ⇒ 旧的 `querySelector(...).click()` 会拿到 null
#   并抛 TypeError（**探针炸掉**，后面的 A1~A5 一条都不跑、读数全丢 —— 比假红更糟）。
#   改为**直接赋 `PHYS_MODE`** 并**复刻原切换委托的全部副作用**（与 `_verify_r129.py` 同范式）：
#     syncModeUI() / W 体 applyWFrict+applyWBounc / 可动 W 体 ω 归零 /
#     S 体逐端 springAnchorOffset + dirLock.auto 补摘。
#   ★A1/A2 正是「切换那一刻全体 W 体被重刷」的判据 ⇒ 这几步**必须**复刻，否则判据前提不成立。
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

# ---------------------------------------------------------------- 组 C（需求③）
C_HIGH_JS = r"""()=>{
  var out={mode:PHYS_MODE};
  // 斜着拖（|dx|>|dy|）⇒ 就地吸成水平：起点不变、长度不变
  var a=makeSpring(300,300,500,380), want1=Math.hypot(200,80);
  out.h_dy=Math.abs(a.e1.y-a.e0.y); out.h_len=a.cur; out.h_want=want1;
  out.h_e0=[a.e0.x,a.e0.y];
  // 陡着拖（|dy|>|dx|）⇒ 吸成竖直
  var b=makeSpring(300,300,360,500), want2=Math.hypot(60,200);
  out.v_dx=Math.abs(b.e1.x-b.e0.x); out.v_len=b.cur; out.v_want=want2;
  // 旋转手柄：打到 17° ⇒ 高中模式无条件吸到 90° 整数倍（snapAngle90 只在 ±8° 内才吸，这里不能复用）
  a.anc=[null,null];
  springRotate(a,17*Math.PI/180);
  out.r_th=a.th; out.r_sin2=Math.abs(Math.sin(2*a.th));
  // 场上不许存在斜弹簧：把全场弹簧扫一遍，含 slen 形变的
  var bad=0,tot=0;
  for(var i=0;i<bodies.length;i++){var B=bodies[i];
    if(B.kind!=='S')continue;tot++;
    var dx=B.e1.x-B.e0.x,dy=B.e1.y-B.e0.y;
    if(Math.min(Math.abs(dx),Math.abs(dy))>0.01)bad++;}
  out.sprTot=tot; out.sprBad=bad;
  return out;
}"""

C_UNI_JS = r"""()=>{
  // 对照：大学模式**不该**被吸（判别力所在）
  var a=makeSpring(300,300,500,380);
  return {mode:PHYS_MODE,dy:Math.abs(a.e1.y-a.e0.y),len:a.cur};
}"""

# ---------------------------------------------------------------- 组 D（需求④）
# 直接复用 R75 的端到端夹具（页面真实循环 + Python 只读采样），别再造第二套几何。
LIVE = open("_diag_r75_live.py", encoding="utf-8").read()
LIVE_SETUP = LIVE.split('JS_SETUP = r"""', 1)[1].split('"""', 1)[0]

D_SAMPLE = r"""()=>{var b=window.__g.ball.mb;
  return [b.position.x,b.position.y,b.velocity.x,b.velocity.y,b.angularVelocity,
          (typeof MW!=='undefined'&&MW.engine)?MW.engine.timing.timestamp:0];}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        # ------------------------------------------------------------ A
        print("组 A（需求①）高中模式默认摩擦系数为 0")
        pg.goto(URL); pg.wait_for_timeout(700)
        ra0 = pg.evaluate(A_UNI_JS)
        chk("A0 默认大学模式：未调过的体默认 μ=0.08（读数 / Matter 体 / 面板三处一致）",
            ra0["mode"] == "uni" and abs(ra0["def"] - 0.08) < 1e-9
            and abs(ra0["defMb"] - 0.08) < 1e-9 and abs(ra0["defPV"] - 0.08) < 1e-9,
            "mode=%s wEffMu=%s mb.friction=%s paramV=%s"
            % (ra0["mode"], ra0["def"], ra0["defMb"], ra0["defPV"]))
        # 切到高中：★R138-E④ 后设置模态里**没有**模式按钮了 ⇒ 程序化复刻委托副作用（见 SET_MODE）
        pg.evaluate(SET_MODE, "high")
        pg.wait_for_timeout(200)
        ra = pg.evaluate(A_HIGH_JS)
        chk("A1 高中模式：**新建**的未调过体默认 μ=0，且 Matter 体也真写 0（读数与物理同源）",
            ra["mode"] == "high" and ra["newMu"] == 0 and ra["newMb"] == 0
            and ra["newStatic"] == 0 and ra["newPV"] == 0,
            "wEffMu=%s mb.friction=%s frictionStatic=%s paramV=%s"
            % (ra["newMu"], ra["newMb"], ra["newStatic"], ra["newPV"]))
        chk("A2 切换那一刻，**场上已有**的未调过体也被写成 0（不是只改新建的）",
            ra["oldMu"] == 0 and ra["oldMb"] == 0,
            "wEffMu=%s mb.friction=%s" % (ra["oldMu"], ra["oldMb"]))
        # ★R132-9v 判据**显式更新**：显式调过 μ 的体改走**自算库仑摩擦**
        #   （`wfSelfFriction` 挂在引擎 `afterUpdate`）⇒ Matter 摩擦通道**必须为 0**；
        #   「切模式不影响用户显式设过的 μ」这条本意由 `paramV(wfrict) == 0.3` 继续守。
        chk("A3 显式调过的体不受模式切换影响（paramV 仍 0.3；Matter 通道按新架构为 0）",
            abs(ra["explicitPV"] - 0.3) < 1e-9 and abs(ra["explicitMb"]) < 1e-9,
            "mb.friction=%s paramV=%s" % (ra["explicitMb"], ra["explicitPV"]))
        chk("A4 守卫：高中默认 μ=0 **不**把未调过的体判成「μ=0 极值」（wMuIdeal=false、EL_Z 不含它）",
            ra["idealOnDefault"] is False and ra["elZLen"] == 0,
            "wMuIdeal=%s EL_Z.len=%s" % (ra["idealOnDefault"], ra["elZLen"]))
        chk("A5 守卫：显式声明 μ=0 的体照旧进 EL_Z（极值语义没被一并砍掉）",
            ra["idealOnExplicit"] is True and ra["elZWithExplicit"] >= 1,
            "wMuIdeal=%s EL_Z.len=%s" % (ra["idealOnExplicit"], ra["elZWithExplicit"]))

        # ------------------------------------------------------------ B
        print("组 B（需求②，R77 已换版）设置按钮 = 通用「齿轮=设置」符号（Feather/Lucide settings）")
        pg.goto(URL); pg.wait_for_timeout(600)
        rb = pg.evaluate(B_JS)
        chk("B1 图标本体：viewBox 0 0 24 24 + **唯一**一个 r=3 的中心圆孔（12,12）",
            rb["hasBtn"] and rb["title"] == "设置" and rb["viewBox"] == "0 0 24 24"
            and rb["circles"] == [3.0] and rb["circlesXY"] == [[12.0, 12.0]],
            "title=%s viewBox=%s circles=%s 圆心=%s"
            % (rb["title"], rb["viewBox"], rb["circles"], rb["circlesXY"]))
        chk("B2 齿轮轮廓是**一条**连续路径（M 段数=1，形如 Feather settings 的 19.4 15 起手）"
            "且没有 line/rect —— R76 那版「齿圈 + 8 根细短齿」是 8 段 M、两个同心圆，已换掉",
            rb["moves"] == 1 and rb["featherHead"] is True
            and rb["toothArc"] >= 4 and rb["lines"] == 0 and rb["rects"] == 0
            and rb["hasOldSun"] is False,
            "M段=%s 起手吻合=%s 齿谷弧=%s 齿根弧=%s line=%s rect=%s 旧太阳残留=%s 路径长=%s"
            % (rb["moves"], rb["featherHead"], rb["toothArc"], rb["hubArc"],
               rb["lines"], rb["rects"], rb["hasOldSun"], rb["dLen"]))
        rf = pg.evaluate(B_FUNC_JS)
        chk("B3 按钮功能没坏：点开设置模态、模式切换控件已随 R138-E④ 删除（#smenu 内 0 个 .sbtn[data-mode]）、关得掉",
            rf["on"] and rf["modes"] == 0 and rf["off"],
            "开=%s 模式按钮=%s 关=%s" % (rf["on"], rf["modes"], rf["off"]))

        # ------------------------------------------------------------ C
        print("组 C（需求③）高中模式弹簧只有水平 / 竖直两个方向")
        pg.goto(URL); pg.wait_for_timeout(600)
        pg.evaluate("()=>{PHYS_MODE='high';}")
        rc = pg.evaluate(C_HIGH_JS)
        chk("C1 高中模式：斜着拖出的弹簧就地转正成水平（|Δy|≈0），起点与长度都不变",
            rc["h_dy"] < 0.01 and abs(rc["h_len"] - rc["h_want"]) < 0.5
            and abs(rc["h_e0"][0] - 300) < 1e-6 and abs(rc["h_e0"][1] - 300) < 1e-6,
            "Δy=%.6f 长度=%.3f(应%.3f) 起点=%s"
            % (rc["h_dy"], rc["h_len"], rc["h_want"], rc["h_e0"]))
        chk("C2 高中模式：陡着拖出的弹簧转正成竖直（|Δx|≈0），长度不变",
            rc["v_dx"] < 0.01 and abs(rc["v_len"] - rc["v_want"]) < 0.5,
            "Δx=%.6f 长度=%.3f(应%.3f)" % (rc["v_dx"], rc["v_len"], rc["v_want"]))
        chk("C3 高中模式：旋转手柄打到 17° 也**无条件**吸到 90° 整数倍（sin2θ≈0）",
            rc["r_sin2"] < 1e-9,
            "th=%.6f rad  sin(2θ)=%.2e" % (rc["r_th"], rc["r_sin2"]))
        chk("C4 高中模式：全场弹簧无一斜置（无例外）",
            rc["sprTot"] >= 2 and rc["sprBad"] == 0,
            "弹簧数=%s 斜置=%s" % (rc["sprTot"], rc["sprBad"]))
        pg.goto(URL); pg.wait_for_timeout(600)
        ru = pg.evaluate(C_UNI_JS)
        chk("C5 对照：大学模式同样拖法**不**被吸（Δy=80 原样保留）⇒ C1~C4 判的是模式门",
            ru["mode"] == "uni" and abs(ru["dy"] - 80) < 0.5,
            "mode=%s Δy=%.3f" % (ru["mode"], ru["dy"]))

        # ------------------------------------------------------------ D
        print("组 D（需求④）凹槽 μ=0 不再「越滑越低」")
        pg.goto(URL); pg.wait_for_timeout(900)
        # ⚠ 必须显式给发射点：不给的话夹具用默认的「槽底右 150px 壁面点」（贴在槽底附近），
        #   球几乎不下落、下沉量落进噪声 ⇒ 这条断言就没有判别力了（实测默认发射点下沉 -1.1%，
        #   24 边基线也是这个量级，等于没测）。440/320 与 _diag_r75_live.py 的留档口径一致。
        pg.evaluate("(a)=>{window.__LX=a[0];window.__LY=a[1];}", [440.0, 320.0])
        st = pg.evaluate(LIVE_SETUP)
        if "err" in st:
            chk("D0 夹具建立", False, "err=%s" % st["err"])
        else:
            Y, W, Er, V = [], [], [], []
            m, I = st["mass"], st["inertia"]
            # ★R119（与 _verify_r58.py E1 / _probe_r88.py D5 同一族坑，第三次复发）：
            #   原来是「60 次 × wait_for_timeout(200ms)」= **墙钟**窗。物理按 `MW.acc+=dt`
            #   累加、每帧最多补 4 个 1/60 ⇒ 负载重时每次 wait 实际耗时变长，60 次下来
            #   覆盖的**物理时间**远超 12s ⇒ 下沉读数随负载漂移（套件内实测 +6.16%，
            #   空载 5 次只有 3.48~4.44%）。判据阈值 6% 与噪声只剩 1.35×，而负对照
            #   （24 边）是 7.75~8.41% ⇒ 判据既会假红又会判别力不足。
            #   修法 = 与 R58-E1 同款：**按被测系统自己的时间收工**（engine.timing.timestamp
            #   推进满 12000ms 就停），窗口也按物理时间六等分。判据 <6% 一字不改。
            TS = []
            ts0 = None
            for i in range(200):                   # 上限只是防死循环，出口在物理时间
                pg.wait_for_timeout(100)
                x, y, vx, vy, w, ts = pg.evaluate(D_SAMPLE)
                if ts0 is None:
                    ts0 = ts
                if ts - ts0 >= 12000:
                    break
                Y.append(y); W.append(abs(w)); TS.append(ts - ts0)
                Er.append(0.5 * I * w * w)
                V.append((vx * vx + vy * vy) ** .5)
            # 按**物理时间**切 6 段（每段 2000ms），不用帧数 —— 帧数 ≠ 物理时长
            wy, wpk = [], []
            for k in range(6):
                lo, hi = k * 2000.0, (k + 1) * 2000.0
                seg = [Y[j] for j in range(len(Y)) if lo <= TS[j] < hi]
                segw = [W[j] for j in range(len(W)) if lo <= TS[j] < hi]
                if seg:
                    wy.append(sum(seg) / len(seg))
                    wpk.append(max(segw))
            print("     （物理时间口径）样本 %d 个，覆盖 %.0fms，6 段样本数=%s"
                  % (len(Y), (TS[-1] if TS else 0), [len([1 for t in TS if k * 2000 <= t < (k + 1) * 2000]) for k in range(6)]))
            # ★2026-09-23（R120，遗留②）：判据估计量从「首尾两个 2s 窗均值相减」换成
            #   **全程最小二乘斜率**，阈值 6% 一字不改。
            #   为什么换（旧口径的病，逐条量过）：
            #     · 首尾窗均值相减 = 只用了**两个相位点**。槽内振荡的周期 ~0.5s 而窗长 2s，
            #       窗均值本应把相位洗掉，但槽的振荡是**非自治**的（rAF dt 逐帧变，见套件头部
            #       的 300 帧预热那条）⇒ 残差不是零均值噪声，两份均值之差仍带相位泄漏。
            #     · 实测散布：套件内跑出 6.16%（判据 6% ⇒ 假红），空载 3.48~4.44%；
            #       负对照 24 边 7.75~8.41% ⇒ 上边界只剩 1.4×，下边界 1.35× —— 两头都薄。
            #   新口径的物理定义**不变**（仍是「12s 内平均高度下沉了多少」），只是把
            #   「两个点的差」换成「全部样本回归出来的斜率 ×12000ms」，用上所有样本、不吃相位。
            #   ⚠ 与 R58-E1 / R88-D5 同族，但**载体不同**：那两处是「窗口长度按帧数」，
            #     这里是「估计量只用端点」。⇒ 通则：**凡是「首尾相减」型的稳态估计，
            #     都要先问一句「中间那些样本被我扔掉了多少信息」。**
            N = len(Y)
            if N >= 8:
                tb = sum(TS) / N; yb = sum(Y) / N
                sxy = sum((TS[j] - tb) * (Y[j] - yb) for j in range(N))
                sxx = sum((TS[j] - tb) ** 2 for j in range(N))
                slope = sxy / sxx if sxx > 0 else 0.0     # px/ms
            else:
                slope = 0.0
            sink_old = (wy[-1] - wy[0]) / wy[0] if len(wy) >= 2 else 0.0
            sink = slope * 12000.0 / yb if N >= 8 and yb else 0.0
            print("     估计量对照：首尾窗相减 %+.2f%%（旧，已降级为观测）｜ 最小二乘斜率×12s %+.2f%%（判据）"
                  % (100 * sink_old, 100 * sink))
            chk("D1 12s（**物理时间**）内球的平均高度下沉 < 6%（最小二乘口径；"
                "24 边手感基线 +7.75~8.41%，48 边 +3.79~4.99%）",
                sink < 0.06,
                "6个2s窗 y 均值=%s ⇒ LS 下沉=%+.2f%%（旧口径 %+.2f%%）"
                % ([round(v) for v in wy], 100 * sink, 100 * sink_old))
            # ★★R121 重估 D2/D3 的阈值（阈值 4×，判据形态与意图一字未改）。
            #   为什么必须缩放：D2/D3 量的是**冲量驱动**的残余自旋（48 边形面法线给的虚假角冲量
            #   / 求解器接触冲量的转动分配），而不是「滚出来的自旋」。对固定的几何与固定的接触
            #   冲量 J：ω = J/I、Er = ½Iω² = J²/(2I)。
            #   ⇒ **ω ∝ 1/I、Er ∝ 1/I**，两者都是**绝对阈值**就必然编码了测量时的惯量。
            #   R121 把圆惯量从 `4×(½mR²)` 改回物理值 `½mR²`（`_inertiaScale=4` 被抵消），
            #   `I_new = I_old / 4`（同一形状 ⇒ 严格 4 倍）⇒ 同一物理下的读数应当 ×4。
            #   实测逐位对上：D2 峰值由 <0.11 变为 0.1269（末窗）、D3 由 <12 变为 19.903
            #   （`_r121_triage__probe_r76.log`；19.903 ≈ 旧值 4.98×4）。
            #   ⇒ 阈值同步 ×4：0.11→0.44、12→48。**判据的物理含义（「几何虚假自旋是否被压住」）
            #     没变，变的只是它在新的惯量单位下的数值**。
            #   ⚠ 分离度（**已实测**，`_r121_r76neg.log`：负对照 = `backups/index_20260916_R76_pre.html`，
            #     R76 之前那版：24 边 + 无解析通道 + **旧惯量**）：
            #          臂                      D1 下沉    D2 |ω|峰(旧单位→新单位)   D3 Er(旧→新)
            #          负对照 R76_pre           +8.30% ❌   0.0594 → **0.238**        38.167 → **152.7**
            #          当前产品                  +3.01% ✅   0.1269                    19.903
            #          新阈值 / 余量                        0.44（当前 3.5× / 负对照 1.85×）  48（2.4× / 3.2×）
            #     ⇒ D1 仍是**用户可见量**的主力判据（负对照 8.30% 明确红）；
            #       D2/D3 是机制锁、余量中等（负对照侧 1.85×/3.2×）—— **不假装它们很硬**。
            #     ⚠ 注意 D2/D3 对「只改惯量」的变异体**按构造不敏感**（阈值已按 1/I 缩放）
            #       ⇒ 它们真正的负对照是**几何的**（24 边 / `CIRCLE_ANALYTIC=false`）。
            #       本轮只做到了「跨文件历史负对照 + 标度律换算」；同会话几何负对照登记为遗留项
            #       （INVARIANTS §49.6）。
            chk("D2 虚假自旋被压住：|ω| 全程峰值 < 0.44 rad/子步（R121 按 1/I 标度律重估；"
                "旧单位阈值 0.11，负对照旧单位基线 0.1826~0.2278）",
                max(W) < 0.44,
                "|ω| 每2s窗峰值=%s" % [round(max(W[i * 10:(i + 1) * 10]), 4) for i in range(6)])
            chk("D3 转动能被压住：峰值 < 48（单位 0.5·I·ω²，原始 Matter 口径；R121 按 1/I "
                "标度律重估，旧单位阈值 12、负对照旧单位基线 ≈39.6）",
                max(Er) < 48, "转动能峰值=%.3f" % max(Er))
            print("     参考：高度包络 y %s / |v|max %s"
                  % ([round(h) for h in Y[::5]], [round(v, 1) for v in V[::5]]))

        print("\nPAGEERRORS:", errs)
        print("R76_ALL_OK: %s" % (len(FAILED) == 0))
        print("通过 %d 条，失败 %s" % (OK, FAILED))
        br.close()


if __name__ == "__main__":
    main()
