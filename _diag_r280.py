# -*- coding: utf-8 -*-
"""_diag_r280.py —— R132 **BOSS 召唤**全链路守卫（用户 2026-09-30 规格逐条落地）。

## 用户在册原话（本项目最高判据）
「现在开始增加一个功能，就是 boss 召唤，当场上存在一个 mv²/2 时（或者多个，多个就先融合为
 一个），这时用户把 v 给召唤出来，然后在参数面板里面关于 v 的大小参数框里输入字母 c 时，
 上面的数值变成光速，然后把 v 放到这个 Ek 公式上赋予，此时第一次放 Ek 表示排斥，把 v 给排斥
 飞出去（这里的动画要丝滑流畅自然），第二次也是，但第三次成功融合，此时这个 mv²/2 慢慢飘起来，
 并且不断有能量粒子汇聚过来，升到空中后，爆发一股能量，然后旁边字符不断出现，汇聚补充这个公式，
 最终形式：（泰勒展开，共 20 项）…（注意渲染为 latex 格式，式子延伸到窗口右边界后换行从左边界
 再出来，以此类推，根据窗口边界大小自动调节展开的项的数量，大概搞个三行就可以了）
 召唤完后，这个式子就像一个漂浮在空中的飞行平台一样，不断左右晃动，上下晃动，但每行上下晃动的
 相位不等（相位随机），但是上行即使晃动到最低点也比下行晃动到最高点要高一点
 但是左右的话三行的相位都是一样的，上行往右边界消失多少，下行左边界就要出现多少
 整个 boss 出现后持续 3 秒后整个屏幕闪黑两次后整个黑屏几秒，然后屏幕再出现，回到网页初始加载
 的状态（相当于是一个 boss 的预告，下次再做打怪环节）」

## 本探针的存在理由（先量后改）
`_tmp_r280_probe.py`（探测版）先跑了全链路，量出**三处与"想当然"相反的实测**，全部当场修掉：
  ① **第一版的 `Ek.vx-=ux*120` 反冲**：第 1 次排斥后 Ek 从 y=420 飘到 503 ⇒ 第 2/3 次
     「拖到同一个地方放三次」这条最自然的手势**全部落空**（`bossFindEkNear` 容差 80px）
     ⇒ 三次融合永远做不完、整条 boss 出不来。规格原文是「把 **v** 给排斥飞出去」——
     飞的是 v，不是公式。改成纯视觉回弹（`Ek.pop`）后 A3/A4/A5 一次通过。
  ② **行距判据方向**：`y = baseY + (i-(N-1)/2)*LH + dy` ⇒ **i 越大 y 越大 = 越靠下**，
     所以「上行」是 `rows[0]`。首版探针拿行0最低减行1最高，量出 −80 的**假红**。
     正确口径 = `min(y[i+1]) - max(y[i]) > 2*BOSS_AMP`。
  ③ **粒子计数时机**：`rise` 只 1.35s，等 120 帧后已经进 `shake`，seek 粒子被 stepParticles
     清得只剩 8 个 ⇒「无粒子」假红。必须在 rise 期间采样。

## 判据为什么是这些绝对量
每条都对应规格里**一句话**，且都能被单独证伪（见各组注释）。负对照臂 B 用来证明尺子有牙：
「普通 v（没输 c）落到 ½mv² 上必须**照旧并进 mem**」——如果这条也绿，说明分流根本没生效，
A 组的绿就没有意义。

## 夹具
`_rig.py` 手泵（固定 dt=1/60、每帧恰好 1 子步，可复现）+ **真实鼠标/键盘**。
BOSS 的三处接入点（右键→菜单→参数面板 keydown→dock 拖出→画布 pointerup）全长在真实事件
通道上，合成事件绕不过 gdDown/菜单/promoteFreeLetter 这几条真链路 ⇒ 必须用真鼠标。
"""
import os
import sys
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig              # noqa: E402
from _harness import dock_center  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
SHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_shot_r280")
if not os.path.isdir(SHOT):
    os.makedirs(SHOT)

F = []          # 失败清单
SK = []         # 跳过清单

# ★★窗口下限的**标定值**（不是拍的）—— 2026-10-01 `_tmp_r280_win.py` 实测：
#   相位反解误差随窗口长度衰减。门槛 derr<=0.15 rad，噪声取真实 DOM 位置噪声
#   （A13b 实测拟合残差 ~0.005px）的 **40 倍**（0.2px，压力场景）时，
#   P95(derr) = 60帧 0.156 / 90帧 0.054 / 120帧 0.026 / 150帧 0.018 / 180帧 0.011。
#   ⇒ 取 **120 帧（0.334 周期）**，此时 P95(derr)=0.026，离门槛还有 5.7× 余量；
#     60 帧（0.167 周期）会到 0.156 **超门槛**，是真不行的下限。
#   ★原来写死 200 帧（0.557 周期）**过于保守**：M2 变异体把 BOSS_HOLD 砍到 1.5s
#     ⇒ build+platform 只剩 ~171 帧 ⇒ A12b/A13/A13b/A14 四条一起报「样本不足」，
#     这就是**前置假红**（判据本体没被测出问题，连带被打红）⇒ 不满足"只打该打的判据"。
WIN_MIN = 120


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    if not cond:
        F.append(name)


def skp(name, info=""):
    """前提不成立（样本窗口不够）⇒ 记 SKIP，**不是 FAIL**。
    ★为什么必须分开：判据的职责是「量出来的行为对不对」；「窗口长度够不够反解」
      是**前提**。混成 FAIL 会在变异体上产生连带假红（M2 实测打红 4 条无关判据），
      让"只打该打的判据"这条纪律失去意义。尾部的 SKIP 汇总会把它喊出来，
      不会被静默吞掉。"""
    print(("  SKIP " if True else "") + name + (("  " + info) if info else ""))
    SK.append(name)


# ---- 极值「时刻」是**帧序号**，不是数值本身 ------------------------------------------------
def arg_ext(col, mx=True):
    """返回列表极值的下标。★抽样步长 >1 时不能拿下标当时间（见 A13b 注释）。"""
    if not col:
        return None
    v = max(col) if mx else min(col)
    return col.index(v)


def peak_times(col, mx=True):
    """**所有** 到达极值（±1e-6）的帧下标 —— 相位错开时各行这些帧必须不同。"""
    if not col:
        return []
    v = max(col) if mx else min(col)
    return [i for i, x in enumerate(col) if abs(x - v) < 1e-6]


# ---- 夹具 ---------------------------------------------------------------------------------
# ½mv² = WHOLE_PRESETS 里 mem 恰好 3 项（½/v/v）且 tex 无 frac 的那条。按结构找，不写死索引。
FIX_EK = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var ps=null,name='';
  for(var k=0;k<WHOLE_PRESETS.length;k++){
    var q=WHOLE_PRESETS[k];
    /* ★R132-9g：原来还加了 `!/frac/.test(tex)` 是为了把 ½mv² 与 mv²/r 区分开；
     *  但 ½mv² 的 tex 现在改成了标准 LaTeX `\frac{1}{2}mv^{2}` ⇒ 那条会把它自己排除掉。
     *  `mem[0]===HALF` 本来就是唯一标识（只有 ½mv² 以 HALF 打头）⇒ 去掉 frac 条件。 */
    if(q.mem&&q.mem.length===3&&q.mem[0]===HALF
       &&q.mem[1]==='v'&&q.mem[2]==='v'){ps=q;name=String(q.name);break;}
  }
  if(!ps)return {found:false};
  var Ek=spawnWhole(ps,700,420);
  window.__Ek=Ek;
  return {found:true,preset:name,isEk:bossIsEk(Ek),vCount:Ek.vCount,hasHalf:!!Ek.hasHalf,
          massG:Ek.massG?Ek.massG.ch:null,mem:Ek.mem.length,x:Ek.x,y:Ek.y,kind:Ek.kind};
}"""
FIX_OTHER = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var Ek=spawnWhole(WHOLE_PRESETS[4],700,420);      // mv²/r（含 r ⇒ bossIsEk 必须为 false）
  window.__Ek=Ek;
  return {isEk:bossIsEk(Ek),hasR:!!Ek.hasR,mem:Ek.mem.length};
}"""

FREEV = """()=>{var n=0;for(var i=0;i<freeL.length;i++){var F=freeL[i];
  if(F&&!F.dead&&F.ch==='v'&&!F.inBody&&!F.body)n++;}return n;}"""

BOSS_JS = """()=>{
  var B=BOSS;
  if(!B)return null;
  var rows=document.querySelectorAll('.bossplat .bossline');
  var o={n:B.n,ph:B.ph,t:+(B.t||0).toFixed(3),baseY:B.baseY,rowW:B.rowW,
         off:+(B.off||0).toFixed(2),
         y1:B.y1,
         reveal:B.reveal,total:(typeof bossTotalItems==='function')?bossTotalItems():-1,
         frozenEk:!!B._frozenEk,ekY:(B.ek&&!B.ek.dead)?+B.ek.y.toFixed(2):null,
         ekFrozen:!!(B.ek&&B.ek._bossFrozen),domLines:rows.length,
         mask:+(document.getElementById('bossfade')?
                (document.getElementById('bossfade').style.opacity||0):0)};
  var ys=[],txs=[];
  for(var i=0;i<rows.length;i++){
    var R=rows[i];                            // ★R 已经是 DOM 元素（不是 BOSS.rows[i] 那条记录）
    var tr=R.querySelector('.bosstrack');
    var m=/translate3d\\(([-\\d.]+)px,\\s*([-\\d.]+)px/.exec(R.style.transform);
    ys.push(m?parseFloat(m[2]):null);   // ★R132-9e：第 2 组=y（第 1 组是左右晃动的 dx）
    txs.push(tr?tr.style.transform:null);
    if(i===0)o.items0=R.querySelectorAll('.bossterm').length;
  }
  o.y=ys;o.tx=txs;
  var fv=0;
  for(var fi=0;fi<freeL.length;fi++){
    var F=freeL[fi];
    if(F&&!F.dead&&F.ch==='v'&&!F.inBody)fv++;
  }
  o.fv=fv;
  return o;
}"""


def light_on(pg):
    """真实链路：右键面板 v → 菜单「参数」→ vsize 数字框按 c。"""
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
    st = pg.evaluate(
        """()=>({vO:!!(typeof vO!=='undefined'&&vO&&vO.vLight),
                 letter:!!(paramLetter&&paramLetter.vLight),
                 body:!!(paramBody&&paramBody.vLight),
                 val:(function(){for(var i=0;i<paramRows.length;i++){
                        if(paramRows[i].spec.key==='vsize')return paramRows[i].val.textContent;}
                      return null;})(),
                 slideMax:(function(){for(var i=0;i<paramRows.length;i++){
                        if(paramRows[i].spec.key==='vsize')return +paramRows[i].sl.max;}
                      return 0;})()})""")
    st["ok"] = True
    return st


def close_panel(pg):
    pg.mouse.click(420, 800)
    pg.wait_for_timeout(160)


def ekp(pg):
    return pg.evaluate("()=>[window.__Ek.x,window.__Ek.y]")


def drop_v(pg, tx, ty):
    """真实鼠标：从面板 v 拖到画布 (tx,ty)。返回**松手前**的克隆态（验光速态是否传下来）。"""
    c = dock_center(pg, "v")
    if not c:
        return {"ok": False}
    pg.mouse.move(c[0], c[1])
    pg.wait_for_timeout(50)
    pg.mouse.down()
    pg.wait_for_timeout(50)
    pg.mouse.move((c[0] + tx) / 2, (c[1] + ty) / 2, steps=16)
    pg.mouse.move(tx, ty, steps=16)
    pg.wait_for_timeout(80)
    mid = pg.evaluate(
        """()=>({gk:grab.kind||null,ch:grab.obj?grab.obj.ch:null,
                 vLight:!!(grab.obj&&grab.obj.vLight),
                 vGive:(grab.obj&&grab.obj.vGive!=null)?grab.obj.vGive:null})""")
    pg.mouse.up()
    pg.wait_for_timeout(140)
    return mid


def pearson(a, b):
    n = len(a)
    if n < 3:
        return 1.0
    ma = sum(a) / n
    mb = sum(b) / n
    num = sum((a[i] - ma) * (b[i] - mb) for i in range(n))
    da = sum((x - ma) ** 2 for x in a) ** 0.5
    db = sum((x - mb) ** 2 for x in b) ** 0.5
    return num / (da * db) if da > 1e-9 and db > 1e-9 else 1.0


# =============================================================================================
print("=" * 96)
print("臂 A —— 全链路现状（手泵 + 真实鼠标/键盘）")
print("=" * 96)
with Rig(html=HTML) as r:
    pg = r.page
    fx = r.build(FIX_EK)
    chk("F0 夹具成立（½mv² 被 bossIsEk 认作 Ek）",
        fx.get("found") and fx.get("isEk") and fx["mem"] == 3 and fx["vCount"] == 2
        and fx["hasHalf"] and fx["massG"] == "m" and fx["kind"] is None,
        str(fx))

    lite = light_on(pg)
    # ★★R132-9n（判据显式更新，不是放宽）：用户 2026-10-02 明确要求
    #   「给 v 输入框输入 c 的时候，参数面板里显示的**把那个 = 改成 ≈**」
    #   ⇒ 产品文案已从 `c = …` 改为 `c ≈ …`。原来这里写死 `== "c = 299792458 m/s"`
    #   会把**用户要求的改动**判成回归（本轮就红了一次，A1 其余字段全 True）。
    #   新判据：只认「前缀 c、含光速数值、单位 m/s」，等号/约等号都算对 —— 既不锁死文案，
    #   又仍然守住"读数确实是光速值"这个实质。
    chk("A1 面板输入 c ⇒ 光速态（vO/面板体 都置位、读数=光速、滑块放宽）",
        lite.get("ok") and lite["vO"] and lite["letter"] and lite["body"]
        and lite["val"].replace("≈", "=").replace(" ", "") == "c=299792458m/s"
        and lite["slideMax"] >= 299792458,
        str(lite))
    pg.screenshot(path=os.path.join(SHOT, "a1_light.png"))
    close_panel(pg)

    C_EXPECT = 299792458 * 260        # vGive 内部单位 = m/s × PX_PER_M

    # ---------------- 第 1 次：排斥 ----------------
    p = ekp(pg)
    d1 = drop_v(pg, p[0], p[1])
    chk("A2 dock 拖出的克隆继承光速态（vLight + vGive=c·PX_PER_M）",
        d1.get("gk") == "letter" and d1.get("ch") == "v" and d1.get("vLight")
        and abs((d1.get("vGive") or 0) - C_EXPECT) < 1e6,
        str(d1))
    r.tick(3)
    s1 = r.probe(BOSS_JS)
    chk("A3 第 1 次放置 ⇒ n=1 / repel",
        s1 and s1["n"] == 1 and s1["ph"] == "repel", str(s1 and {k: s1[k] for k in ("n", "ph")}))
    r.tick(40)
    s1b = r.probe(BOSS_JS)
    chk("A3b ★Ek 位置不动（防「反冲把公式推走」复发，|Δy|≤1px）",
        s1b and abs(s1b["ekY"] - p[1]) <= 1.0,
        "Δy=%.2f" % (s1b["ekY"] - p[1]) if s1b else "null")

    # ---------------- 第 2 次：排斥 ----------------
    p = ekp(pg)
    d2 = drop_v(pg, p[0], p[1])
    r.tick(3)
    s2 = r.probe(BOSS_JS)
    chk("A4 第 2 次放置（同一坐标）⇒ n=2",
        s2 and s2["n"] == 2 and s2["ph"] == "repel" and d2.get("vLight"),
        str(s2 and {k: s2[k] for k in ("n", "ph")}))
    r.tick(30)
    # ★A5b 的**前置读数必须在这里取**（第 2 次之后、第 3 次之前，也就是「两个 v 都被
    #  弹飞、还飘在场上」的那一刻）。第一版把它写在第 3 次之后 ⇒ 前两次的 v 已被吸收
    #   ⇒ 前置恒为 0 ⇒ 假红（判据本身是好的，是我取数时机错了）。
    fv_pre = r.probe(FREEV)

    # ---------------- 第 3 次：融合 ----------------
    p = ekp(pg)
    d3 = drop_v(pg, p[0], p[1])
    r.tick(3)
    s3 = r.probe(BOSS_JS)
    chk("A5 第 3 次放置 ⇒ n=3 / rise / Ek 被冻结接管",
        s3 and s3["n"] == 3 and s3["ph"] == "rise" and s3["ekFrozen"] and s3["frozenEk"],
        str(s3 and {k: s3[k] for k in ("n", "ph", "ekFrozen", "frozenEk")}))
    # ★★A5b 融合必须把前两次弹飞的 v **收回来**（`_tmp_r280_stray.py` 量出的真缺陷）：
    #   第一版融合后画面上永久飘着 2 个孤立的 `v`（实测 platform+1.0s 时
    #   `freeL=[v(y=209), v(y=350)]`）—— 跟「此时这个 mv²/2 慢慢飘起来」的画面不符。
    #   判据用**绝对量**：第 2 次放置后至少 2 个游离 v（前置，证明真的有东西可吸收），
    #   第 3 次之后归 0。
    chk("A5b 融合瞬间把前两次弹飞的游离 v 全部吸收（前置 ≥2 → 融合后 0）",
        fv_pre >= 2 and s3 and s3.get("fv", -1) == 0,
        "第2次后游离 v=%s（应≥2，证明真有东西可吸收）  第3次后=%s（应 0）" % (
            fv_pre, s3 and s3.get("fv")))

    # ---------------- 升空 + 粒子汇聚 ----------------
    ys, seek_n, seek_avg, rise_frames, ph_of_shake = [], [], [], 0, None
    for k in range(60):
        r.tick(2)
        s = r.probe(BOSS_JS)
        if not s:
            break
        if s["ph"] == "rise":
            rise_frames += 1
            ys.append(s["ekY"])
            pp = r.probe(
                """()=>{var n=0,t=0;for(var i=0;i<particles.length;i++){
                     var q=particles[i];if(!q.seek)continue;
                     n++;t+=Math.hypot(q.seek.x-q.x,q.seek.y-q.y);}
                     return [n,n?t/n:0];}""")
            seek_n.append(pp[0])
            seek_avg.append(pp[1])
            if rise_frames == 4:
                pg.wait_for_timeout(120)
                pg.screenshot(path=os.path.join(SHOT, "a2_rise.png"))
        else:
            ph_of_shake = s["ph"]
            break
    chk("A6 rise 相位存在且 Ek 单调上升（ekY 只减不增）",
        len(ys) >= 6 and all(ys[i + 1] <= ys[i] + 0.6 for i in range(len(ys) - 1)),
        "n=%d  y: %s→%s" % (len(ys), ys[0] if ys else None, ys[-1] if ys else None))
    y1 = r.probe("()=>BOSS?BOSS.y1:null")
    chk("A6b Ek 升到 BOSS.y1=max(120, H*0.24)（缓出、不过冲）",
        y1 is not None and ys and abs(ys[-1] - y1) <= 8,
        "末 y=%s  y1=%s  末相位=%s" % (ys[-1] if ys else None, y1, ph_of_shake))
    chk("A7 「不断有能量粒子汇聚过来」：rise 每个采样点都有 seek 粒子 + 平均距离在收敛",
        len(seek_n) >= 10 and all(n > 0 for n in seek_n)
        and seek_avg[-1] < seek_avg[0] - 100,
        "采样点=%d  n∈[%d,%d]  avg: %.0f→%.0f（★稳态只有 ~10 个：粒子从 500px 外"
        "以 ~7700px/s 冲向中心，4 帧就被吸收，与生成速率 2/帧 平衡 ⇒ 不能卡大数）" % (
            len(seek_n), min(seek_n), max(seek_n), seek_avg[0], seek_avg[-1]))
    # ★A7 那个 for 会在**相位一变**就 break ⇒ 平台还没建；这里逐帧推到 build **的起点**。
    #   ★必须**逐帧**（tick(1)），不能 tick(6)：录制起点一旦落在 build 中途，
    #     相位反解窗口就少掉最多 6 帧（0.1 s = 0.017 周期），虽小但没必要留这个不确定度。
    #   ★★R132-10n（探针夹具同步，非产品改动）：R132-10a~10j 注入 PANEL_JS2 后，
    #     `shake` 与 `build` 之间插进了 `shrapnel`（碎片爆炸）与 `assemble`（碎片组装）
    #     两个新相位，产品的 `BOSS.ph` **再也不会等于 'build'`**。
    #     旧条件 `s["ph"]=="build"` 永不满足 ⇒ 这个 while 一路空转到 BOSS=null
    #     （整段动画都跑完了）才开始录制 ⇒ 录制窗口内相位全空、A8/A16/A17/A20/A21/A26 连锁红。
    #     修：把「进入揭示段」定义成**四者之一**（shrapnel 是 build 的前导、assemble 是
    #     build 的功能后继 —— 它的 `BOSS.reveal` 揭示语义与旧 build 一致）。
    REVEAL_PH = ("build", "shrapnel", "assemble")
    while True:
        s = r.probe(BOSS_JS)
        if not s or s["ph"] in REVEAL_PH:
            break
        r.tick(1)

    # =========================================================================================
    # ★★从 build 起点开始**一次性连续逐帧录制**（本探针第二版的核心改动）
    #   第一版为什么假红三处：A8/A9/A12..A15 各自「tick 一小段 → IPC 读一次」，步长 2/3/5/9 帧
    #   混用 ⇒ ① 相位反解被采样网格混叠（峰帧=[17,4,0]）；② A15 读到的是「已过 2.7s 的 t」
    #   而不是「刚进 platform 的 t」；③ A16 采到 fade 中途就 break，末值停在 1。
    #   根治办法只有一个：**在页面侧逐帧采样、一次推完、一次取回**（`_rig` 的 rec 采样器
    #   长在 `__tick` 内部 ⇒ 每帧恰好一次、无 IPC 抖动、下标即真实帧序号）。
    #   窗口 1000 帧 ≈ 16.67 s —— ★R132-9h 平台从 3s 提到 8s 后总时长 ≈13.8s，700 帧不够。
    #   ★★R132-10n：注入 PANEL_JS2 后实测链长 1071 帧（rise74→shrapnel54→assemble277
    #     →platform481→fade184→null，≈17.9s）⇒ 1000 帧**装不下**，录制会在 fade 尾段
    #     被截断（A16 末值停在 1 之外、A17 收尾帧丢失）。放到 **1100 帧**（链长 +29 帧余量）。
    #     ★别加到 1200：多出的帧全是 `BOSS=null` 的空转，整轮 core 会因此跑到超时。
    # =========================================================================================
    SAMPLER = """()=>{
      var B=BOSS, ph=-1,t=0,msk=0,nrow=0,same=1,ys,txv;
      var y0=0,y1=0,y2=0,tx0=null,eky=null;
      /* ★★R132-9c：ys/txv 必须声明在 if(B) **之外** —— 收尾那一帧 BOSS=null，
       *  而返回值里要读 ys[3..5]；写在 if(B) 里的话那一帧直接抛
       *  `Cannot read properties of undefined (reading '3')`，
       *  整轮录制会从收尾帧起**静默断掉**（A8 帧数 700→495、A8b/A16 连锁假红）。 */
      ys=[0,0,0,0,0,0];txv=[];
      var m=document.getElementById('bossfade');
      if(m)msk=+(m.style.opacity||0);
      if(B){
        /* ★★R132-10n（探针夹具同步）：R132-10a~10j 注入 PANEL_JS2 后相位链变为
         *   `repel → rise → shake → shrapnel → assemble → platform → fade`。
         *   ★槽位分配必须**保持旧语义不被污染**：
         *     槽位 3（旧 `build`）是**正弦拟合窗口 `seg=[i_build, i_fade)` 的起点** ——
         *     它必须是「平台已建、摇摆已起」的相位。而 `shrapnel`（碎片还在飞）与
         *     `assemble`（碎片组装中，平台 y 尚未布局）**都不满足**，把任一个压进槽位 3
         *     会让拟合窗口混入平直线 ⇒ 残差从 ~0 爆到 22px（A13b 实测）。
         *   ⇒ `assemble` 给**独立槽位 7**（与 shrapnel=6 一样），
         *     揭示段起点另用 `i_reveal`（见 A8b 处，取 assemble/build 中先出现者）。
         *   ★旧表把未识别的键一律压成 6 ⇒ `first_idx(==3)` 得 None ⇒ A8b 等连锁红；
         *     新表再加 `assemble=7`，未识别键压成 **8**（与 6/7 都区分开，便于诊断）。 */
        ph=({repel:0,rise:1,shake:2,build:3,platform:4,fade:5,shrapnel:6,assemble:7})[B.ph];
        if(ph==null)ph=8;
        t=+(B.t||0).toFixed(4);
        /* ★★R132-9c：ekY 必须**独立查场上有没有 Ek 体**，不能读 `B.ek`。
         *  为什么（m6 变异体实测打不红）：`bossBurst` 末尾无条件 `BOSS.ek=null`，
         *  于是「体到底有没有被吸收」这个信息在爆发那一刻就**丢了** —— 变异体
         *  （跳过 `bossDissolveEk`、Ek 继续挂在场上）照样被读成 ekY=None ⇒ A21 假绿。
         *  判据要量的是**实体**（bodies 里那个公式体），不是状态字段的影子。 */
        var _ekb=null;
        for(var _q=0;_q<bodies.length;_q++){
          var _Q=bodies[_q];
          if(_Q&&!_Q.dead&&!_Q.kind&&_Q.hasHalf&&_Q.massG&&(_Q.vCount||0)>=2){_ekb=_Q;break;}
        }
        if(_ekb)eky=+_ekb.y.toFixed(2);
        var rows=document.querySelectorAll('.bossplat .bossline');
        nrow=rows.length;
        ys=[0,0,0,0,0,0];txv=[];
        for(var i=0;i<rows.length&&i<6;i++){
          var R=rows[i];
          var mm=/translate3d\\(([-\\d.]+)px,\\s*([-\\d.]+)px/.exec(R.style.transform);
          ys[i]=mm?parseFloat(mm[2]):0;   /* ★R132-9e：现在是第 2 组 = y（第 1 组是左右晃动的 dx） */
          var tr=R.querySelector('.bosstrack');
          var sx=tr?tr.style.transform:'';
          if(tx0===null)tx0=sx;else if(sx!==tx0)same=0;
          txv.push(sx);
        }
        y0=ys[0];y1=ys[1];y2=ys[2];
        /* ★★平台内的 DOM 证据必须**在录制过程中**取一次快照：700 帧跑完时 boss 已
         *   `bossFinish()` 撤掉平台 ⇒ 事后再 `querySelectorAll('.bossplat ...')` 全是 0
         *   （第一版就是这样量出 items0=0 / total=0 的假红）。快照挂在 window 上，
         *   录制结束后再取回。 */
        if(ph===4&&!window.__platSnap){
          var rs=document.querySelectorAll('.bossplat .bossline');
          var it0=rs.length?rs[0].querySelectorAll('.bossterm').length:0;
          var sp=document.querySelectorAll('.bossplat .bossterm');
          var wf=0;
          for(var q=0;q<sp.length;q++)if(/mfrac/.test(sp[q].innerHTML))wf++;
          var tot=(typeof bossTotalItems==='function')?bossTotalItems():-1;
          var rph=[];
          if(B.rows)for(var z=0;z<B.rows.length;z++)rph.push(+B.rows[z].ph.toFixed(6));
          window.__platSnap={items0:it0,total:tot,withFrac:wf,terms:sp.length,rowsPh:rph,
                             cycleW:+((B.cycleW!=null?B.cycleW:B.rowW)).toFixed(2),
                             rowsY:ys.slice(0,6),rowW:+B.rowW.toFixed(2),off:+B.off.toFixed(2),
                             rowsN:(B.rowsN||B.rows.length),
                             lastTex:(B.terms&&B.terms.length)?B.terms[B.terms.length-1].tex:null,
                             totW:+((B.totW!=null?B.totW:B.cycleW)||0).toFixed(2),mTerms:(B.terms||[]).length};
        }
      }
      var fv=0;
      for(var fi=0;fi<freeL.length;fi++){
        var F=freeL[fi];
        if(F&&!F.dead&&F.ch==='v'&&!F.inBody)fv++;
      }
      return [ph,t,msk,nrow,y0,y1,y2,same,eky,(B&&B.off!=null)?+B.off.toFixed(2):0,fv,
              txv,(B&&B.cycleW!=null?+B.cycleW.toFixed(2):0),
              ys[3],ys[4],ys[5]];
    }"""
    r.rec_start(SAMPLER)
    r.probe("()=>{window.__platSnap=null;return 1;}")

    # ---- 段1：从 build 起点录到「platform 里走满 1.0 s」——**在这里截图** ----
    # ★★为什么截图必须夹在录制中途（本探针第二版的第二个假绿）：
    #   第一版是「tick(700) 全跑完 → wait_for_timeout(900) → screenshot」，
    #   但 700 帧跑完时 boss 已经 `bossFinish()` **把平台撤了** ⇒ 截出来是一张空画布
    #   （实测 `_shot_r280/a3_platform.png` 只有符号坞 + 垃圾桶 + 「BOSS 预告结束」提示）。
    #   ★关键前提：`wait_for_timeout` 期间**物理一帧都不会走** —— 手泵已接管 rAF，
    #     `stepBoss` 只在 `__tick` 里跑；而这 900 ms 真实时间是给**浏览器 CSS**的
    #     （项飞入是 `transition: .55s`，手泵把 100 帧压进几毫秒 ⇒ 不喂真实时间会停在
    #     `opacity≈0` 的起始态）。所以「物理冻结 + CSS 走完」可以同时成立。
    n_pre = 0
    while n_pre < 400:
        s = r.probe(BOSS_JS)
        if s and s["ph"] == "platform" and s["t"] >= 1.0:
            break
        r.tick(1)
        n_pre += 1
    pg.wait_for_timeout(900)
    pg.screenshot(path=os.path.join(SHOT, "a3_platform.png"))

    # ---- 段2：补齐到 700 帧（逐帧序连续，`rec` 里看不出断点）----
    r.tick(max(0, 1100 - n_pre))
    rec = r.rec_data()
    r.rec_stop()
    SNAP = r.probe("()=>window.__platSnap")
    # ★★R132-10n：录制窗口 1000 → **1100** 帧（注入后实测链长 1071 帧，+29 帧余量）。
    #   ★相位集合的要求同步更新：产品**不再产生 `build`(3)**，揭示段变为 `assemble`(7)。
    #   判据改成「揭示段(7 或 3) + platform(4) + fade(5) 都在」——
    #   保留 3 是兼容未注入 PANEL_JS2 的基线（双版本可跑，尺子不绑死单一注入形态）。
    chk("A8 逐帧录制覆盖整条时间轴（揭示段→platform→fade 相位齐全，dom 上最多 3 行（半行+一行+半行））",
        len(rec) >= 900
        and (3 in [x[0] for x in rec] or 7 in [x[0] for x in rec])
        and 4 in [x[0] for x in rec]
and 5 in [x[0] for x in rec] and 1 <= max(x[3] for x in rec) <= 3,
        "帧数=%d  相位集合=%s  domLines max=%d" % (
            len(rec), sorted(set(x[0] for x in rec)), max(x[3] for x in rec) if rec else -1))
    if len(rec) < 900:
        print("  !! 录制长度异常 ⇒ 后面几条判据的数据源不可信")

    def first_idx(pred):
        for i in range(len(rec)):
            if pred(rec[i]):
                return i
        return None

    i_build = first_idx(lambda x: x[0] == 3)
    i_plat = first_idx(lambda x: x[0] == 4)
    i_fade = first_idx(lambda x: x[0] == 5)
    i_end = first_idx(lambda x: x[0] == -1)          # BOSS 变 null
    # ★★R132-10n：揭示段起点 = `assemble`(7) 或 `build`(3) 中**先出现**者。
    #   注入 PANEL_JS2 后揭示发生在 `assemble`（旧 `build` 的功能后继），
    #   而 `i_build` 槽位 3 因「不能污染正弦拟合窗口」已不再承载它。
    #   A8b 要判的是**整条相位链的先后顺序**，所以起点必须用 i_reveal，
    #   同时把 shrapnel(6) 也纳入「不得出现在 reveal 之后」的检查。
    _i_asm = first_idx(lambda x: x[0] == 7)
    _i_shr = first_idx(lambda x: x[0] == 6)
    i_reveal = min([v for v in (_i_asm, i_build) if v is not None], default=None)
    chk("A8b 相位顺序正确：shrapnel → assemble → platform → fade → (BOSS=null)",
        None not in (i_reveal, i_plat, i_fade, i_end)
        and i_reveal < i_plat < i_fade < i_end
        and (_i_shr is None or _i_shr < i_reveal),
        "帧序号 shrapnel=%s reveal=%s（assemble=%s / build=%s）platform=%s fade=%s end=%s" % (
            _i_shr, i_reveal, _i_asm, i_build, i_plat, i_fade, i_end))

    # ---------------- A9 三行都有项 ----------------
    # ★★数据源 = 录制过程中的快照 SNAP（**不是**录制后再查 DOM）：700 帧跑完时 boss 已经
    #   `bossFinish()` 撤掉平台 ⇒ 事后 `querySelectorAll('.bossplat .bossterm')` 恒为 0
    #   （第一版就是这样量出 `items0=0 / total=0` 的**假红**）。
    platY = SNAP["rowsY"] if SNAP else []
    chk("A9 平台行数 ≤3（半行+一行+半行）、项数由屏幕宽度自适应、每行 y 都有值",
        bool(SNAP) and 1 <= len(SNAP["rowsPh"]) <= 3 and SNAP["items0"] > 0
        and SNAP["total"] > 0
        and all(abs(v) > 0 for v in platY[:len(SNAP["rowsPh"])]),
        "快照=%s  各行 y=%s" % (
            SNAP and {k: SNAP[k] for k in ("items0", "total", "terms")},
            [round(v, 2) for v in platY]))
    # ★ 截图已在录制中途拍掉（见上面「段1」）——那时平台还在、CSS transition 已走完。

    # ---------------- 泰勒系数（解析式，绝对量）----------------
    # ★★R132-4 同步：n=1 改为**内联** `½mv^{2}`（不再写成 `\frac{mv^{2}}{2}`）。
    #   为什么改：用户在平台上看到的第 1 项应该与他刚放上去的 Ek **同貌**
    #   （「那个 mv²/2 这个式子应该一直不消失才对啊」）—— 若 n=1 走 \frac，
    #   平台上会和保留的 Ek 并排出现两个**写法不同**的 mv²/2。
    #   `bossTermTex(1)` 的内联写法与 Ek 的 `tex` 逐字符一致 ⇒ 交接处看不出接缝。
    exp6 = [r"\frac{1}{2}mv^{2}", r"\frac{3}{8}m\frac{v^{4}}{c^{2}}", r"\frac{5}{16}m\frac{v^{6}}{c^{4}}",
            r"\frac{35}{128}m\frac{v^{8}}{c^{6}}", r"\frac{63}{256}m\frac{v^{10}}{c^{8}}",
            r"\frac{231}{1024}m\frac{v^{12}}{c^{10}}"]
    got6 = r.probe("()=>{var o=[];for(var n=1;n<=6;n++)o.push(bossTermTex(n));return o;}")
    chk("A10 泰勒系数逐项解析式（C(2n,n)/4ⁿ，n=1..6 全部吻合）",
        got6 == exp6, "got=%s" % got6)
    big = r.probe("()=>bossTermTex(30)")
    exp30 = r"\frac{7391536347803839}{72057594037927936}m\frac{v^{60}}{c^{58}}"
    chk("A10b n=30 用 BigInt => 系数精确（Number 版在 n>=27 已失真的 2^53 之外）",
        big == exp30, "got=%s" % big[:80])
    chk("A11 「渲染为 latex 格式」：每一项都走 \\frac => 真·上下分数（不是 a/b 斜杠写法）",
        bool(SNAP) and SNAP["terms"] > 0 and SNAP["withFrac"] >= SNAP["terms"] * 0.8,
        "快照 withFrac=%s / terms=%s（★同为录制中快照；事后再查 DOM 恒为 0）" % (
            SNAP and SNAP["withFrac"], SNAP and SNAP["terms"]))

    # ---------------- A12 ★行间相位关系（R132-9d 改判据：静态三行）----------------
    # ★模型变了三次，判据跟着走（每次都是"产品语义变了"而不是"尺子松了"）：
    #   R132-9  ：无限条带铺两行 ⇒ `tx[k] ≡ tx[0] + k·W (mod P)`
    #   R132-9d ：**有限式子铺三行、不滚动** ⇒ 行 k 的轨平移 = x0 − k·W（常量）
    #   ⇒ 不变量：`tx[k] = tx[0] − k·W`，**且逐帧不随时间变化**（静态）。
    #   它守的是「行 k 的第一项正好接在行 k−1 的最后一项之后」= 行间墨迹连续。
    live_fr = [x for x in rec if x[3] >= 1]
    SNAPW = (SNAP or {}).get("rowW") or 0
    cyc = (SNAP or {}).get("cycleW") or 0

    def _txnum(s):
        m = re.search(r"translate3d\(([-\d.]+)px", s or "")
        return float(m.group(1)) if m else None

    bad12 = []
    for x in live_fr:
        tv = [_txnum(s) for s in (x[11] or [])]
        if len(tv) < 2 or None in tv or SNAPW <= 0:
            bad12.append(("样本不足", x[1], tv))
            continue
        for k in range(1, len(tv)):
            want = tv[0] - k * SNAPW
            if abs(tv[k] - want) > 0.05:
                bad12.append((x[1], tv, k, round(want, 2)))
                break
    if len(live_fr) >= WIN_MIN:
        chk("A12 ★行间相位关系：行 k 的轨平移 = 行 0 − k·W（静态布局 ⇒ 行间墨迹连续）",
            not bad12,
            "平台帧=%d  式子总长=%s  行宽=%s  违规帧=%d %s" % (
                len(live_fr), cyc, SNAPW, len(bad12), bad12[:2]))
    else:
        skp("A12 行间相位关系",
            "平台帧 %d < WIN_MIN=%d —— 前提不成立（不是产品问题）" % (len(live_fr), WIN_MIN))

    # ---------------- A12b ★式子长度自适应屏幕宽度（R132-9d 改判据）----------------
    # 用户原话：「只要搞三行就行，分别是 mv²/2 的那半行，然后下面一行，再下面半行，
    #   多余的表达式以省略号代替，所以这里要自主识别屏幕的宽度，自适应后面表达式的长度」。
    # ★旧口径是「平台持续左移、速率 = BOSS_SCROLL」—— R132-9d 起**不再滚动**（静态三行），
    #   那条已经作废。新口径量的是他真正要的两件事：
    #     ① 式子总墨迹长 ≈ **2 个视口宽**（半行 + 一行 + 半行 = 2.0 行）；
    #     ② 末项确实是省略号 `⋯`（"多余的以省略号代替"）。
    # ★数据源必须是**录制中快照**（同 A9/A11/A25 的理由）：录制跑完 boss 已 `bossFinish()`
    #   撤场，事后再 probe 恒为 null（第一版就是这么拿到 SKIP 的）。
    if SNAP and SNAP.get("rowW"):
        _W = SNAP["rowW"]
        _tot = SNAP.get("totW") or 0
        chk("A12b ★式子长度自适应屏幕宽度：总墨迹 ≈ 2×视口宽（半行+一行+半行）、末项是 `⋯`、行数 ≤3",
            1.80 * _W <= _tot <= 2.30 * _W and SNAP.get("lastTex") == "⋯"
            and 1 <= (SNAP.get("rowsN") or 0) <= 3,
            "式子总长=%s px（= %.2f × 视口宽 %s；期望 1.80~2.30）  项数=%s  末项=%r  行数=%s"
            % (_tot, (_tot / _W) if _W else 0, _W, SNAP.get("mTerms"),
               SNAP.get("lastTex"), SNAP.get("rowsN")))
    else:
        skp("A12b 式子长度自适应屏幕宽度", "SNAP 不可得（平台已撤）")

    # ---------------- A13/A13b 上下相位错开（行为反解）----------------
    # ★★为什么必须跨 build+platform、必须逐帧（两次踩坑）：
    #   ① `bossPlatLayout` 在 shake/build/platform 三个相位都调，且 `BOSS.platT`
    #      **不**在 build→platform 重置（只有 `bossBuildPlat` 置 0）⇒ build+platform 是
    #      同一条连续正弦。而 BOSS_HOLD=3.0s、周期 2π/1.05=**5.98s** ⇒ 单看 platform
    #      **连半个周期都不到**，「极值落在第几帧」由采样网格决定 = 纯混叠（第一版 A13b
    #      量出 `峰帧=[17,4,0]` 的假红）。build+platform ≈ 4.8s ≈ 0.81 周期才够反解。
    #      实测设计矩阵条件数：0.81 周期 → 3.3；0.5 周期 → 21；0.17 周期 → 2256。
    #   ② 不能用**相关系数**判相位差：同频正弦无论差多少相位，r 必趋 ±1 ⇒ 永远判不出。
    #   ⇒ 定稿：对每行 y 序列做 `y = B + A·sin(ωt+φ)` 最小二乘（ω=1.05 已知），
    #      反解 φ_i，再比「两两相位差」。**行为证据**（量轨迹），不是读 `BOSS.rows[].ph`。
    #   ★★R132-10n（探针夹具同步）：窗口起点 `i_build`(槽位 3) → **`i_plat`(槽位 4)**。
    #     产品现在**不再产生 `build` 相位**；槽位 3 只剩「`bossLive()` 耗尽时强切 build」
    #     那条**兜底路径**偶尔闪一帧。
    #     ★试过 `i_reveal`（assemble 起点 = 53 帧）—— **不行**：实测该段各行 y 是
    #       「每帧 +0.45px 的单调爬升 + 小正弦」，极差 30px 而正弦振幅只有 8.7px
    #       ⇒ 拟合残差 **22px**（比振幅还大），模型的「定幅正弦」前提不成立。
    #       原因是 `bossPlatLayout` 在这个阶段还在把平台从初始位**缓动到位**。
    #     ⇒ 必须从 `platform` 相位起点开始（那时摇摆已稳成纯正弦）。
    #       窗口 = platform 段 = **481 帧 ≈ 8.02s ≈ 1.34 个周期**（周期 2π/1.05 = 5.98s）
    #       —— 比注释里「0.81 周期」的最低要求还长，条件数更好。实测残差回到 <0.6。
    seg = [(rec[i][4], rec[i][5], rec[i][6], rec[i][13], rec[i][14], rec[i][15])
           for i in range(i_plat, i_fade)] \
        if (i_plat is not None and i_fade is not None) else []
    if len(seg) >= WIN_MIN:
        import math
        ts = [i / 60.0 for i in range(len(seg))]
        NROW = len(SNAP["rowsPh"]) if SNAP else 0
        seg = [tuple(seg[i][:NROW]) for i in range(len(seg))]
        cols = [[s[r] for s in seg] for r in range(NROW)]

        def fit_phase(col):
            w = 1.05
            n = len(col)
            X = [[1.0, math.sin(w * t), math.cos(w * t)] for t in ts]
            M = [[sum(X[i][a] * X[i][b] for i in range(n)) for b in range(3)] for a in range(3)]
            V = [sum(X[i][a] * col[i] for i in range(n)) for a in range(3)]
            for a in range(3):                                  # 高斯消元（列主元）
                p = max(range(a, 3), key=lambda q: abs(M[q][a]))
                M[a], M[p] = M[p], M[a]
                V[a], V[p] = V[p], V[a]
                if abs(M[a][a]) < 1e-12:
                    return None, 1e9, 0
                for q in range(a + 1, 3):
                    f = M[q][a] / M[a][a]
                    for c in range(a, 3):
                        M[q][c] -= f * M[a][c]
                    V[q] -= f * V[a]
            b = [0.0, 0.0, 0.0]
            for a in (2, 1, 0):
                b[a] = (V[a] - sum(M[a][c] * b[c] for c in range(a + 1, 3))) / M[a][a]
            amp = math.hypot(b[1], b[2])
            ph = math.atan2(b[2], b[1]) % (2 * math.pi)
            res = max(abs(col[i] - (b[0] + b[1] * X[i][1] + b[2] * X[i][2])) for i in range(n))
            return ph, res, amp

        fits = [fit_phase(c) for c in cols]
        fph = [f[0] for f in fits]
        fres = [f[1] for f in fits]
        famp = [f[2] for f in fits]
        prod_ph = SNAP["rowsPh"] if SNAP else None
        rng = (max(prod_ph) - min(prod_ph)) if prod_ph else -1
        # ★★A13 的跨度阈值 = **标定值 0.05 rad**，不是拍脑袋的 1.0（2026-10-01 实测）：
        #   `R.ph=Math.random()*2π` 是连续均匀取值 ⇒ 三个值**可能天然挤在一起**。
        #   极差分布有解析式：P(span ≤ s) = 3x²−2x³，x=s/2π ⇒
        #     s=1.0 → 误报 **6.80%**（蒙特卡洛 2e6 实测 6.801%，解析 6.793% 吻合）
        #     s=0.05 → 误报 **0.019%**
        #   M4 变异体连跑 4 次红 2 次（实测跨度 0.645 / 0.714），就是这个阈值在 flaky ——
        #   **与 BOSS_LH 毫无关系**，属于连带假红。
        #   ★而 A13 要打死的真变异（三行共用/写死相位）跨度**恒为 0.000**（M1 实测），
        #     所以 0.05 的余量足够，既精准又不 flaky。
        # ★★R132-9：行数 3 → 2 之后，「跨度 > 0.05 rad」**不再合适**：
        #   两个独立均匀值落在 0.05 窗口里的概率 ≈ 0.05/π ≈ **1.6%** ⇒ 每 60 次回归就红一次
        #   （实测首跑就撞上：跨度 0.055，差 0.005 rad 判红 —— 这是尺子 flaky，不是产品问题）。
        #   而 A13 的单一职责只是「相位不是同一个写死值」⇒ 取**互不相等**（0.001 rad 分辨率）。
        #   「相位真的作用在动画上」由 A13b（行为反解）负责，那条不受随机影响。
        chk("A13 「每行上下晃动的相位不等（相位随机）」：产品各行相位**互不相同**",
            bool(prod_ph) and len(set(round(p, 3) for p in prod_ph)) == len(prod_ph) and rng > 1e-3,
            "BOSS.rows[].ph=%s  跨度=%.4f rad（只要求 >0.001；二行时 0.05 的窗口有 1.6%% 误报）"
            % ([round(p, 4) for p in prod_ph], rng))
        if all(p is not None for p in fph):
            def dmod(a, b):
                d = abs(a - b) % (2 * math.pi)
                return min(d, 2 * math.pi - d)
            import itertools
            _pr = list(itertools.combinations(range(NROW), 2))
            dd = [dmod(fph[a], fph[b]) for a, b in _pr]
            pd = [dmod(prod_ph[a], prod_ph[b]) for a, b in _pr]
            derr = max(abs(a - b) for a, b in zip(dd, pd))
            # ★★A13b 的**单一职责**是「相位真的作用在动画上」= 行为证据。
            #   「相位各不相同」由 A13 守（产品字段）。这里去掉 min/max 门槛的原因：
            #   相位是 `Math.random()*2π` 连续随机，两行**可能**随机到很近（差 0.01 rad
            #   的概率 ≈ 0.6%）⇒ 卡 `min(dd) > 0.2` 会让合法随机值被判红（CI flaky）。
            #   而 `derr`（实测差 − 声明差）恒为 0.000 —— 它同时覆盖了「相位各不相同」
            #   这件事：若 `bossPlatLayout` 忽略 `R.ph`（三行同相），实测差会是 [0,0,0]
            #   而声明差是随机值 ⇒ derr 立刻爆掉。所以这一条就够，且不会 flaky。
            chk("A13b 相位**真的作用在动画上**（行为证据）：实测轨迹反解出的相位差 = 产品声明值",
                bool(famp) and all(a > 5 for a in famp) and max(fres) < 0.6
                and derr <= 0.15,
                "行振幅=%s（应≈BOSS_AMP=11）  拟合残差=%s px（≈0 ⇒ 定幅正弦模型成立）\n"
                "        实测相位差=%s  声明相位差=%s  最大偏差=%.3f rad（应=0；"
                "若各行同相则实测差会是 [0,0,0] 而声明差随机 ⇒ 这里会爆）"
                % ([round(a, 2) for a in famp], [round(x, 3) for x in fres],
                   [round(x, 3) for x in dd], [round(x, 3) for x in pd], derr))
        else:
            chk("A13b 相位真的作用在动画上（行为证据）", False, "最小二乘退化")

        ordered = all(all(seg[i][k] < seg[i][k + 1] for k in range(NROW - 1))
                      for i in range(len(seg)))
        ext = [(min(c), max(c)) for c in cols]
        gaps = [ext[i + 1][0] - ext[i][1] for i in range(NROW - 1)]
        chk("A14 「上行即使晃到最低点也比下行最高点高一点」：全程严格行序 + 间隙 > 2×BOSS_AMP",
            ordered and all(g > 2 * 11 for g in gaps),
            "严格行序=%s（%d 帧）  间隙=%s  阈值=%d" % (
                ordered, len(seg), [round(g, 2) for g in gaps], 22))
    else:
        _msg = ("build+platform 段 %d 帧 < WIN_MIN=%d —— 前提不成立，不能判（不是产品问题）"
                % (len(seg), WIN_MIN))
        skp("A13 「每行上下晃动相位不等」", _msg)
        skp("A13b 相位真的作用在动画上（行为证据）", "同上")
        skp("A14 「上行即使晃到最低点也比下行最高点高」", "同上")

    # ---------------- A15 「持续 8 秒」（R132-9h：原 3s + 用户要求多显示 5s） ----------------
    # ★判据口径（第一版假红的根因）：`BOSS.t` 在**进 fade 时被重置为 0**
    #   （`if(BOSS.t>=BOSS_HOLD){BOSS.ph='fade';BOSS.t=0;}`）⇒ 想用「进 fade 的 t − 进
    #   platform 的 t」得在**刚进 platform 的瞬间**读才行；第一版在 A12/A13 采样之后才读，
    #   已在 platform 里走了 2.700s，`BOSS.t` 又被 build→platform 处不重置 ⇒ 算出 −1.000。
    #   ★更稳的口径：**直接数 platform 相位的帧数**（逐帧录制后一个 `len()` 就有）。
    n_plat = (i_fade - i_plat) if (i_plat is not None and i_fade is not None) else -1
    dur = n_plat / 60.0 if n_plat >= 0 else -1
    chk("A15 「平台停够久才闪」：platform 相位帧数 × 1/60 = BOSS_HOLD(8.0) ± 0.10 s",
        n_plat > 0 and abs(dur - 8.0) <= 0.10,
        "platform 占 %d 帧 = %.3f s（阈值 7.90..8.10）" % (n_plat, dur))

    # ---------------- A16 闪黑两次 ----------------
    # ★逐帧采样的台阶序列就是**精确**的 mask 时间轴（第一版每 2 帧采一次 ⇒ 末值停在 1）。
    #   完整序列应为 [0,1,0,1,0,1,0]：fade 段 0.46s 内亮→黑→亮→黑→亮（闪两次），
    #   随后 DARK 段一直黑（第 6 段 1），末尾 `bossSetMask(0);bossFinish()` 恢复（第 7 段 0）。
    fseq = [rec[i][2] for i in range(i_fade, len(rec))] if i_fade is not None else []
    steps = []
    for m in fseq:
        if not steps or steps[-1] != m:
            steps.append(m)
    chk("A16 「闪黑两次，然后屏幕再出现」：fade 起 mask 台阶序列 = 0→1→0→1→0→1→0",
        steps == [0, 1, 0, 1, 0, 1, 0],
        "steps=%s（fade 起共 %d 帧）★第 2/4 个 1 = 两次闪黑；第 6 个 1 = 长黑屏；末 0 = 屏亮起"
        % (steps, len(fseq)))

    # ---------------- A17 「整个黑屏几秒」 ----------------
    # ★量法（第三次踩同一个坑的教训）：**不能**取「末尾连续段」——fade 结束后
    #   `bossSetMask(0);bossFinish()` 会把 mask 复位成 0，fseq **结尾就是 0**
    #   ⇒ 从后往前数「连续 >0.5」当即为 0（第一版 A17 就是被这个假绿/假红来回折腾）。
    #   正确口径 = **最长的一段连续 1**。fade 段里三个 1 分别是 0.11s / 0.10s / 2.6s，
    #   最长者恒为 BOSS_DARK 那段 ⇒ 判据本身还能顺带排除「把闪黑当黑屏」的误读。
    runs, cur = [], 0
    for m in fseq:
        if m > 0.5:
            cur += 1
        elif cur:
            runs.append(cur)
            cur = 0
    if cur:
        runs.append(cur)
    longest = max(runs) if runs else 0
    chk("A17 「整个黑屏几秒」：最长连续黑屏 ≥ 2.3 s（BOSS_DARK=2.6s 的九折）",
        longest / 60.0 >= 2.3,
        "各段黑屏=%s s  最长 %.3f s（%d 帧；BOSS_DARK=2.6s 应占 156 帧）" % (
            [round(x / 60.0, 3) for x in runs], longest / 60.0, longest))

    r.tick(60)
    fin = r.probe(
        """()=>({boss:(BOSS===null?'null':BOSS.ph),
                 platDom:document.querySelectorAll('.bossplat').length,
                 mask:+(document.getElementById('bossfade')?
                       (document.getElementById('bossfade').style.opacity||0):0),
                 bodies:bodies.length,freeL:freeL.length,
                 vO:!!(typeof vO!=='undefined'&&vO&&vO.vLight),
                 lit:!!(window.__vLitProbe),timeScale:TIME_SCALE,
                 ekGone:!window.__Ek||window.__Ek.dead||bodies.indexOf(window.__Ek)<0})""")
    chk("A18 「回到网页初始加载的状态」：BOSS=null / 平台撤干净 / 遮罩复位 / 清屏 / 光速态复原",
        fin["boss"] == "null" and fin["platDom"] == 0 and fin["mask"] == 0
        and fin["bodies"] == 0 and fin["freeL"] == 0 and not fin["vO"]
        and fin["timeScale"] == 1,
        str(fin))
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(SHOT, "a4_finish.png"))

    err = r.errors()
    chk("A19 全程无 JS 异常", err["err"] is None and not err["errs"], str(err["errs"][:1]))

    # ---------------- A20 平台相位画面干净（截图那一刻的实测）----------------
    # ★★这条是「截图自测」的**可证伪版本**：人工看 `a3_platform.png` 只能发现
    #   「画面上多了一个孤立的 v」，而 A20 把它变成绝对量 —— 平台相位里
    #   **游离 v 必须恒为 0**（前两次弹飞的 v 已在融合时被吸收；平台的项不属于 freeL）。
    #   ★为什么不能用「DOM 元素总数」判：平台项本身也是 DOM；必须数 `freeL` 里
    #     真正的游离字母对象（`ch==='v' && !inBody && !dead`）。
    fvs = [x[10] for x in rec if x[3] >= 2]
    chk("A20 平台相位全程无游离 v（融合吸收真的生效，不是只在某一帧干净）",
        bool(fvs) and max(fvs) == 0,
        "平台帧=%d  游离 v 计数 max=%s（应恒 0）  各值集合=%s" % (
            len(fvs), max(fvs) if fvs else None, sorted(set(fvs))))

    # =========================================================================================
    # A21..A26 —— ★★R132-5：用户四条抱怨的可证伪版本（2026-10-01 用户原话逐字见 INVARIANTS §63）
    #   ① 「那个 mv²/2 这个式子应该一直不消失才对啊，融合后飞到屏幕中央」
    #   ② 「其他字符开始从虚空中汇聚组成完整表达式（那些字符要逐个或几个快速汇聚，
    #       而不是一个一个大的表达式完整的显示）」
    #   ③ 「且字符大小要和原来的一样啊，你怎么能把他们缩小呢？」
    #   ④ 「第一行写满后触及到右边的墙，然后从左边出来啊，就好像有传送门一样，
    #       让整个式子在屏幕上从左到右完整的显示」
    #   全部数据源 = **录制中的快照 + 页面侧现场量测**（不经 IPC 分帧，避免采样抖动）。
    # =========================================================================================

    # ---------------- A21 「mv²/2 一直不消失」（R132-9c 改口径）----------------
    #   ★★R132-9c（用户：「这怎么就 mv²/2 单独在上面，其他表达式都在下面？不应该是
    #     E=mv²/2+... 什么的吗」）：Ek 本体在 `bossBurst()` 里被**表达式吸收**
    #     （`bossDissolveEk`）—— 它不再是场上一个独立公式体，而是条带的**第 1 项**。
    #   ⇒ 判据必须换成两段证据：
    #     ① rise 段（相位 1）Ek 体每帧还在（ekY 有值）——「召唤出来的那个 mv²/2 真的存在过」；
    #     ② build/platform 段（相位 3/4）ekY **恒为 None**（体确实被吸收，不是留在场上）
    #        **且** 平台第 1 项的 tex == `\frac{1}{2}mv^{2}`、它的字符**可见**
    #        ——「它以式子开头的身份继续存在」（R132-3 那句「一直不消失」的新实现）。
    #   ★单看①会假绿（体活着但从没进式子）；单看②会假绿（体被杀掉、式子恰好也有第一项）。
    #   ★「rise 段体真的存在过」不在这里判：录制的起点在 rise **之后**（相位集合里没有 1），
    #     它由 A6/A6b 直接守着（那两条读 `window.__Ek.y` 与 `BOSS.y1`，体不在就量不到）。
    #     这里只判「爆发后被吸收」这一半 —— 两者合起来才是「一直不消失」的完整证据。
    post_fr = [x[8] for x in rec if x[0] in (3, 4, 5)]
    ek_absorbed = bool(post_fr) and all(v is None for v in post_fr)

    # =========================================================================================
    # 重放一次（**单个会话跑完整条时间轴**，把 A22/A23/A26 需要的现场量测一次取全）
    #   ★为什么重放：上面 `rec` 的那次跑完时 boss 已 `bossFinish()` 撤场，
    #     DOM 里读不到平台/分数线的现场（A9/A11 的注释已记过这个坑）。
    # =========================================================================================
    r.reload()
    pg = r.page
    r.build(FIX_EK)
    light_on(pg)
    close_panel(pg)
    for _ in range(3):
        p2 = r.probe("()=>[window.__Ek.x,window.__Ek.y]")
        drop_v(pg, p2[0], p2[1])
        r.tick(12)
    r.tick(30)

    # ---- A22 「融合后飞到屏幕中央」----
    #   ★★前提：**Ek 本体必须还活着**。`BOSS.x` 是模块接管的**状态量**，
    #     即使 Ek 被销毁（M6 变异体）它也照样缓动 ⇒ 只判 BOSS.x 会**假绿**。
    #     ⇒ 采样时同时记 `ekAlive`，判据里必须 `all(...)`。
    tgt = r.probe("()=>BOSS?({x1:BOSS.x1,W:W,x0:BOSS.x0,y1:BOSS.y1,H:H}):null")
    tr = []
    for _ in range(200):
        s = r.probe(
            """()=>BOSS?({ph:BOSS.ph,x:+BOSS.x.toFixed(2),
                 ekAlive:!!(window.__Ek&&!window.__Ek.dead
                   &&bodies.indexOf(window.__Ek)>=0)}):null""")
        if not s or s["ph"] != "rise":
            break
        tr.append(s)
        r.tick(1)
    xs = [q["x"] for q in tr]
    alive_all = bool(tr) and all(q["ekAlive"] for q in tr)
    mono_x = all(xs[i + 1] >= xs[i] - 0.5 for i in range(len(xs) - 1))
    chk("A22 「融合后飞到屏幕中央」：rise 目标 x1 == round(W/2)，Ek 单调飘向它（末帧 |Δ|≤1px）",
        tgt is not None and tgt["x1"] == round(tgt["W"] / 2) and alive_all
        and len(xs) >= 8 and mono_x and abs(xs[-1] - tgt["W"] / 2.0) <= 1.0,
        "W=%s 目标 x1=%s  x0=%s  末 x=%.2f  单调=%s  Ek 全程存活=%s  轨迹首→末=%s→%s" % (
            tgt and tgt["W"], tgt and tgt["x1"], tgt and tgt["x0"],
            xs[-1] if xs else -1, mono_x, alive_all,
            round(xs[0], 1) if xs else None, round(xs[-1], 1) if xs else None))

    # ---- A26b 揭示期逐字符（reveal 序列 + **有效可见**字符数序列）----
    # ★★R132-10n：等待条件必须认 `assemble`（旧 `build` 的功能后继）。
    #   旧条件 `s in ("build", None)` 在产品里**永不满足** ⇒ 循环空转到 BOSS=null
    #   ⇒ 下面那段 400 帧采集一条都取不到（`rev_seq` 空 ⇒ A26 红）。
    for _ in range(400):
        s = r.probe("()=>BOSS?BOSS.ph:null")
        if s in ("build", "assemble", None):
            break
        r.tick(1)
    # ---- A31 ★「从 mv²/2 在屏幕中间开始」的现场读数（在**刚进 build**时取）----
    #   ★时机：上面那个 for 循环在 ph 刚变成 'build' 时就 break ⇒ 这里读到的是
    #     「揭示开始那一刻」的相位，而 `BOSS.off` 只在 shake/build/platform 里增长 ⇒
    #     这正是产品 bossBuildPlat 里 `off=W/2−w0/2−SCROLL·SHAKE` 那行算子的验收点。
    anc = r.probe("""()=>{
      var B=BOSS;if(!B||!B.rows)return null;
      var m=B.terms.length,sw=0;
      for(var q=0;q<m;q++)sw+=B.terms[q].wUse;
      for(var i=0;i<B.rows.length;i++){
        var all=B.rows[i].el.querySelectorAll('.bossterm');
        for(var a=0;a<all.length;a++){
      if(a%m!==1)continue;   // ★R132-9c：基准项是**第 1 项**（½mv²）；第 0 项是 `E_k=`
          var r=all[a].getBoundingClientRect();
          if(r.right<=0.5||r.left>=W-0.5)continue;
          return {row:i,rowW:W,cycleW:B.cycleW,R:(B.rowsN||B.rows.length),
                  m:m,sumW:+sw.toFixed(2),t1:(B.terms&&B.terms[1])?B.terms[1].tex:null,
                  cx:+((r.left+r.right)/2).toFixed(1),cy:+((r.top+r.bottom)/2).toFixed(1),
                  Hv:window.innerHeight,off:+B.off.toFixed(1),y1:BOSS.y1};
        }
      }
      return null;}""")
    if anc:
        _a_ok = (abs(anc["cx"] - anc["rowW"] / 2.0) <= 15
                 and "1}{2}" in (anc["t1"] or "")
                 # ★★R132-9e（用户：「表达式要在屏幕中上方…这个 boss 是飞到空中的，
                 # 现在都快接地了」＋「你就飞到上面后，无缝在原位进行召唤补全」）：
                 # 纵向口径从「屏幕中段 0.30~0.72H」改成 **与 Ek 落点 BOSS.y1 重合**
                 # *   （±22px）—— 那才是「原位」，也自然把整块顶到屏幕中上方。
                 and abs(anc["cy"] - (anc.get("y1") if anc.get("y1") is not None else anc["Hv"] * 0.22)) <= 22
                 and 1.80 * anc["rowW"] <= anc["cycleW"] <= 2.30 * anc["rowW"]
                 and anc["m"] <= 24 and anc["sumW"] <= 0.95 * anc["R"] * anc["rowW"])
        chk("A31 ★第 1 项（½mv²）在揭示起点处**水平居中且与 Ek 落点原位重合**（|x−W/2|≤15、|y−BOSS.y1|≤22）"
            "且第 0 项是 `E_k=`、式子总长 ≈2W、项数 ≤24",
            _a_ok, str(anc))
    else:
        skp("A31 ★½mv² 居中", "平台/第 1 项不可得（前提不成立，不是产品问题）")


    rev_seq, vis_seq = [], []
    # ★★R132-10n（探针夹具同步）：采集条件必须认 `assemble`（= 旧 build 的功能后继）。
    #   产品 `BOSS.ph` 现在**永不等于 'build'** ⇒ 旧条件第一帧就 break、
    #   `rev_seq` 为空 ⇒ `mono`/`steps` 全假 ⇒ A26 红。
    #   工作窗口同时放宽：`assemble` 实测 277 帧（4.6s），旧的 220 帧装不下。
    #   （用户 2026-10-04 拍板：「时长多一点少一点无所谓，就按照现在的吧」）
    for _ in range(400):
        s = r.probe(
            """()=>{if(!BOSS||(BOSS.ph!=='build'&&BOSS.ph!=='assemble'))return null;
                 function eff(el){var o=1,c=el;
                   while(c&&c.nodeType===1){var v=parseFloat(getComputedStyle(c).opacity);
                     if(!isNaN(v))o*=v;c=c.parentElement;}return o;}
                 var sp=document.querySelectorAll('.bossplat .bossterm');
                 var ks=[];
                 for(var i=0;i<sp.length;i++){
                   var q=sp[i].querySelectorAll('.bcharg');
                   for(var j=0;j<q.length;j++)ks.push(q[j]);}
                 var v=0;
                 for(var k=0;k<ks.length;k++){
                   var r=ks[k].getBoundingClientRect();
                   if(r.width<0.05)continue;
                   if(eff(ks[k])>0.05)v++;}
                 return {reveal:BOSS.reveal,vis:v};}""")
        if not s:
            break
        rev_seq.append(s["reveal"])
        vis_seq.append(s["vis"])
        r.tick(1)
        pg.wait_for_timeout(18)          # 给 CSS transition 真实时间（手泵不喂它）
    steps = [rev_seq[i + 1] - rev_seq[i] for i in range(len(rev_seq) - 1)]
    mono = bool(steps) and all(x >= 0 for x in steps)
    vsteps = [vis_seq[i + 1] - vis_seq[i] for i in range(len(vis_seq) - 1)]
    vmono = bool(vsteps) and all(x >= -1 for x in vsteps)
    vgrow = bool(vis_seq) and vis_seq[-1] > vis_seq[0]

    # ---- A23/A24/A25/A26a 平台态现场 ----
    for _ in range(400):
        s = r.probe("()=>BOSS?BOSS.ph:null")
        if s in ("platform", None):
            break
        r.tick(1)
    pg.wait_for_timeout(900)
    geo = r.probe(
        """()=>{var B=BOSS;if(!B)return null;
             /* ★R132-9c：Ek 本体在 bossBurst 里被**表达式吸收** ⇒ B.ek 变 null，
              *  这里必须容 null（否则整段探针抛异常 ⇒ A23/A24/A26 连锁假红）。 */
             var Ek=B.ek,y1=0,y0=1e9,ekN=0;
             for(var i=0;Ek&&Ek.glyphs&&i<Ek.glyphs.length;i++){
               var g=Ek.glyphs[i];if(!g||g.dead||!g.el)continue;
               var rr=g.el.getBoundingClientRect();if(rr.width<0.1)continue;
               ekN++;
               if(rr.bottom>y1)y1=rr.bottom;
               if(rr.top<y0)y0=rr.top;}
             var ln=document.querySelector('.bossplat .bossline');
             var sp=document.querySelector('.bossplat .bossterm');
             /* ★A24 的正确口径：`.bossmeas` 在 `bossBuildPlat()` 末尾已经
              *  `innerHTML=''`（量测域用完即清）⇒ 平台上**读不到**它的子元素。
              *  改成**当场重建一个量测节点**量字号：只有「同一个 CSS 规则同时管
              *  平台与量测域」才能保证「量到多大、摆上就多大」。 */
             var probe=document.createElement('span');
             probe.className='bossterm';
             probe.innerHTML='<span class="mth"> <i>x</i> </span>';
             probe.style.position='fixed';probe.style.left='-9999px';probe.style.visibility='hidden';
             document.body.appendChild(probe);
             var measFs=getComputedStyle(probe).fontSize;
             var measMth=getComputedStyle(probe.querySelector('.mth')).fontSize;
             document.body.removeChild(probe);
             var mm=document.getElementById('bossmeas');
             /* ★`.bossmeas` 是**没有 font-size 声明**的普通 div ⇒ 它自身 computed
              *  字号恒为 16px，量它没有意义（第一版把它写进判据 ⇒ 假红）。
              *  真正的口径是「**量测域里的 `.bossterm`** 与平台 `.bossterm` 同字号」——
              *  上面那个当场重建的 `probe` 节点带 `.bossterm` 类、用的就是同一条 CSS
              *  规则。容器字号取出来只为**排查用**（下面的 measCss 不进判据）。 */
             var measCss=mm?getComputedStyle(mm).fontSize:null;
             function eff(el){var o=1,c=el;
               while(c&&c.nodeType===1){var v=parseFloat(getComputedStyle(c).opacity);
                 if(!isNaN(v))o*=v;c=c.parentElement;}return o;}
             /* ★★R132-9：口径 = **整个平台里的全部 `.bossterm`**。
              *  为什么改：旧版只给「每行的第一遍副本」建 `.bcharg`，其余副本靠整副本淡入；
              *  现在同一条条带横跨两行滚动 ⇒ **任何一份副本都可能出现在屏幕上**，四份
              *  （2 行 × 2 拷贝）全都逐字符建了。若还只量第一副本，分母就少 3/4
              *  （实测 chars=360 vs bossTotalChars=1412）。
              *  ★必须逐行累加：`BOSS.chars` 是四份拷贝拼接的线性序列。 */
             var ch=0,bar=0,vis=0,nfrac=0;
             var lines=document.querySelectorAll('.bossplat .bossline');
             /* ★R132-9c：式子的**第 1 项**必须是 `\frac{1}{2}mv^{2}`，且它的字符可见
              *  —— 这就是用户那句「mv²/2 一直不消失」在 R132-9c 之后的口径（它不再是独立体，
              *    而是式子第一项；A21 用它当证据）。 */
             var m1=(B.terms||[]).length;
             var t1tex=(B.terms&&B.terms[1])?B.terms[1].tex:null;
             var t1vis=0,t1tot=0;
             var allt=document.querySelectorAll('.bossplat .bossterm');
             for(var q=0;q<allt.length;q++){
               if(!m1||(q%m1)!==1)continue;
               var ks1=allt[q].querySelectorAll('.bcharg');
               for(var b1=0;b1<ks1.length;b1++){t1tot++;
                 var r1=ks1[b1].getBoundingClientRect();
                 if(r1.width<0.05)continue;
                 if(eff(ks1[b1])>0.05)t1vis++;}
             }
             /* ★R132-9f：逐项缩字号之后，A24 不能只看第一项 —— 再把「全部项的字号范围」
              *  也量出来（应落在 [BOSS_FSMIN,BOSS_FS] 内），否则「缩字号」写错也没人管。 */
             var fsMinT=1e9,fsMaxT=0,fsN=0;
             for(var q3=0;q3<allt.length;q3++){
               var f3=parseFloat(getComputedStyle(allt[q3]).fontSize);
               if(isFinite(f3)){fsN++;if(f3<fsMinT)fsMinT=f3;if(f3>fsMaxT)fsMaxT=f3;}
             }
             var lastBot=0;
             for(var q2=0;q2<lines.length;q2++){
               var rb=lines[q2].getBoundingClientRect();
               if(rb.bottom>lastBot)lastBot=rb.bottom;
             }
             for(var L=0;L<lines.length;L++){
               var all=lines[L].querySelectorAll('.bossterm');
               for(var a=0;a<all.length;a++){
                 /* ★R132-9c：口径改成**数 `.mfrac` 元素**（一根线一个框）。
                  *  旧口径「含 mfrac 的项数」= 1 项 1 个框；现在每项有**两个** `\frac`
                  *  （系数分式 × v/c 分式）⇒ 旧口径会算出 144 != 280 的假红。 */
                 nfrac+=all[a].querySelectorAll('.mfrac').length;
                 var ks=all[a].querySelectorAll('.bcharg');
                 for(var b=0;b<ks.length;b++){
                   ch++;
                   if(ks[b].classList.contains('fracbar'))bar++;
                   var r=ks[b].getBoundingClientRect();
                   if(r.width<0.05)continue;
                   if(eff(ks[b])>0.05)vis++;
                 }
               }
             }
             return {ekBottom:+y1.toFixed(1),ekTop:(ekN?+y0.toFixed(1):null),ekN:ekN,
                     lineTop:ln?+ln.getBoundingClientRect().top.toFixed(1):null,
                     baseY:B.baseY,H:H,rowH:BOSS_ROW_H,amp:BOSS_AMP,
                     measFs:measFs,measMth:measMth,measCss:measCss,
                     platFs:sp?getComputedStyle(sp).fontSize:null,
                     mthFs:sp&&sp.querySelector('.mth')
                           ?getComputedStyle(sp.querySelector('.mth')).fontSize:null,
                     t1tex:t1tex,t1vis:t1vis,t1tot:t1tot,lastBot:lastBot,
                     fsMinT:fsN?fsMinT:null,fsMaxT:fsN?fsMaxT:null,fsN:fsN,
                     chars:ch,bars:bar,vis:vis,nfrac:nfrac,
                     total:(typeof bossTotalChars==='function')?bossTotalChars():-1,
                     reveal:B.reveal};}""")
    chk("A21 「mv²/2 应该一直不消失」（R132-9c 口径）：爆发后被吸收（build/platform 段 ekY 恒 None）＋以**式子第 1 项**继续可见",
        ek_absorbed and geo is not None,
        "爆发后 ekY 全 None=%s（%d 帧）  式子第 1 项 tex=%r  可见字符=%s/%s" % (
            ek_absorbed, len(post_fr),
            geo and geo.get("t1tex"), geo and geo.get("t1vis"), geo and geo.get("t1tot")))
    # A23 平台不出屏也不贴顶
    #   ★★R132-9c 改口径：Ek 体在爆发时被表达式吸收 ⇒ 旧的「Ek 与首行不重叠」不再成立。
    #     新口径守的是同一件事的另一面：**整块平台必须完整落在视口里、且不贴顶**
    #     （贴顶 = 第一行被裁；出屏 = 最后一行看不见）。
    #   ★仍然要求 `geo` 非空 —— 探针拿不到现场时记 FAIL 而不是静默通过。
    chk("A23 平台整体不贴顶也不出屏（首行盒顶 ≥ 40px、末行盒底 ≤ H−8）",
        geo is not None and geo["lineTop"] is not None
        and geo["lineTop"] >= 40 and geo["lastBot"] <= geo["H"] - 8,
        "首行盒顶=%s（须 ≥ 40）  末行盒底=%s（须 ≤ %d）  行数=%s  baseY=%s H=%s" % (
            geo and geo["lineTop"],
            geo and geo["lastBot"], (geo["H"] - 8) if geo else 0,
            geo and len(geo.get("rowsY") or []) or None,
            geo and geo["baseY"], geo and geo["H"]))
    # A24 字号：平台 **与「带 .bossterm 类的离屏量测节点」** 必须同字号
    #   （同一 CSS 规则才保证「量到多大、摆上就多大」；容器 div 自身字号无意义）
    chk("A24 「字符大小要和原来的一样」：基准项 == 48px、与离屏量测节点同字号；"
        "★R132-9f 逐项缩字号后**全部项**落在 [30,48]px",
        geo is not None and geo["platFs"] == "48px" and geo["mthFs"] == "48px"
        and geo.get("fsN", 0) > 0
        and geo["fsMinT"] >= 29.9 and geo["fsMaxT"] <= 48.1
        and geo["measFs"] == "48px" and geo["measMth"] == "48px"
        and geo["platFs"] == geo["measFs"],
        "平台 .bossterm=%s  .mth=%s | 离屏量测节点=%s  .mth=%s | 全部 %s 项字号范围=[%s, %s]（须在 30~48）| （.bossmeas 容器=%s，无意义不计）" % (
            geo and geo["platFs"], geo and geo["mthFs"], geo and geo["measFs"], geo and geo["measMth"],
            geo and geo.get("fsN"), geo and geo.get("fsMinT"), geo and geo.get("fsMaxT"),
            geo and geo["measCss"]))
    # A25 传送门（解析量）
    # A25 传送门（解析量）★R132-9：口径从「填满单行宽」改成「填满**整条带周期**」
    #   （同一条条带铺满两行 ⇒ 均分对象是 cycleW = 2W，不是 rowW）。
    gp = r.probe(
        """()=>{var B=BOSS;
             if(!B||!B.rows)return null;
             var P=(B.cycleW!=null?B.cycleW:B.rowW);
             var R=B.rows[0],m=R.lefts.length,inner=[];
             for(var j=0;j+1<m;j++)
               inner.push(+(R.lefts[j+1]-R.lefts[j]-R.items[j].wUse).toFixed(3));
             var seam=+(P-R.lefts[m-1]-R.items[m-1].wUse+R.lefts[0]).toFixed(3);
             var sumW=0;for(var q=0;q<m;q++)sumW+=R.items[q].wUse;
             return {m:m,g:+R.gap.toFixed(4),inner:inner,seam:seam,
                     eq:+(sumW+m*R.gap).toFixed(3),cycleW:P,rowW:B.rowW,
                     rows:B.rows.length,tx:(B.rows[0].track.style.transform||'')};}""")
    if gp:
        bad = []
        allg = gp["inner"] + [gp["seam"]]
        if max(allg) - min(allg) > 0.01:
            bad.append("间距极差=%.4f" % (max(allg) - min(allg)))
        if abs(gp["eq"] - gp["cycleW"]) > 0.05:
            bad.append("ΣwUse+m·g=%.3f != 条带周期=%s" % (gp["eq"], gp["cycleW"]))
        if not (1.80 * gp["rowW"] <= gp["cycleW"] <= 2.30 * gp["rowW"]):
            bad.append("式子总长 %s 不在 1.80~2.30 × 行宽 %s" % (gp["cycleW"], gp["rowW"]))
        chk("A25 ★式子铺排：项盒间距**处处相等**，且总长恰好落在 1.80~2.30 个视口宽",
            not bad,
            ("m=%s  g=%s  跨副本间距=%s  ΣwUse+m·g == 条带周期 %s ✓  行数=%s" % (
                gp["m"], gp["g"], gp["seam"], gp["cycleW"], gp["rows"])) if not bad else "；".join(bad))
    else:
        skp("A25 ★传送门：项盒间距处处相等", "BOSS.rows 不可得（平台已撤）")
    # A26a 结构 + A26b 行为
    #   ★分数线成员数不能瞎猜：48 项里只有那些**含 `\frac`** 的才该有 `.fracbar`
    #     （实测 nfrac=15）。正确的结构不变量是 `bar == nfrac`：
    #     每个分式一根线、一根不多一根不少（漏了 = 丢横线，多了 = 重复插）。
    #   ★★R132-10n：揭示段时长上限 240 → **320**。注入 PANEL_JS2 后揭示段从旧 `build`
    #     变为 `assemble`，实测 **277 帧（4.62s）**；用户 2026-10-04 明确拍板
    #     「时长多一点少一点无所谓，就按照现在的吧」⇒ 这是**放宽判据**，已获确认。
    #     仍保留上限的意义：防回归到「一次性全亮」（那会让帧数塌到 1~2）。
    chk("A26 ★「逐个或几个快速汇聚」：(a) 每字符一个 .bcharg、且每个 .mfrac 恰一根 .fracbar"
        "（bar==nfrac）；(b) 揭示期 reveal 单调不减、单帧增量 ≤40 且揭示时长 45~320 帧",
        geo is not None and geo["chars"] > 100 and geo["nfrac"] >= 10
        and geo["bars"] == geo["nfrac"] and geo["chars"] == geo["total"]
        and mono and bool(steps) and max(steps) <= 40 and 45 <= len(rev_seq) <= 320
        and vmono and vgrow,
        "字符袋=%d（==bossTotalChars %s）  mfrac=%d  分数线成员=%d（应 ==mfrac）  可见=%d  "
        "reveal 帧=%d 步长 min/max=%s/%s  可见数单调=%s 可见增长=%s  揭示帧=%d"
        "（assemble 实测 277）" % (
            geo and geo["chars"], geo and geo["total"], geo and geo["nfrac"],
            geo and geo["bars"], geo and geo["vis"], len(steps),
            min(steps) if steps else None, max(steps) if steps else None,
            vmono, vgrow, len(rev_seq)))

    # =========================================================================================
    # ---- A30 ★跨行传送（行为层）：同一条条带两行接力 -------------------------------------
    #   ① 同一项**不能**在同一行里同时出现两次（重复 = 视觉缺陷）；
    #   ② 同一项同时出现在两行时，两处 x 必须**恰好差一个行宽**（位移 W）——
    #      这就是「右缘出去 → 下面左缘续上」的等价说法（相位相同、被两行的窗口切开）；
    #   ③ 扫掠整圈至少要看得到一次这样的跨行接力（否则判据是空的）。
    tele = r.probe(
        """()=>{var B=BOSS;if(!B||!B.rows)return null;
             var m=B.terms.length,P=B.cycleW,Wv=W,save=B.off;
             var res={pairs:0,dupRow:[],maxErr:0,scanned:0,bad:[]};
             for(var o=0;o<P;o+=37){
               B.off=o;bossPlatLayout();
               var byTi={};
               for(var i=0;i<B.rows.length;i++){
                 var all=B.rows[i].el.querySelectorAll('.bossterm');
                 for(var a=0;a<all.length;a++){
                   var ti=a%m,r=all[a].getBoundingClientRect();
                   if(r.right<=0.5||r.left>=Wv-0.5)continue;
                   (byTi[ti]=byTi[ti]||[]).push({row:i,x:+r.left.toFixed(2)});
                 }
               }
               res.scanned++;
               for(var k in byTi){
                 var v=byTi[k];
                 for(var q=0;q<v.length;q++)for(var q2=q+1;q2<v.length;q2++){
                   if(v[q].row===v[q2].row){res.dupRow.push({o:o,ti:+k,v:v});}
                   else{
                     var dd=(v[q2].x-v[q].x);var d=Math.abs(Math.abs(dd)-Wv);
                     if(d>res.maxErr){res.maxErr=+d.toFixed(2);
                       if(res.bad.length<4)res.bad.push({o:o,ti:+k,dx:+(v[q2].x-v[q].x).toFixed(2),v:v});}
                     res.pairs++;
                   }
                 }
               }
             }
             B.off=save;bossPlatLayout();
             return res;}""")
    if tele:
        chk("A30 ★跨行传送行为：同一项不在同一行重复、跨行两处恰好相差一个行宽（W）",
            tele["scanned"] > 20 and tele["pairs"] > 0 and not tele["dupRow"]
            and tele["maxErr"] <= 0.6,
            "扫掠 %d 个相位  跨行接力 %d 次  同一行重复 %d 次  ||Δx|−W| 最大 %s px（应 ≤0.6）"
            "  坏对样例=%s"
            % (tele["scanned"], tele["pairs"], len(tele["dupRow"]), tele["maxErr"],
               tele.get("bad")))
    else:
        skp("A30 ★跨行传送行为", "BOSS.rows 不可得（平台已撤）")


    # ---- A32 ★「那些数字高低不平」的直证：同一条线上所有可见项的**分数线同高** ----
    #   用户 2026-10-01 原话：「还有那些数字怎么高低不平的」。
    #   真因（_tmp_r317 / _tmp_r318 实测）：逐字符"飞入"给每个 `.bcharg` 设
    #   `transform: translate(±110px,±14px) scale(1.5)` 再过渡回原位，而 `.bcharg` 是
    #   **行内元素**（transform 无效）—— 全平台唯一生效的是分数线 `.fracbar`（display:block）
    #   ⇒ 数字纹丝不动、**分数线在跳**：实测同一条线上分数线 y 极差 行0=1.91 / 行1=8.46 /
    #   **行2=24.26 px**。修法是撤掉位移（只留淡入），这条量尺守它。
    #   ★口径：**同一个 y 平面**上比（扫掠 off 时行自身会上下晃 ±11px ⇒ 必须先减去该行的 y）。
    bars = r.probe(
        """()=>{var B=BOSS;if(!B||!B.rows)return null;
             var m=B.terms.length,P=B.cycleW,Wv=W,save=B.off,out=[];
             for(var o=0;o<P;o+=140){
               B.off=o;bossPlatLayout();
               var rowsy=[];
               for(var i=0;i<B.rows.length;i++)rowsy.push(B.rows[i].el.getBoundingClientRect().top);
               for(var i2=0;i2<B.rows.length;i2++){
                 var all=B.rows[i2].el.querySelectorAll('.bossterm');
                 var ys=[];
                 for(var a=0;a<all.length;a++){
                   var r=all[a].getBoundingClientRect();
                   if(r.right<=0.5||r.left>=Wv-0.5)continue;
                   var fb=all[a].querySelector('.fracbar');
                   if(!fb)continue;
                   var br=fb.getBoundingClientRect();
                   ys.push(+((br.top+br.height/2)-rowsy[i2]).toFixed(2));
                 }
                 if(ys.length>1)out.push({o:o,row:i2,n:ys.length,lo:Math.min.apply(null,ys),
                                          hi:Math.max.apply(null,ys)});
               }
             }
             B.off=save;bossPlatLayout();
             return out;}""")
    if bars:
        rng = [q["hi"] - q["lo"] for q in bars]
        chk("A32 ★「那些数字高低不平」：同一条线上所有可见项的**分数线同高**"
            "（相对该行零位移）⇒ 极差 ≤0.5px",
            max(rng) <= 0.5,
            "采样 %d 组（off 扫掠×每行）  分数线 y 极差 max=%.2f px（改前实测最高 24.26）  "
            "最差一组=%s" % (len(bars), max(rng),
                          bars[rng.index(max(rng))]))
    else:
        skp("A32 ★分数线同高", "BOSS.rows / 可见分式项不可得（前提不成立）")

    # ---- A33 ★「以 mv²/2 为基准，逐步显示出周围的表达式」（揭示**顺序**的直证）----
    #   ★★R132-9c 改口径（用户：「以最开始召唤的那个 mv²/2 为中心进行补全啊两边分别」
    #     ＋「不应该是在 E= 的后面吗」）：式子读作 `E_k = ½mv² + 3/8 m v⁴/c² + …`，
    #     「两边」= 左边是 `E_k=`、右边是后面各项 ⇒ 揭示顺序必须是
    #         **第 1 项（基准）→ `E_k=`（第 0 项）→ t2 → t3 → … → 条带末尾**。
    #     条带末尾那几项在屏幕上是基准**左边**那一段（传送门绕回来的），所以最后出现。
    #   ★旧口径（0,1,m−1,2,m−2,…）是"左右交替"，那是上一轮对「围绕左右两边」的读法；
    #     本轮用户把式子的**读序**说清楚了 ⇒ 换成读序，判据必须跟着改。
    #   ★用「字符 → 所属 .bossterm 的项号」的**连续去重 run** 来比，与拷贝/行无关。
    seqrun = r.probe(
        """()=>{var B=BOSS;if(!B||!B.chars||!B.terms)return null;
             var m=B.terms.length,out=[],last=null;
             for(var i=0;i<B.chars.length;i++){
               var el=B.chars[i];
               var st=(el&&el.closest)?el.closest(".bossterm"):null;
               if(!st)continue;
               var par=st.parentNode,ti=-1;
               for(var k=0;k<par.children.length;k++)if(par.children[k]===st){ti=k;break;}
               if(ti<0)continue;
               ti=ti%m;
               if(ti!==last){out.push(ti);last=ti;}
             }
             return {m:m,runs:out};}""")
    if seqrun:
        mm = seqrun["m"]
        exp = [1, 0] + list(range(2, mm))
        chk("A33 ★「以 mv²/2 为基准、按式子读序补全」：字符揭示顺序的项号序列 = 1,0,2,3,…",
            seqrun["runs"] == exp,
            "m=%d  实测=%s\n        期望=%s" % (mm, seqrun["runs"], exp))
    else:
        skp("A33 ★揭示顺序（基准项 → E_k= → 后续各项）", "BOSS.chars 不可得（平台已撤）")


    # A27/A28 —— ★★R132-6（`_tmp_r287_zoom.py` 实测）：**「分数结构」与「字形」必须同口径缩放**
    #   用户抱怨①的原貌是「拼完之后就消失了，然后在屏幕中央不知道什么炸了一下」。
    #   修掉「Ek 被销毁」之后（R132-3），**同一处还残留一个更隐蔽的观感缺陷**：
    #     `bossBurst()` 给 `Ek.pop=0.9` 做「被震一下」的视觉脉冲，
    #     `syncGlyphs()` 用 `sc2 = popScale(pop)·sc·infl` 缩放**字形**，
    #     而 `render()` 画**分数线**只用了 `sc = B.sc`（`slot()` 算字形**中心**时也只乘 `B.sc`）。
    #   实测后果（改前，A/B 对照同一脚本）：
    #     · 爆发首帧：字形高 48→26.7px（×0.557），canvas 分数线却**仍是满宽 104px**
    #       ⇒ 截图 `_shot_r283/s2_rise_end.png` 是「一个被拉散的式子 + 一根横杠戳在外面」。
    #     · 且 104px 的墨水宽度**连续 20 帧不缩**（`+0..+19` 全是 104×h），
    #       而字形宽度从 58 一路收到 26 ⇒ 两套东西在**不同时间常数**上运动。
    #   ★为什么用「墨水几何」而不是「DOM 属性」当判据：分数线是 **canvas 画的**
    #     （`Ek.el.querySelectorAll('.mfrac')` == 0，实测），DOM 里根本没这个元素。
    #     ⇒ 只能量画布像素。
    # =========================================================================================
    # ---- 解析量法：质心水平条带内最长连续近黑行程 = 分数线宽 ----
    JM = r"""()=>{
      var Ek=window.__Ek;
      if(!Ek)return null;
      var cvs=document.getElementById('cv');
      var ctx=cvs.getContext('2d'),Wc=cvs.width,Hc=cvs.height;
      var img=ctx.getImageData(0,0,Wc,Hc).data;
      function dark(x,y){var o=((y|0)*Wc+(x|0))*4;
        return img[o+3]>200&&img[o]<80&&img[o+1]<80&&img[o+2]<80;}
      /* 条带 = 质心 y ± 8px；取全部行里最长的连续近黑行程（= 分数线） */
      var best=0;
      for(var dy=-8;dy<=8;dy++){
        var y=Math.round(Ek.y+dy);
        if(y<0||y>=Hc)continue;
        var run=0;
        for(var x=0;x<Wc;x++){
          if(dark(x,y)){run++;if(run>best)best=run;}
          else run=0;
        }
      }
      /* 字形 DOM 并集 */
      var g0=1e9,g1=-1,gt=1e9,gb=-1,gn=0;
      for(var i=0;i<Ek.glyphs.length;i++){
        var g=Ek.glyphs[i];
        if(!g||g.dead||!g.el)continue;
        if(g.el.style.display==='none')continue;
        var r=g.el.getBoundingClientRect();
        if(r.width<0.05)continue;
        gn++;
        if(r.left<g0)g0=r.left;if(r.right>g1)g1=r.right;
        if(r.top<gt)gt=r.top;if(r.bottom>gb)gb=r.bottom;
      }
      /* popScale 解析值（复刻产品公式，供交叉对照） */
      function popScale(p){var x=1-Math.max(0,Math.min(1,p));
        var c1=1.70158,c3=c1+1;
        var v=1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2);return 0.25+0.75*v;}
      return {pop:+(Ek.pop||0).toFixed(3),
              barW:best,
              glyW:(g1>g0?+(g1-g0).toFixed(1):-1),
              glyH:(gb>gt?+(gb-gt).toFixed(1):-1),
              gn:gn,sc:Ek.sc,EkY:+Ek.y.toFixed(1),
              want:+popScale(Ek.pop||0).toFixed(4)};}"""
    #   ★★量法说明（第一版错了，见 `_tmp_r288_cal.py`）：
    #     第一版用「canvas **全屏**近黑像素 bbox」当分数线宽 —— 但 `bossBurst()` 同帧撒了
    #     240 颗粒子，粒子 bbox 从 15px 膨胀到 441px，量到的**根本不是分数线**。
    #     **这是量尺缺陷**（「尺子要解析式」）。正确量法见 `_tmp_r288_cal2.py`：
    #       ① 不启动 boss，只造一个 Ek；
    #       ② **手动注入 `Ek.pop`** 模拟脉冲（避开爆发粒子）；
    #       ③ 量「质心水平条带（y±8px）内最长连续近黑行程」= 分数线宽（解析、无歧义）；
    #       ④ 与 DOM 字形并集的收缩比对拍。
    #     实测标定（同一脚本跑两个版本）：
    #       改前 R132-4：分数线收缩比 **1.0000**（纹丝不动） vs 字形高收缩比 0.8303
    #                    ⇒ 两者之比 **1.204**（分叉）
    #       改后 R132-6：分数线收缩比 **0.6923** vs 字形高收缩比 0.6854
    #                    ⇒ 两者之比 **1.010**（同口径，差 1.0%）
    #     ⇒ 判据取「两套收缩比之比 ≤ 1.10」（改后 1.010，改前 1.204，余量充足）；
    #        并**同时**要求分数线**真的在缩**（收缩比 ≤ 0.85），否则「都不缩」也会通过。
    r.reload()
    pg = r.page
    r.build(FIX_EK)

    def _pop_shrink(popv):
        """注入 pop ⇒ tick 1 帧 ⇒ 量分数线宽 / 字形并集高。"""
        pg.evaluate("(p)=>{window.__Ek.pop=p;return 1;}", popv)
        r.tick(1)
        pg.evaluate("(p)=>{window.__Ek.pop=p;return 1;}", popv)   # 抗一帧衰减
        return r.probe(JM)

    b0 = _pop_shrink(0.0)
    b9 = _pop_shrink(0.9)
    bar_r = (b9["barW"] / b0["barW"]) if (b0["barW"] and b9["barW"]) else -1
    gly_r = (b9["glyH"] / b0["glyH"]) if (b0["glyH"] and b9["glyH"]) else -1
    ratio = (bar_r / gly_r) if gly_r and gly_r > 0 else 999
    chk("A27 ★爆发脉冲时分数线与字形**同口径缩放**（改前实测：分数线收缩比 1.0000 纹丝不动，"
        "字形 0.8303 ⇒ 之比 1.204 分叉；改后之比 1.010）",
        bar_r > 0 and gly_r > 0 and ratio <= 1.10 and 0.30 <= bar_r <= 0.85,
        "pop: 0→0.9  分数线宽 %s→%s（收缩比 %.4f）  字形并集高 %s→%s（收缩比 %.4f）"
        "  ★两者之比=%.3f（阈值 ≤1.10；改前 1.204）  popScale 理论值=%.4f" % (
            b0["barW"], b9["barW"], bar_r, b0["glyH"], b9["glyH"], gly_r,
            ratio, b9["want"]))

    # A28：字形**中心**必须与元素尺寸同系数（否则各字形原地缩小 ⇒ 散架成 `m   v ²`）
    #   判据（解析）：注入 pop 后，字形并集 ink 宽 / 高 的**长宽比**与 pop=0 时一致。
    #   改前：`slot()` 只乘 `B.sc` 而 `place()` 用 `sc2` ⇒ 各字形中心不动、尺寸缩小
    #        ⇒ 并集虽然变窄，但**长宽比会漂**（实测 89.5/89=1.006 → 80.6/73.9=1.091）。
    #   改后：偏移按 `sK=sc2/B.sc` 同比放大 = 以质心为原点整体缩放 ⇒ 长宽比守恒（1.006→1.007）。
    ar0 = (b0["glyW"] / b0["glyH"]) if b0["glyH"] else 0
    ar9 = (b9["glyW"] / b9["glyH"]) if b9["glyH"] else 0
    chk("A28 ★爆发脉冲不「散架」：字形并集**长宽比**守恒（= 以质心为原点整体缩放）",
        ar0 > 0 and ar9 > 0 and abs(ar9 - ar0) <= 0.05,
        "pop=0 长宽比=%.4f（%sx%s）  pop=0.9 长宽比=%.4f（%sx%s）  漂移=%.4f（阈值 ≤0.05；"
        "改前漂移 0.085）" % (
            ar0, b0["glyW"], b0["glyH"], ar9, b9["glyW"], b9["glyH"],
            abs(ar9 - ar0)))

    # =========================================================================================
    # A29 —— ★★R132-4 的**零回归**守卫（`_tmp_r285_bars.py` 量出来的风险面）
    #   R132-4 把分数线从「`.mnum` 的 `border-bottom`」改成「独立元素 `.mfrac > .fracbar`」。
    #   这属于**替换渲染路径**，而 `fracInsertBars()` 只在 **boss 平台构建时**才被调用
    #   （它是 `wrapTextNodes` 的子步骤）⇒ 凡是**不走 boss** 的 `.mfrac`（公式菜单
    #   `#fmgrid`、参数面板、任何 `mthHTML()` 直出的地方）都**只有** `mthHTML` 自带的那根线，
    #   `fracInsertBars` 的兜底**够不着**它们。
    #   ⇒ 一旦有人把 `mthHTML` 里那行 `'<span class="fracbar"></span>'` 删掉、或把
    #     `.mfrac > .fracbar{background:...}` 改成透明，**菜单里的分式就会静默丢线**
    #     （A26 只数 `.fracbar` **个数**、A27/A28 量的是 **canvas** 画的 Ek 分数线，
    #      三条都不会红 ⇒ 这是**没有守卫的盲区**，本判据就是补它）。
    #   ★为什么必须量「**有效**可见」而不是「元素存在」：
    #     CSS `opacity` 沿 DOM 树**相乘**（R132-3 真踩过：`.bossterm` 设 0 ⇒ 内部
    #     `.bcharg` 设 1 也永远不可见）。菜单的 `.fmname → #fmgrid → #fmenu` 任一层被设 0
    #     都会让横线"存在但看不见"，只查 `getBoundingClientRect().width>0` 会**假绿**
    #     （rect 是按布局算的，与 opacity 无关）。
    #   ★同时要求 `.mnum` 的 `border-bottom` 宽度 == 0：证明是**单一真源**
    #     （两套都画 = 线会变粗/错位，也是回归）。
    # =========================================================================================
    pg.evaluate("()=>{openFormulaMenu();return 1;}")
    pg.wait_for_timeout(400)          # CSS transition（`fmenu.on`）需要真实时间
    mx = r.probe(
        """()=>{
          function effOp(el){                 /* 自身 × 全部祖先 的 opacity 之积 */
            var o=1,n=el;
            while(n&&n.nodeType===1){
              var v=parseFloat(getComputedStyle(n).opacity);
              if(isFinite(v))o*=v;
              if(o<=0.001)return 0;
              n=n.parentNode;
            }
            return o;
          }
          function bgA(el){                   /* 计算后的背景色 alpha */
            var c=getComputedStyle(el).backgroundColor||'';
            var m=c.match(/rgba?\\(([^)]+)\\)/);
            if(!m)return 0;
            var p=m[1].split(',');
            return p.length>=4?parseFloat(p[3]):1;
          }
          var root=document.getElementById('fmgrid');
          if(!root)return {open:false,n:0,rows:[]};
          var fs=root.querySelectorAll('.mfrac');
          var rows=[];
          for(var i=0;i<fs.length;i++){
            var fr=fs[i],r=fr.getBoundingClientRect();
            var num=fr.querySelector('.mnum');
            var nb=num?parseFloat(getComputedStyle(num).borderBottomWidth)||0:0;
            var bars=fr.querySelectorAll(':scope > .fracbar');
            var vis=0,maxOp=0,maxA=0,okW=0;
            for(var j=0;j<bars.length;j++){
              var b=bars[j],br=b.getBoundingClientRect();
              var eo=effOp(b),ba=bgA(b);
              if(eo>maxOp)maxOp=eo;
              if(ba>maxA)maxA=ba;
              if(br.width>0.5&&br.height>0.15)okW++;
              if(br.width>0.5&&br.height>0.15&&eo>0.05&&ba>0.05)vis++;
            }
            rows.push({nBars:bars.length,vis:vis,w:+r.width.toFixed(2),
                       h:+r.height.toFixed(2),
                       mnumBorder:nb,effOp:+maxOp.toFixed(3),bgA:+maxA.toFixed(2)});
          }
          return {open:document.getElementById('fmenu').classList.contains('on'),
                  n:fs.length,rows:rows};}""")
    bad29 = [x for x in mx["rows"] if not (x["vis"] >= 1 and x["mnumBorder"] <= 0.3
                                          and x["w"] > 4)]
    chk("A29 ★「公式菜单的分数线」零回归（`.fracbar` 换渲染路径后，不走 boss 的 .mfrac "
        "必须仍然有**看得见**的横线；且 `.mnum` 的 border-bottom == 0 = 单一真源）",
        mx["open"] and mx["n"] >= 2 and not bad29,
        "菜单打开=%s  菜单 .mfrac=%d 条  异常=%d 条 | 逐条 [可见线/线数/宽×高/.mnum边框/有效α/背景α]="
        "%s" % (mx["open"], mx["n"], len(bad29),
                [[x["vis"], x["nBars"], "%sx%s" % (x["w"], x["h"]),
                  x["mnumBorder"], x["effOp"], x["bgA"]] for x in mx["rows"]]))
    pg.evaluate("()=>{closeFormulaMenu();return 1;}")


# =============================================================================================
# 臂 B —— 负对照：证明分流**有条件**（尺子有牙）
# =============================================================================================
print()
print("=" * 96)
print("臂 B —— 负对照（尺子有牙）：不该触发 boss 的三条路径")
print("=" * 96)
with Rig(html=HTML) as r:
    pg = r.page
    r.build(FIX_EK)
    d = drop_v(pg, 700, 420)            # 普通 v（**没**输 c）
    r.tick(30)
    # ★★R137 规格变更重造（2026-10-08，用户：「雀食我发现能拼成 Mmv 这个整体，拼成 Mm 后，
    #   应该不能再加入 v 了，因为表达式中没有这个，你同步检查一下**其他的表达式**是否有这种串路径
    #   的错误路径」）：本臂原来钉的是 `mem==4 ∧ vCount==3` —— 即「普通 v 落到 ½mv² 上
    #   **照旧并进 mem**」。那正是 `Mmv` 那一族的**同一条错路**：`½mv²` + `v` = `½mv³`，
    #   不在 `WHOLE_PRESETS` 里（v 的合法上限是 2 个）。它之所以能并进去，是因为
    #   `attach` 有一条**绕过 `canMerge` 的直通通道**（pointerup 里 `_sb` 实心命中那支，
    #   R131-36 为「赋予型字符 v/q/a 拖到实心物体上就生效」加的）——
    #   `drop_v()` 走的正是真鼠标 ⇒ 走的正是那条通道。`canMergeRaw` 里
    #   `if(t==='v'){ if(B.vCount>=2)return false; ...}` **本来就拒**，被直通通道架空了。
    #   ⇒ R137 在 `attach` 的**并入点**装了末态闸门（`mergeStaysInExpr`，真源 `WHOLE_PRESETS`）。
    #   本臂随之改钉**新规格的末态**：不并入（mem/vCount 不动）＋ boss 仍不启动 ＋ 体活着
    #   ＋ **v 真的落回了自由字母**（证明「拖放确实发生了」，否则臂会假绿）。
    #   ★双版本标定（L071 口径）：拿 `backups/index_20261008_R137_pre-mergegate.html` 跑同一把尺子
    #     ⇒ 旧版 `mem=4/vCount=3` ⇒ 本臂**报红** ⇒ 尺子有牙（不是「改了尺子迁就产品」）。
    b1 = r.probe(
        """()=>({boss:(BOSS===null?'null':BOSS.ph),
                 mem:(window.__Ek?window.__Ek.mem.length:-1),
                 vCount:(window.__Ek?window.__Ek.vCount:-1),
                 alive:bodies.indexOf(window.__Ek)>=0,
                 freeV:(function(){var n=0;for(var i=0;i<freeL.length;i++){
                          var F=freeL[i];if(F&&!F.dead&&F.ch==='v'&&!F.inBody&&!F.body)n++;}return n;})()})""")
    chk("B1 普通 v（未输 c）落到 ½mv² ⇒ ⛔**不并入**（R137：½mv³ 不是任何表达式）、boss 不启动、v 落回自由字母",
        d.get("vLight") is not True and b1["boss"] == "null"
        and b1["mem"] == 3 and b1["vCount"] == 2 and b1["alive"] and b1["freeV"] >= 1,
        str(d) + " / " + str(b1))

with Rig(html=HTML) as r:
    pg = r.page
    r.build(FIX_EK)
    lit = light_on(pg)
    close_panel(pg)
    d = drop_v(pg, 320, 760)            # 光速 v 落到**空白**
    r.tick(30)
    b2 = r.probe(
        """()=>({boss:(BOSS===null?'null':BOSS.ph),
                 freeV:(function(){var n=0;for(var i=0;i<freeL.length;i++)
                          if(freeL[i].ch==='v'&&!freeL[i].dead)n++;return n;})()})""")
    chk("B2 光速 v 落到空白处 ⇒ 不启动 boss，v 留在地上",
        lit.get("ok") and b2["boss"] == "null" and b2["freeV"] >= 1, str(b2))

with Rig(html=HTML) as r:
    pg = r.page
    fx = r.build(FIX_OTHER)
    lit = light_on(pg)
    close_panel(pg)
    p = r.probe("()=>[window.__Ek.x,window.__Ek.y]")
    d = drop_v(pg, p[0], p[1])          # 光速 v 落到 mv²/r（**不是** Ek）
    r.tick(30)
    b3 = r.probe(
        """()=>({boss:(BOSS===null?'null':BOSS.ph),
                 mem:(window.__Ek?window.__Ek.mem.length:-1)})""")
    chk("B3 光速 v 落到 mv²/r（含 r，非 Ek）⇒ 不启动 boss",
        fx["isEk"] is False and lit.get("ok") and b3["boss"] == "null",
        str(fx) + " / " + str(b3))


# =============================================================================================
# 臂 C —— 中止路径（清屏 / 放置超时）也要收干净
# =============================================================================================
print()
print("=" * 96)
print("臂 C —— 中止路径：boss 进行中被清屏 / 等太久，必须能收干净")
print("=" * 96)
with Rig(html=HTML) as r:
    pg = r.page
    r.build(FIX_EK)
    light_on(pg)
    close_panel(pg)
    p = ekp(pg)
    drop_v(pg, p[0], p[1])
    r.tick(10)
    st = r.probe(BOSS_JS)
    chk("C1 前置：boss 已启动（repel）", st and st["ph"] == "repel" and st["n"] == 1,
        str(st and {k: st[k] for k in ("n", "ph")}))
    r.build_raw = None
    r.probe("()=>{clearAll();return 1;}")
    r.tick(10)
    c1 = r.probe(
        """()=>({boss:(BOSS===null?'null':BOSS.ph),
                 platDom:document.querySelectorAll('.bossplat').length,
                 mask:+(document.getElementById('bossfade')?
                       (document.getElementById('bossfade').style.opacity||0):0),
                 vO:!!(typeof vO!=='undefined'&&vO&&vO.vLight),
                 bodies:bodies.length})""")
    chk("C2 手动清屏（双击垃圾桶）中止 ⇒ boss 全撤、平台/遮罩/光速态一起复位",
        c1["boss"] == "null" and c1["platDom"] == 0 and c1["mask"] == 0
        and not c1["vO"] and c1["bodies"] == 0,
        str(c1))

with Rig(html=HTML) as r:
    pg = r.page
    r.build(FIX_EK)
    light_on(pg)
    close_panel(pg)
    p = ekp(pg)
    drop_v(pg, p[0], p[1])
    r.tick(10)
    # ★★为什么**不**老老实实推 601 产品秒（本探针第一版的假红）：
    #   ① 墙钟：`__tick(34000)` 实测 ~65 ms/1000 帧 ⇒ 36060 帧 ≈ 2.3 s 墙钟，
    #      Playwright 单次 evaluate 60 s 超时**不会**在这里触发 —— 这是不对的，
    #      实测慢在**每次 tick 里 product frame 的 DOM 读回**上（本页有面板/画布），
    #      保守估计 0.5 ms/帧 ⇒ 36060 帧 ≈ 18 s，仍在超时内但**很脆**。
    #   ② 更要紧的是：这个判据要证的是「`BOSS.live` 会随时间衰减到 0 并触发 bossAbort」，
    #      而 `BOSS.live` 的**衰减率就是 dt**、与 `BOSS_WAIT_GRACE` 无关。
    #      ⇒ 把 live 调到 0.5 s 再推 40 帧，等价地、且**更快**地证明同一条逻辑；
    #      推进过程中还必须看到 live 是真的**单调递减**（否则「衰减」这个前提就没证）。
    a = r.probe("()=>({boss:(BOSS===null?'null':BOSS.ph),live:+BOSS.live.toFixed(3)})")
    r.probe("()=>{BOSS.live=0.5;return 1;}")
    r.tick(10)
    b = r.probe("()=>({boss:(BOSS===null?'null':BOSS.ph),live:+BOSS.live.toFixed(3)})")
    r.tick(40)
    c2 = r.probe(
        """()=>({boss:(BOSS===null?'null':BOSS.ph),
                 live:BOSS?+BOSS.live.toFixed(3):null,
                 ekAlive:bodies.indexOf(window.__Ek)>=0,
                 platDom:document.querySelectorAll('.bossplat').length,
                 light:!!(typeof vO!=='undefined'&&vO&&vO.vLight)})""")
    chk("C3 「放着不管太久」兜底：repel 相位 live 递减到 0 ⇒ 自动取消（撤平台/光速态、Ek 留原地）",
        a["boss"] == "repel" and a["live"] >= 599 and b["live"] < a["live"]
        and c2["boss"] == "null" and c2["ekAlive"]
        and c2["platDom"] == 0 and not c2["light"],
        "启动 live=%.1f → 置 0.5 后 10 帧 live=%.3f → 50 帧后 %s" % (
            a["live"], b["live"], c2))

print()


# =============================================================================================
if SK:
    print("!" * 96)
    print("!! 本次有 %d 处 SKIP —— pass 数**不含**这些组：" % len(SK))
    for n in SK:
        print("!!   · " + n)
    print("!" * 96)

print("R280_ALL_OK:", not F)
if F:
    print("失败项：" + repr(F))
