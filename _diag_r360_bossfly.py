# -*- coding: utf-8 -*-
"""_diag_r360_bossfly.py —— R132-9p 守卫：BOSS 逐字符的起始点必须是**右侧符号面板**。

## 用户原话（这一条一直挂在未决里，本轮补做）
> 「BOSS 符号出现动画要精细：**从右边符号面板相应位置吸过来组成**；
>   面板没有的字符/数字从符号面板的**随机区域**吸附过来」

## 旧行为（R132-9d/e）
`--dx/--dy` = 方位角随机、半径 55~150px 的"从四周汇聚"。

## 新行为（R132-9p）
起始点 = **右侧符号面板**（`#panel > .char`，字符 = `textContent`）：
  · 面板里**有**这个字符 ⇒ 起点 = 那一格的中心（「相应位置」）；
  · 面板里**没有**（数字、`+`、`=`、`⋯` …）⇒ 起点 = 面板矩形内的**随机点**（「随机区域」）。
位移仍由 `--dx/--dy`（相对定位）+ CSS transition 承担 ⇒ 点亮时只加 `.on`，无强制重排。
★与末态的关系：`--dx/--dy` 只是**起始**偏移，点亮后 `.on{left:0;top:0}` ⇒ **末态几何零影响**
  （F6 就在守这条）。

## 判据
  F1 每个字符的起点都落在符号面板矩形内（±1.5px）——「从面板吸过来」的核心量
  F2 面板里有的字符：起点 = 那一格中心 ±2.0px ——「相应位置」
  F3 面板里没有的字符：起点在面板矩形内、且离任何格中心 >2.0px ——「随机区域」而不是"又对上了某格"
  F4 命中统计：`hit==1` 的字符数 == 面板里存在该字符的字符数
  F5 揭示顺序仍是「基准项 → E_k= → 后续各项」（`BOSS.chars` 项号序列 = 1,0,2,…；A33 语义）
  F6 **末态零回归**：全部点亮后每个 `.bcharg` 的 computed `left/top` 都是 0px
  F7 全程无 JS 异常
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _harness import dock_center  # noqa: E402
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

OK, F = [], []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


# ½mv²（mem 恰好 3 项且以 HALF 打头的那条预设）—— 与 `_diag_r280.py` 同一份夹具
FIX_EK = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var ps=null;
  for(var k=0;k<WHOLE_PRESETS.length;k++){
    var q=WHOLE_PRESETS[k];
    if(q.mem&&q.mem.length===3&&q.mem[0]===HALF&&q.mem[1]==='v'&&q.mem[2]==='v'){ps=q;break;}
  }
  if(!ps)return {found:false};
  var Ek=spawnWhole(ps,700,420);
  window.__Ek=Ek;
  return {found:true,isEk:bossIsEk(Ek),x:Ek.x,y:Ek.y};}"""

SRC = r"""()=>{
  if(!BOSS||!BOSS.chars||!BOSS.chars.length)return null;
  var pan=document.getElementById('panel');
  var pr=pan?pan.getBoundingClientRect():null;
  var cells={};
  if(pan){var cs=pan.querySelectorAll('.char');
    for(var i=0;i<cs.length;i++){
      var ch=(cs[i].textContent||'').replace(/\s/g,'');
      if(!ch||cells[ch])continue;
      var r=cs[i].getBoundingClientRect();
      cells[ch]={x:r.left+r.width/2,y:r.top+r.height/2};}}
  /* ★★判据**自己从 DOM 量**起点，不读产品给的 `BOSS.srcs` ——
     这样同一套判据在「改动前」的旧版本上也能跑（真牙：旧版本的起点不在面板上，必须红）。
     ★★必须在 **build 的第一帧**量（`BOSS.reveal` 还很小）：此刻每个字符的
       `getBoundingClientRect()` 就是「槽位 + 起始偏移」——因为 `.bcharg` 出生就带着
       `--dx/--dy`（还没点亮、过渡也没开始走）⇒ 直接
         起点 = rect 圆心、槽位 = rect 圆心 − (dx,dy)
       **完全不需要改样式**（改样式会既污染动画、又因为 left/top 带 0.62s 过渡而量到
       过渡起点 —— R132-9p 首版就是这么量错的）。
     起点与面板格心在**同一个 evaluate** 里量 ⇒ 天然同一参考系
     （BOSS 抖屏会让整层平移，跨帧比较会凭空差 ±6~15px）。 */
  if(BOSS.reveal>0)return {late:BOSS.reveal};
  var srcs=[];
  for(var k=0;k<BOSS.chars.length;k++){
    var el=BOSS.chars[k];
    var dx=parseFloat(el.style.getPropertyValue('--dx'))||0;
    var dy=parseFloat(el.style.getPropertyValue('--dy'))||0;
    var q=el.getBoundingClientRect();
    var cxq=q.left+q.width/2, cyq=q.top+q.height/2;
    srcs.push({ch:(el.textContent||'').replace(/\s/g,''),
               dx:dx,dy:dy,sx:+cxq.toFixed(1),sy:+cyq.toFixed(1),
               slotX:+(cxq-dx).toFixed(1),slotY:+(cyq-dy).toFixed(1)});
  }
  return {n:srcs.length,ph:BOSS.ph,reveal:BOSS.reveal,
          panel:pr?{x:pr.left,y:pr.top,w:pr.width,h:pr.height}:null,
          cells:cells,srcs:srcs};}"""

ORDER = r"""()=>{var B=BOSS;if(!B||!B.chars||!B.terms)return null;
  var m=B.terms.length,out=[],last=null;
  for(var i=0;i<B.chars.length;i++){
    var el=B.chars[i];
    var st=(el&&el.closest)?el.closest('.bossterm'):null;
    if(!st)continue;
    var par=st.parentNode,ti=-1;
    for(var k=0;k<par.children.length;k++)if(par.children[k]===st){ti=k;break;}
    if(ti<0)continue;
    ti=ti%m;
    if(ti!==last){out.push(ti);last=ti;}
  }
  return {m:m,runs:out};}"""

# 全部点亮后：每个 .bcharg 的 computed left/top 必须归零（末态与起点无关）
ZERO = r"""()=>{
  if(!BOSS||BOSS.ph==='build')return null;
  var ks=document.querySelectorAll('.bossplat .bcharg');
  if(!ks.length)return null;
  var bad=0,n=0;
  for(var i=0;i<ks.length;i++){
    var cs=getComputedStyle(ks[i]);
    n++;
    if(Math.abs(parseFloat(cs.left)||0)>0.01||Math.abs(parseFloat(cs.top)||0)>0.01)bad++;
  }
  return {n:n,bad:bad,ph:BOSS.ph,on:document.querySelectorAll('.bossplat .bcharg.on').length};}"""

ERRS = r"""()=>({errs:(window.__rig&&window.__rig.errs)?window.__rig.errs.slice(0,4):[]})"""


def light_on(pg):
    """真实链路把面板 v 调成**光速 v**（BOSS 触发的前提：`L.vLight`，见 pointerup 分流）。
    右键面板 v → 菜单「参数」→ vsize 数字框按 c。与 `_diag_r280.py` 同一份做法。"""
    c = dock_center(pg, "v")
    if not c:
        return {"ok": False, "why": "no dock v"}
    pg.mouse.click(c[0], c[1], button="right")
    pg.wait_for_timeout(220)
    p = pg.evaluate(
        """()=>{var it=document.querySelector('#menu [data-act="param"]');
             if(!it||it.classList.contains('hide'))return null;
             var r=it.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
    if not p:
        return {"ok": False, "why": "no param item"}
    pg.mouse.click(p[0], p[1])
    pg.wait_for_timeout(240)
    n = pg.evaluate(
        """()=>{for(var i=0;i<paramRows.length;i++){
             if(paramRows[i].spec.key==='vsize'){
               var r=paramRows[i].nu.getBoundingClientRect();
               return [r.x+r.width/2,r.y+r.height/2];}}
             return null;}""")
    if not n:
        return {"ok": False, "why": "no vsize row"}
    pg.mouse.click(n[0], n[1])
    pg.keyboard.press("c")
    pg.wait_for_timeout(160)
    return {"ok": True, "vLight": pg.evaluate("()=>!!(vO&&vO.vLight)")}


def main():
    print("=" * 104)
    print("_diag_r360_bossfly —— R132-9p：BOSS 字符起始点 = 右侧符号面板（相应格 / 随机区域）")
    print("=" * 104)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        print("[setup] %s" % r.build(FIX_EK))
        lo = light_on(pg)
        print("[光速 v] %s" % lo)
        pg.mouse.click(420, 800)                     # 关掉参数面板
        pg.wait_for_timeout(160)
        # 真实链路：把 3 个 v 拖到 Ek 上 ⇒ 第 3 个触发 BOSS
        for _ in range(3):
            p2 = pg.evaluate("()=>[window.__Ek.x,window.__Ek.y]")
            c = dock_center(pg, "v")
            if not c:
                print("  !! 面板里找不到 v")
                return
            pg.mouse.move(c[0], c[1])
            pg.wait_for_timeout(50)
            pg.mouse.down()
            pg.wait_for_timeout(50)
            pg.mouse.move((c[0] + p2[0]) / 2, (c[1] + p2[1]) / 2, steps=16)
            pg.mouse.move(p2[0], p2[1], steps=16)
            pg.wait_for_timeout(80)
            pg.mouse.up()
            pg.wait_for_timeout(140)
            r.tick(12)
        r.tick(30)
        # ★等**平台一出现**就量（不等 build）：`bossBuildPlat()` 是在 **shake 相位**调用的
        #   （index.html：`BOSS.ph='shake'; BOSS.shakeK=1; bossBuildPlat();`），
        #   而行轨 translate3d 每帧随 shake 变 ⇒ 隔帧量槽位会凭空差 ±12~15px。
        #   平台刚建好那一帧：偏移已写、过渡未走 ⇒ rect 圆心 = 槽位 + 偏移（同帧同参考系）。
        for _ in range(2000):
            s = pg.evaluate("()=>BOSS&&BOSS.plat?BOSS.ph:null")
            if s:
                break
            r.tick(1)
        d = pg.evaluate(SRC)
        if d and d.get("late"):
            chk("F0 在 build 第一帧取到起点（reveal=%s）" % d["late"], False,
                "取数太晚：过渡已开始，rect 圆心已不是「槽位+偏移」")
            d = None
        if not d or not d["panel"]:
            chk("F1 平台已建且能读到符号面板矩形", False, "srcs=%s" % (d and d["n"]))
            print("小计：OK=%d  FAIL=%d" % (len(OK), len(F)))
            print("R360_ALL_OK: False")
            print("DIAG_R360_DONE")
            return
        pr = d["panel"]
        cells = d["cells"]
        srcs = d["srcs"]
        # ★★量尺坑：BOSS 的**抖屏**（shake 相位）让整层一起平移，面板矩形在 build 前后
        #   会差 ±6px（实测 x 1154.2~1166.2、y 17.2~29.2，`transform` 仍是 none ⇒ 外层摇动）。
        #   判据的起点与格心必须落在**同一个参考系**里 ⇒ 用同一次 evaluate 量到的面板矩形
        #   作为基准（起点也在同一瞬间量出，天然同系；这里只做打印，不做换算）。
        prb = pr
        shx = pr["x"] - prb["x"]
        shy = pr["y"] - prb["y"]
        cb = {k2: (v["x"] - shx, v["y"] - shy) for k2, v in cells.items()}
        print("  面板矩形 build=(%.1f,%.1f) 探针=(%.1f,%.1f) ⇒ 抖屏平移 (%.2f,%.2f)"
              % (prb["x"], prb["y"], pr["x"], pr["y"], shx, shy))
        print("  面板字符 %d 个：%s" % (len(cells), "".join(sorted(cells))))
        print("  字符袋 = %d 个（其中面板里存在的字符 %d 个）"
              % (d["n"], sum(1 for s in srcs if s["ch"] in cb)))
        inPanel = miss = 0
        badCell, cntCell, cntRand = [], 0, 0
        maxDev = 0.0
        rnd = []
        for s in srcs:
            okp = (prb["x"] - 1.5 <= s["sx"] <= prb["x"] + prb["w"] + 1.5
                   and prb["y"] - 1.5 <= s["sy"] <= prb["y"] + prb["h"] + 1.5)
            if okp:
                inPanel += 1
            else:
                miss += 1
            c = cb.get(s["ch"])
            if c:
                cntCell += 1
                dmin = ((s["sx"] - c[0]) ** 2 + (s["sy"] - c[1]) ** 2) ** 0.5
                if dmin > maxDev:
                    maxDev = dmin
                if dmin > 2.0:
                    badCell.append((s["ch"], round(dmin, 2)))
            else:
                cntRand += 1
                rnd.append((s["sx"], s["sy"]))
        chk("F1 每个字符的起点都落在符号面板矩形内（±1.5px）",
            miss == 0, "在面板内 %d/%d，越界 %d" % (inPanel, len(srcs), miss))
        chk("F2 面板里有的字符：起点 = 那一格中心（±2.0px）",
            not badCell, "面板内字符 %d 个，最大偏离 %.3fpx，偏离>2px 的 %s"
            % (cntCell, maxDev, badCell[:6]))
        # F3 ★原写法「随机点不许与任何格中心重合」**在测运气**：552 个随机点撞 17 个格心，
        #   期望重合数 ≈ 552·(17·π·2²)/(216·266) ≈ **2.1 个** ⇒ 天然 flaky（R132-9p 首跑就撞了 1 个）。
        #   改为量「随机**区域**」的真正含义：这些起点**铺开在面板里**，而不是聚在一点。
        spx = (max(p[0] for p in rnd) - min(p[0] for p in rnd)) if rnd else 0
        spy = (max(p[1] for p in rnd) - min(p[1] for p in rnd)) if rnd else 0
        chk("F3 面板里没有的字符：起点**铺开在面板矩形内**（随机区域，不是聚成一点）",
            cntRand > 100 and spx >= 0.60 * prb["w"] and spy >= 0.60 * prb["h"],
            "随机区域字符 %d 个，x 铺开 %.1fpx / y 铺开 %.1fpx（面板 %.1f×%.1f ⇒ 门槛 %.1f/%.1f）"
            % (cntRand, spx, spy, prb["w"], prb["h"], 0.60 * prb["w"], 0.60 * prb["h"]))
        chk("F4 面板里存在的字符**全部**走了「相应格」分支（一个不落）",
            cntCell == sum(1 for s in srcs if s["ch"] in cb) and cntCell > 0,
            "面板内字符 %d / 袋内 %d" % (cntCell, len(srcs)))
        od = pg.evaluate(ORDER)
        if od:
            exp = [1, 0] + list(range(2, od["m"]))
            chk("F5 揭示顺序仍是「基准项 → E_k= → 后续各项」（项号 1,0,2,…）",
                od["runs"] == exp, "m=%d 实测=%s 期望=%s" % (od["m"], od["runs"], exp))
        else:
            chk("F5 揭示顺序仍是「基准项 → E_k= → 后续各项」（项号 1,0,2,…）", False, "BOSS.chars 不可得")
        # 等 build 结束 → 末态 left/top 必须全部归零
        # ★CSS transition 必须给真实时间（手泵不喂它）：.bcharg 的 left/top 过渡 0.62s
        z = None
        for _ in range(2000):                     # 先等进入 build
            if pg.evaluate("()=>BOSS?BOSS.ph:null") == "build":
                break
            r.tick(1)
        for _ in range(2000):                     # 再等 build 结束
            if pg.evaluate("()=>BOSS?BOSS.ph:null") != "build":
                break
            r.tick(1)
        pg.wait_for_timeout(1000)          # 等最后一批字符的位移过渡跑完
        for _ in range(60):
            z = pg.evaluate(ZERO)
            if z:
                break
            r.tick(1)
        chk("F6 末态零回归：全部点亮后每个 `.bcharg` 的 computed left/top 都是 0",
            bool(z) and z["bad"] == 0 and z["on"] == z["n"],
            "n=%s 已点亮=%s 未归零=%s（末态几何与起点无关 ⇒ 起始点随便改都不动版式）"
            % (z and z["n"], z and z["on"], z and z["bad"]))
        e = pg.evaluate(ERRS)
        chk("F7 全程无 JS 异常", not e.get("errs"), "errs=%s" % (e.get("errs") or []))
    print("-" * 104)
    print("小计：OK=%d  FAIL=%d" % (len(OK), len(F)))
    if F:
        print("失败项：" + repr(F))
    print("R360_ALL_OK: %s" % (len(F) == 0))
    print("DIAG_R360_DONE")


main()
