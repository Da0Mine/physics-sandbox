# -*- coding: utf-8 -*-
"""_verify_r132_10u_rec.py —— R132-10u 在册守卫：录屏快照「可定位 + 可重放 + 30 秒限时」。

## 来源（用户 2026-10-06 原话）
「那个 bug 记录的功能是不是现在没有详细记录整个事件的快照？补齐一下，免得以后这边又放不了，
  导出的文件要能精确定位问题，并且能直接重放整个过程，并且对快照时间增加限时，只能录 30 秒的内容」

## 改前的三个真缺口（都在源码里核过）
1. **录屏从半路开始**：`recTick` 用环形缓冲 `while(frames.length>REC_MAX) frames.shift()`
   ⇒ 一旦超过上限，**首帧（初始态）被丢掉** ⇒ 拿到的 JSON 没有起点，**无法重放整个过程**。
2. **「90 秒」名不副实**：`REC_MAX=5400` 的注释写 `// 90s @60fps`，但 rAF 在高刷屏是 120Hz
   ⇒ 实际只有 45 秒。**帧数上限 ≠ 时长上限** —— 这正是「加限时」这件事必须先按时间判的原因。
3. **快照缺「物理身份」**：逐帧只记体心/速度/角速度/质量/μ/e + 几何顶点，**没有**
   `B.mem`（公式记忆）/ `B.mMul`（质量倍率 —— 场力 `a=E_FIELD_ACC·(q/q_ref)·(E/E_ref)/(m/m_ref)`
   用的就是它）/ `B.wFrict`（用户调过 μ 的体走**自算库仑摩擦**那条独立路径）/ 半径 / 稳定名
   ⇒ 复现时无法判断「这个 W 体到底是什么」，只能靠几何反推。

## 修法（R132-10u）
- `REC_MS=30000`（**按时长判停**，到点 `recAutoStop()`）；`REC_MAX=3600` 降级成帧数硬兜底。
- 新增 `REC.init` = 起点**完整**快照（`recSnap(true)`），环形缓冲永远丢不到它。
- `recSnap(true)` 给 W 体补 `mem/mMul/muf/rad/nm/shp/ptsF`，**逐帧不记**（体积护栏）。
- `recPayload()`：`v:2` + `init` + `dropped` + `env`（版本/UA/DPR/视口/UI 模式/工具态/计数）。

## 判据（末态 + 绝对量；V0 前提门防空转）
  V0  前提：真鼠标拖出的确实是 W 体（否则后面全是空转）
  V1  常量口径：`REC_MS===30000` ∧ `REC_MAX===3600`（改前 `REC_MS` 根本不存在）
  V2  起点快照含重建必需字段：`recSnap(true)` 里该体有 mMul/muf/shp，且 ptsF 长度 === pts 长度
  V3  **体积护栏**：`recSnap()`（逐帧）里该体**不含** mMul/muf/ptsF/mem（重字段不许逐帧重复）
  V4  `recPayload()` 结构：`v===2` ∧ 有 `init`/`dropped` ∧ `env.ver` 非空 ∧ env 有 ua/dpr/iw/ih
  V5  `recStart()` 真的存下起点快照：`REC.init` 非空且有 `bs`，`REC.drop===0`
  V6  **30 秒到点自动停止**：把 `REC.t0` 拨到 31 秒前 + 推进 3 帧 ⇒ `REC.on===false`
      （改前没有时长判断 ⇒ 仍然在录 ⇒ 这条红）
  V7  全程无 pageerror
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
R = []


def chk(name, ok, detail=""):
    R.append((name, bool(ok), detail))
    print("%-6s %s   %s" % ("PASS" if ok else "FAIL", name, detail))


ARM = """()=>{
  toolTap('shape:rect','shape',function(){TOOL.shape='rect';});
  return {mode:TOOL.mode,shape:TOOL.shape};}"""

CONST = """()=>{
  return {ms:(typeof REC_MS!=='undefined')?REC_MS:null,
          max:(typeof REC_MAX!=='undefined')?REC_MAX:null,
          ver:(typeof REC_APP_VER!=='undefined')?REC_APP_VER:null};}"""

FULL = """()=>{
  var B=null,k=-1;
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];if(b&&!b.dead&&b.kind==='W'){B=b;k=i;break;}}
  if(!B)return {none:true,nb:bodies.length};
  /* 夹具**只搭场景**（等价于用户在面板里调过质量倍率与摩擦 μ），被测的是「产品是否把它记进快照」。
   * 本项目纪律「夹具绝不能替产品**填被测值**」——这里记不记、记成什么，全部由产品自己决定。 */
  B.mMul=2.5;B.wFrict=0.4;
  var full=recSnap(true),lite=recSnap();
  function pick(f){if(!f||!f.bs)return null;
    for(var j=0;j<f.bs.length;j++)if(f.bs[j].i===k)return f.bs[j];return null;}
  var o=pick(full),l=pick(lite);
  var has=function(x,nm){return !!x&&Object.prototype.hasOwnProperty.call(x,nm);};
  return {none:false,k:k,ws:B.wshape,npt:(B.pts||[]).length,
          full:{mMul:o?o.mMul:null,muf:o?o.muf:null,shp:o?o.shp:null,nm:o?o.nm:null,
                nptsF:(o&&o.ptsF)?o.ptsF.length:null},
          lite:{hasMuf:has(l,'muf'),hasMMul:has(l,'mMul'),
                hasPtsF:has(l,'ptsF'),hasMem:has(l,'mem')}};}"""

PAYLOAD = """()=>{
  var p=recPayload(),e=p.env||{},keys=0;
  for(var k in p.meta)keys++;
  return {v:p.v,hasInit:Object.prototype.hasOwnProperty.call(p,'init'),
          initNull:(p.init===null),dropped:p.dropped,
          ver:e.ver||null,ms:e.ms||null,
          hasUA:(typeof e.ua==='string'&&e.ua.length>0),hasDPR:(typeof e.dpr==='number'),
          hasIW:(typeof e.iw==='number'&&e.iw>0),hasIH:(typeof e.ih==='number'&&e.ih>0),
          nmeta:keys,hasFrames:Array.isArray(p.frames),hasEvents:Array.isArray(p.events)};}"""

START = """()=>{
  recStart();
  var o={on:REC.on,initNull:(REC.init===null),drop:REC.drop,
         nbs:(REC.init&&REC.init.bs)?REC.init.bs.length:null,
         hasMuf:(REC.init&&REC.init.bs)?REC.init.bs.some(function(b){
                 return Object.prototype.hasOwnProperty.call(b,'muf');}):null};
  recStop();
  return o;}"""

AUTOSTART = """()=>{
  recStart();
  var before=REC.on;
  REC.t0=recNow()-31000;            // 把起点拨到 31 秒前 ⇒ 下一帧就该判超时
  return {before:before,ms:(typeof REC_MS!=='undefined')?REC_MS:null};}"""

AFTER = """()=>{var o={on:REC.on,nf:REC.frames.length,ninit:(REC.init?1:0)};recStop();return o;}"""


def main():
    print("== _verify_r132_10u_rec  html=%s ==" % HTML)
    with Rig(HTML, viewport=(1400, 900)) as r:
        c = r.probe(CONST)
        chk("V1 常量口径：REC_MS===30000 ∧ REC_MAX===3600（改前 REC_MS 不存在）",
            c.get("ms") == 30000 and c.get("max") == 3600,
            "REC_MS=%s REC_MAX=%s APP_VER=%s" % (c.get("ms"), c.get("max"), c.get("ver")))

        # ------------------------------------------------------------ 拖出真 W 体
        arm = r.build(ARM)
        r.tick(2)
        pg = r.page
        pg.mouse.move(760, 250)
        pg.mouse.down()
        for i in range(1, 9):
            pg.mouse.move(760 + 120 * i / 8.0, 250 + 150 * i / 8.0)
            pg.wait_for_timeout(16)
        pg.mouse.up()
        pg.wait_for_timeout(120)
        r.tick(6)

        full = r.probe(FULL)
        chk("V0 前提：真鼠标拖出的确实是 W 体（否则后面全是空转）",
            arm.get("shape") == "rect" and not full.get("none"),
            "arm=%s nb=%s ws=%s" % (arm, full.get("nb"), full.get("ws")))

        # ------------------------------------------------------------ V2 / V3
        f = full.get("full") or {}
        g = full.get("lite") or {}
        chk("V2 起点快照含重建必需字段（mMul/muf/shp + ptsF 全量顶点）",
            f.get("mMul") == 2.5 and f.get("muf") == 0.4
            and f.get("shp") == full.get("ws") and f.get("nptsF") == full.get("npt")
            and (f.get("nptsF") or 0) > 0,
            "full=%s npt=%s" % (f, full.get("npt")))
        chk("V3 体积护栏：逐帧快照**不含**重字段（mMul/muf/ptsF/mem 一个都不许有）",
            all(g.get(k) is False for k in ("hasMuf", "hasMMul", "hasPtsF", "hasMem")),
            "lite=%s" % (g,))

        # ------------------------------------------------------------ V4
        p = r.probe(PAYLOAD)
        chk("V4 recPayload 结构：v=2 ∧ init/dropped 键在 ∧ env 有 ver/ua/dpr/iw/ih",
            p.get("v") == 2 and p.get("hasInit") and p.get("dropped") == 0
            and bool(p.get("ver")) and p.get("hasUA") and p.get("hasDPR")
            and p.get("hasIW") and p.get("hasIH")
            and p.get("hasFrames") and p.get("hasEvents") and p.get("nmeta", 0) >= 13,
            "%s" % {k: p.get(k) for k in ("v", "hasInit", "dropped", "ver", "ms", "nmeta", "hasUA")})

        # ------------------------------------------------------------ V5
        s = r.probe(START)
        chk("V5 recStart() 存下起点完整快照（REC.init 非空 ∧ 含 bs ∧ 带 muf ∧ drop=0）",
            s.get("on") is True and s.get("initNull") is False and (s.get("nbs") or 0) >= 1
            and s.get("hasMuf") is True and s.get("drop") == 0,
            "start=%s" % (s,))

        # ------------------------------------------------------------ V6
        a = r.probe(AUTOSTART)
        r.tick(3)
        af = r.probe(AFTER)
        chk("V6 30 秒到点**自动停止**（把 t0 拨到 31s 前 + 推 3 帧 ⇒ REC.on===false）",
            a.get("before") is True and af.get("on") is False,
            "before=%s ms=%s after=%s" % (a.get("before"), a.get("ms"), af))

        # ------------------------------------------------------------ V7
        gerr = r.errors().get("err")
        chk("V7 全程无 pageerror / 无 rig err",
            gerr is None and not r.pageerrors,
            "rig_err=%s pageerr_n=%d" % (gerr, len(r.pageerrors)))

    print("\n=== 汇总 ===")
    nf = [x for x in R if not x[1]]
    for n, ok, d in R:
        print("  %-6s %s" % ("PASS" if ok else "FAIL", n))
    print("\npass=%d fail=%d" % (len(R) - len(nf), len(nf)))
    print("R132_10U_REC_ALL_OK: %s" % (len(nf) == 0))


main()
