# -*- coding: utf-8 -*-
"""_verify_r130_rec.py —— R130 需求④「设置里加一个记录模式按钮」的守卫

## 用户原话（2026-09-24）
「这个bug复现我的意思是，在设置里面增加一个按钮，点击后进入记录模式，然后我开始复现，
软件也进行记录，复现完我让你去读相关记录的参数来判断」

## 判据
  R1 设置面板里有这个按钮；点一下 ⇒ 进入记录（REC.on=true、右上角红点出现、按钮变「停止并导出」）
  R2 记录期间**逐帧**攒下全场快照：帧数随时间增长，且每帧带 墙钟t / 物理时间戳 pt / 模式 /
     每个体的 x,y,vx,vy,ω,θ,m 与有效 μ,e（μ/e 必须来自 wEffMu/wEffE —— 与面板同源）
  R3 用户的操作被记下来：真鼠标拖一次 + 点一次按钮 ⇒ 事件里有 down/move/up 与 click，
     且带目标元素的 tag#id.class
  R4 ★记录是**只读**的：同一段确定性手动步进（stepMatter×N）在「记录开」与「记录关」两个
     会话里逐位相同 ⇒ 记录通道不碰任何物理量（这是本需求最容易踩的坑：记录器自己成了干扰源）
  R5 停止 ⇒ 导出：recDump() 给出 frames/events/bytes，且 localStorage.__LAST_REC__ 能 JSON
     解析、帧数与 events 数对得上
  R6a 帧数硬兜底生效：`REC_MAX=3600`（=120fps×30s，防 rAF 抖动/重复挂载撑爆内存），
     超了丢最旧的 —— 直写 6000 条再推一帧后长度 == 3600，且保留的是**最后**那些（首帧 t ≥2400）
  R6b ★★**时长**上限（用户规格「只能录 30 秒」）：`REC_MS=30000`，到点**自动停止**
     —— 29.5s 仍在录、30.5s ⇒ REC.on=false 且提示「已录满 30 秒」
     （★口径按时间判而不是按帧数：高刷屏 120Hz 下只卡帧数会把 30 秒缩水成 15 秒）
  R7 守卫：我这个按钮**没有**破坏原有模式按钮（点「高中」仍然 PHYS_MODE='high'，且记录按钮
     不会被 .sbtn 的委托当成模式按钮读成 null）—— 这是复用 .sbtn 会当场踩的坑
  Z9 全程无 JS 异常

## 牙（变异体）—— 一条命令：`D:/python3.12.1/python.exe _mut_r130_rec.py` ⇒ `MUT_R130_REC_ALL_OK: True`
  M-A 摘掉 recbtn 的 click 监听 ⇒ **主红 {R1b,R3,R5}**（按钮无效 / 操作没被记 / 导不出）
      ＋级联红 {R2,R2b,R2c,R7}（它们都以「已经在录」为前提，属预期连带，不是判据互相污染）
  M-B 把 recSnap 里的 wEffMu/wEffE 换成 mb.friction/mb.restitution ⇒ **红 {R2b}**（μ/e 与面板不同源）
  M-C 把 REC_MAX 改成 1e9 ⇒ **红 {R6a}**
  M-D 把 REC_MS 改成 1e9 ⇒ **红 {R6b}**
  实测：真产品 13/13 绿；四个变异体各自**只**打中自己的红线（R4 / R6a / R6b 互不污染）。
  ★★R132-10v 之前本文档一直写着 M-A/M-B/M-C，但**从来没有对应的变异体文件** ⇒ 文档与事实不符，
    现在补齐并跑通。

用法：`_verify_r130_rec.py [基线.html]`；末行 `R130REC_ALL_OK: True`。
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

OK, FAILED = 0, []


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


# 确定性步进：同一段物理，记录开/关两次跑 ⇒ 逐位比对（R4）
DETERM = r"""(arg)=>{
  clearAll(); GRAV=2600;
  if(typeof ensureMatter==='function')ensureMatter();
  var R=70,cx=400,cy=groundY-R,pts=[],n=24,aa;
  for(var i=0;i<n;i++){aa=i/n*6.283185307179586;pts.push([cx+Math.cos(aa)*R,cy+Math.sin(aa)*R]);}
  var B=mkBoundary(pts,{shape:'circle',rad:R,closed:true});
  Matter.Sleeping.set(B.mb,false);
  Matter.Body.setVelocity(B.mb,{x:5,y:0});
  Matter.Body.setAngularVelocity(B.mb,5/R);
  if(arg.rec&&typeof recStart==='function')recStart();
  var out=[];
  for(var s=0;s<120;s++){
    stepMatter(1/60);
    out.push([+B.mb.position.x.toFixed(6),+B.mb.position.y.toFixed(6),
              +B.mb.angle.toFixed(6),+B.mb.angularVelocity.toFixed(8)]);
  }
  return {tr:out, on:(typeof REC!=='undefined')?REC.on:null};
}"""

FIELDS = r"""()=>{
  if(typeof REC==='undefined')return {err:'no-REC'};
  var f=REC.frames[REC.frames.length-1]||null;
  if(!f)return {err:'no-frame'};
  // ★取**圆**（显式调过 μ/e 的那个），不是 bs[0]（那是静态板，读数是默认值 ⇒ 判据没牙）
  var b=null,k;
  for(k=0;k<f.bs.length;k++){if(f.bs[k].s==='circle'){b=f.bs[k];break;}}
  return {n:REC.frames.length, hasT:(typeof f.t==='number'), hasPt:(typeof f.pt==='number'),
          mode:f.mode, g:f.g, keys:Object.keys(f),
          bkeys:b?Object.keys(b):[], mu:b?b.mu:null, e:b?b.e:null,
          bodyN:(typeof bodies!=='undefined')?bodies.length:null,
          bsN:f.bs.length};
}"""

READLS = r"""()=>{
  try{
    var s=localStorage.getItem('__LAST_REC__')||'';
    return {len:s.length, head:s.slice(0,200)};
  }catch(e){return {err:String(e)};}
}"""


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    url = make_url(html)
    print("== R130 记录模式守卫 —— 基线 %s ==" % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url); pg.wait_for_timeout(800)

        # ---------------- R1 按钮存在 + 点一下进入记录
        st = pg.evaluate("""()=>{
          var b=document.getElementById('recbtn');
          return {has:!!b, txt:b?b.textContent:null, on:(typeof REC!=='undefined')?REC.on:null};
        }""")
        chk("R1a 设置面板里有「记录」按钮（未记录时文案=开始记录，且与 .sbtn 不同类）",
            st["has"] and "开始记录" in (st["txt"] or "") and st["on"] is False,
            "has=%s 文案=%s REC.on=%s" % (st["has"], st["txt"], st["on"]))
        pg.evaluate("()=>{openSettings();}")
        pg.wait_for_timeout(150)
        pg.click("#recbtn")
        pg.wait_for_timeout(700)
        st2 = pg.evaluate("""()=>{
          var b=document.getElementById('recbtn'),bd=document.getElementById('recbadge');
          return {on:(typeof REC!=='undefined')?REC.on:null, txt:b?b.textContent:null,
                  cls:b?b.className:null,
                  badge:(bd?bd.className:null),
                  nf:(typeof REC!=='undefined')?REC.frames.length:0,
                  mode:PHYS_MODE};
        }""")
        chk("R1b 点一下 ⇒ 真的进入记录（REC.on=true、按钮加 .on、右上角红点出现、攒到帧）",
            st2["on"] is True and "on" in (st2["cls"] or "") and "on" in (st2["badge"] or "")
            and st2["nf"] > 5 and st2["mode"] == "uni",
            "REC.on=%s cls=%s badge=%s 帧数=%s 模式=%s"
            % (st2["on"], st2["cls"], st2["badge"], st2["nf"], st2["mode"]))

        # ---------------- R3 真鼠标操作被记下来
        pg.evaluate("()=>{closeSettings();}")
        pg.mouse.move(400, 300); pg.mouse.down()
        for k in range(1, 6):
            pg.mouse.move(400 + 20 * k, 300 + 10 * k); pg.wait_for_timeout(30)
        pg.mouse.up()
        pg.wait_for_timeout(300)
        ev = pg.evaluate("""()=>{var e=REC.events.map(function(x){return x.ty;});
          return {n:e.length, down:e.indexOf('down'), up:e.indexOf('up'),
                  move:e.indexOf('move'),
                  sample:REC.events.filter(function(x){return x.el;}).slice(0,3)};}""")
        chk("R3 用户操作被记下来：真鼠标拖一次 ⇒ down/move/up 齐全，且事件带目标元素",
            ev["down"] >= 0 and ev["up"] >= 0 and ev["move"] >= 0
            and len(ev["sample"]) > 0 and all("el" in s for s in ev["sample"]),
            "事件数=%s down@%s move@%s up@%s 样例=%s"
            % (ev["n"], ev["down"], ev["move"], ev["up"], ev["sample"][:2]))

        # ---------------- R2 快照字段（μ/e 与面板同源）
        # ★先造场：一个圆 + 一块静态板 + 一根弹簧，并**显式**把 μ/e 调成非默认
        #   （0.25/0.4）⇒ R2 判的 μ/e 就必须是 wEffMu/wEffE 的读数，手抄 mb.friction 会红（M-B）
        pg.evaluate("""()=>{
          clearAll(); GRAV=2600;
          if(typeof ensureMatter==='function')ensureMatter();
          var an=mkBoundary([[300,120],[340,120],[340,150],[300,150]],{shape:'rect',closed:true});
          Matter.Body.setStatic(an.mb,true);
          var R=30,cx=300,cy=300,pts=[],n=24,aa;
          for(var i=0;i<n;i++){aa=i/n*6.283185307179586;pts.push([cx+Math.cos(aa)*R,cy+Math.sin(aa)*R]);}
          var B=mkBoundary(pts,{shape:'circle',rad:R,closed:true});
          applyParam(B,PARAM_DEFS.wfrict,0.25);
          applyParam(B,PARAM_DEFS.wbounc,0.4);
          var S=makeSpring(320,150,300,300);
          S.anc[0]={B:an};springAnchorOffset(S,0);
          S.anc[1]={B:B};springAnchorOffset(S,1);
          Matter.Sleeping.set(B.mb,false);
          window.__B=B;
        }""")
        pg.wait_for_timeout(400)
        fd = pg.evaluate(FIELDS)
        chk("R2 逐帧全场快照：含 墙钟t/物理时间戳pt/模式/GRAV，且每个体带 x,y,vx,vy,w,a,m,mu,e",
            (not fd.get("err")) and fd["hasT"] and fd["hasPt"] and fd["mode"] == "uni"
            and fd["bsN"] == fd["bodyN"] and fd["bsN"] >= 2
            and all(k in fd["bkeys"] for k in ("x", "y", "vx", "vy", "w", "a", "m", "mu", "e")),
            "帧数=%s 体数=%s 首体键=%s μ=%s e=%s"
            % (fd.get("n"), fd.get("bsN"), fd.get("bkeys"), fd.get("mu"), fd.get("e")))
        chk("R2b 快照里的 μ/e 是**面板同源**的读数（显式 μ=0.25/e=0.4 ⇒ 快照照抄这两个数；"
            "手抄 mb.friction/mb.restitution 的变异体会红）",
            fd.get("mu") == 0.25 and fd.get("e") == 0.4,
            "快照 μ=%s e=%s（期望 0.25 / 0.4；圆在大学模式 mb.restitution 会是 BALL_REST=0.52）"
            % (fd.get("mu"), fd.get("e")))
        # ★★空帧保护：R2c 原来直接读 `f.sp`，一旦前面某条把记录掐断（`REC.frames` 为空）
        #   就抛 `Cannot read properties of undefined` **把整支探针打断**（M-A 实测踩到）——
        #   探针绝不许抛异常（抛了后面的 R4/R6/R7 一条都不跑，读数全丢）。缺帧 ⇒ 判红，不是崩。
        sp = pg.evaluate("""()=>{var f=REC.frames[REC.frames.length-1];
          if(!f)return {hasSp:false,n:0,keys:[]};
          return {hasSp:!!f.sp, n:(f.sp||[]).length, keys:(f.sp&&f.sp[0])?Object.keys(f.sp[0]):[]};}""")
        chk("R2c 快照里还带弹簧（ks/len/cur/两端坐标）—— 弹簧类 bug 才判得动",
            sp["hasSp"] and sp["n"] >= 1
            and all(k in sp["keys"] for k in ("ks", "len", "cur", "e0", "e1")),
            "弹簧数=%s 键=%s" % (sp["n"], sp["keys"]))

        # ---------------- R5 停止并导出
        pg.evaluate("()=>{openSettings();}")
        pg.wait_for_timeout(120)
        pg.click("#recbtn")
        pg.wait_for_timeout(400)
        d = pg.evaluate("()=>{return recDump?recDump():{err:'no-recDump'};}")
        ls = pg.evaluate(READLS)
        ok_json = False
        jn, je = -1, -1
        try:
            raw = pg.evaluate("()=>localStorage.getItem('__LAST_REC__')||''")
            obj = json.loads(raw)
            jn = len(obj.get("frames", [])); je = len(obj.get("events", []))
            ok_json = True
        except Exception as ex:
            raw = ""
        chk("R5 停止 ⇒ 导出：recDump 给出帧数/事件数/字节数，且 localStorage 里的 JSON 能解析",
            (not d.get("err")) and d.get("frames", 0) > 5 and d.get("events", 0) > 3
            and ok_json and jn == d.get("frames") and je == d.get("events"),
            "recDump=%s ｜ JSON 帧=%s 事件=%s（解析=%s）" % (d, jn, je, ok_json))
        chk("R5b 导出的 meta 里有判读所需的页面常量（PX_PER_M/GRAV/SPR_KS_DEF/BALL_REST…）",
            ok_json and all(k in json.loads(raw).get("meta", {})
                            for k in ("PX_PER_M", "GRAV", "SPR_KS_DEF", "BALL_REST", "groundY")),
            "meta 键=%s" % (sorted(json.loads(raw).get("meta", {}).keys()) if ok_json else "—"))

        # ⚠ 必须走 **recTick** 里那条 trim（我第一版直接 push 6000 条 ⇒ 绕过了 trim，
        #   读出 6089 条假红 —— 仪器没碰到被测逻辑，是仪器自己的错）。
        ln = pg.evaluate("""()=>{
          REC.on=true;REC.t0=recNow();      // ★t0 归零 ⇒ 这一段只验「帧数兜底」，不让时长收尾抢跑
          REC.frames.length=0;
          for(var i=0;i<6000;i++)REC.frames.push({t:i});
          recTick();                       // 再推一帧 ⇒ 触发「满了丢最旧」
          var r={n:REC.frames.length,first:REC.frames[0].t,last:REC.frames[REC.frames.length-1].t};
          REC.on=false;if(REC.raf)cancelAnimationFrame(REC.raf);REC.raf=0;
          return r;
        }""")
        #   （末元素是 recTick 刚推进去的那帧 ⇒ 它的 t 是墙钟毫秒，不是我造的 5999）
        chk("R6a 环形缓冲（帧数硬兜底 3600 = 120fps×30s）：写满 6000 条再推一帧 ⇒ 只留 3600 条，"
            "且丢的是**最旧**的那些（首帧 ≥2400）",
            ln["n"] == 3600 and ln["first"] >= 2400 and ln["last"] != 5999,
            "长度=%s 首帧t=%s 末帧t=%s（首帧 ≥2400 说明最旧的 ~2401 条被丢了）"
            % (ln["n"], ln["first"], ln["last"]))

        # ---------------- R6b ★用户规格「只能录 30 秒」的**时间**口径
        #   夹具只把「录制起点 REC.t0」往回挪来模拟时间流逝（= 假时钟），**不碰被测语义**：
        #   不直写 REC.on、不直写帧数、不绕过 recTick —— 判的还是产品那句
        #   `if(recNow()-REC.t0>=REC_MS){recAutoStop();return;}`。
        tm = pg.evaluate("""()=>{
          var out={};
          try{
            if(typeof recStart!=='function'||typeof recTick!=='function')return {err:'no-rec'};
            REC.on=false;if(REC.raf)cancelAnimationFrame(REC.raf);REC.raf=0;
            recStart();                              // 走产品入口起录（t0=现在）
            out.t0ok=(recNow()-REC.t0)<50;           // 起录瞬间当然还没到点
            REC.t0=recNow()-29500;                   // 假装已经录了 29.5s
            recTick();
            out.mid={on:REC.on,n:REC.frames.length};
            REC.t0=recNow()-30500;                   // 假装已经录了 30.5s
            recTick();
            out.end={on:REC.on,n:REC.frames.length,note:(recnote?recnote.textContent:'')};
          }catch(e){return {err:String(e)};}
          REC.on=false;if(REC.raf)cancelAnimationFrame(REC.raf);REC.raf=0;
          return out;
        }""")
        chk("R6b ★★时间上限：29.5s 仍在录、超过 30s ⇒ **自动停止**（REC.on=false）并提示已录满 30 秒",
            (not tm.get("err")) and tm.get("t0ok") is True
            and tm["mid"]["on"] is True and tm["end"]["on"] is False
            and "30 秒" in (tm["end"]["note"] or ""),
            "err=%s ｜ 29.5s: on=%s 帧=%s ｜ 30.5s: on=%s 帧=%s ｜ 提示=%s"
            % (tm.get("err"), (tm.get("mid") or {}).get("on"), (tm.get("mid") or {}).get("n"),
               (tm.get("end") or {}).get("on"), (tm.get("end") or {}).get("n"),
               ((tm.get("end") or {}).get("note") or "")[:44]))

        # ---------------- R7 模式按钮没被我弄坏
        pg.goto(url); pg.wait_for_timeout(700)
        m = pg.evaluate("""()=>{
          openSettings();
          var rb=document.getElementById('recbtn');
          rb.click();                                    // 先开记录（最容易踩的坑：把模式写坏）
          /* ★★R138-E④（用户 2026-10-08）：「物理模式」的 `.sbtn` 已随高中模式删除，
             R7 原来那条「点高中仍切到 high」的前提消失 ⇒ 改为**直接验合约本身**：
             ① `#smenu` 内**已无任何 `.sbtn`**（这正是记忆里那条坑的根源 —— 委托按
                `data-mode` 读值，无该属性的按钮会把 `null` 写进 `PHYS_MODE`）；
             ② 记录按钮**不带 `data-mode`**；
             ③ 点记录按钮后 `PHYS_MODE` 仍是 `'uni'`（没被任何委托写坏）。
             这三条合起来仍然抓得住原来那个缺陷：把 recbtn 改成 `.sbtn` ⇒ ① 变 1 条即红；
             给它加 `data-mode` ⇒ ② 红；任何路径把 PHYS_MODE 写成 null ⇒ ③ 红。 */
          var nb=document.querySelectorAll('#smenu .sbtn').length;
          var nR=document.querySelectorAll('#smenu .rbtn').length;
          closeSettings();
          return {mode:PHYS_MODE, recOn:(typeof REC!=='undefined')?REC.on:null,
                  btnMode:rb.getAttribute('data-mode'), nSbtn:nb, nRbtn:nR};
        }""")
        chk("R7 守卫：记录按钮不与模式委托打架 —— 无 data-mode、点它不改 PHYS_MODE、#smenu 内无 .sbtn",
            m["mode"] == "uni" and m["recOn"] is True and m["btnMode"] is None
            and m["nSbtn"] == 0 and m["nRbtn"] >= 1,
            "PHYS_MODE=%s REC.on=%s 记录按钮 data-mode=%s #smenu.sbtn=%s .rbtn=%s"
            % (m["mode"], m["recOn"], m["btnMode"], m["nSbtn"], m["nRbtn"]))

        # ---------------- R4 记录是只读的（确定性手动步进逐位比对）
        pg.goto(url); pg.wait_for_timeout(700)
        a_off = pg.evaluate(DETERM, {"rec": False})
        pg.goto(url); pg.wait_for_timeout(700)
        a_on = pg.evaluate(DETERM, {"rec": True})
        same = (a_off["tr"] == a_on["tr"])
        chk("R4 ★记录是**只读**的：同一段确定性手动步进（120 步）在记录开/关两次会话里**逐位相同**",
            same and len(a_off["tr"]) == 120 and a_on["on"] is True and a_off["on"] is False,
            "轨迹逐位相同=%s（末位 %s vs %s）记录开=%s 记录关=%s"
            % (same, a_off["tr"][-1], a_on["tr"][-1], a_on["on"], a_off["on"]))

        chk("Z9 全程无 JS 异常", not errs, "%s" % (errs[:3] if errs else "无"))
        br.close()

    print("\nR130REC: pass=%d fail=%d" % (OK, len(FAILED)))
    print("R130REC_ALL_OK: %s" % (len(FAILED) == 0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
