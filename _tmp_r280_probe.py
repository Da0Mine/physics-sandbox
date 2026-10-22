# -*- coding: utf-8 -*-
"""_tmp_r280_probe.py —— R132 BOSS 召唤全链路**探测版**（只打印，先量后改）。

为什么先做探测版：BOSS 是本轮新写的整块功能（7 处接入点 + 一个状态机），
第一遍跑必然有若干「我以为会 A、实际是 B」的地方。按项目纪律（先量后改），
先把每一步的**实测值**打出来，再据实测写 _diag_r280.py 的判据 —— 否则判据本身
就是猜的，跑绿也不能说明任何事。

夹具：_rig.py 手泵（固定 dt=1/60、每帧恰好 1 子步，可复现）+ **真实鼠标/键盘**
（boss 的三处接入点都长在真实事件通道上：右键→菜单→参数面板 keydown→dock 拖出→
画布 pointerup。合成事件绕不过 gdDown/菜单/promoteFreeLetter 这几条真链路。
★本文件头这条纪律沿用 _tmp_r261_ab2.py：跨文件复用探针前先确认入口有没有 html 通路）。
"""
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig              # noqa: E402
from _harness import dock_center  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
SHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_shot_r280")
if not os.path.isdir(SHOT):
    os.makedirs(SHOT)


def show(tag, obj):
    def safe(o, seen=None):
        if seen is None:
            seen = set()
        if isinstance(o, dict):
            if id(o) in seen:
                return "<cycle>"
            seen.add(id(o))
            return {k: safe(v, seen) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            if id(o) in seen:
                return "<cycle>"
            seen.add(id(o))
            return [safe(v, seen) for v in o]
        if isinstance(o, (str, int, float, bool)) or o is None:
            return o
        return "<" + type(o).__name__ + ">"

    print("  %-24s %s" % (tag, json.dumps(safe(obj), ensure_ascii=False)))


# ---- 夹具 ---------------------------------------------------------------------------------
# ½mv² 就是 WHOLE_PRESETS 里那一条（name='½mv²'）。不写死索引：按 name 找，找不到就报出来。
FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var ps=null,name='';
  for(var k=0;k<WHOLE_PRESETS.length;k++){
    if(String(WHOLE_PRESETS[k].name).indexOf('mv')>=0&&WHOLE_PRESETS[k].mem&&
       WHOLE_PRESETS[k].mem.length===3&&String(WHOLE_PRESETS[k].tex).indexOf('frac')<0){
      ps=WHOLE_PRESETS[k];name=String(ps.name);
      if(String(ps.name).charCodeAt(0)===189)break;      // ½ = U+00BD
    }
  }
  var Ek=spawnWhole(ps,700,420);
  window.__Ek=Ek;
  return {preset:name,isEk:bossIsEk(Ek),vCount:Ek.vCount,hasHalf:!!Ek.hasHalf,
          massG:Ek.massG?Ek.massG.ch:null,mem:Ek.mem.length,x:Ek.x,y:Ek.y,
          hasG:!!Ek.hasG,hasA:!!Ek.hasA,hasR:!!Ek.hasR,hasC:!!Ek.hasC,hasMu:!!Ek.hasMu,
          hasGrav:!!Ek.hasGrav,kind:Ek.kind};
}"""


def light_on(pg):
    """真实链路把面板 v 调成光速：右键面板 v → 菜单「参数」→ vsize 数字框按 c。"""
    c = dock_center(pg, "v")
    if not c:
        return {"ok": False, "why": "no dock v"}
    pg.mouse.click(c[0], c[1], button="right")
    pg.wait_for_timeout(220)
    p = pg.evaluate(
        """()=>{var it=document.querySelector('#menu [data-act="param"]');
             if(!it)return null;
             var r=it.getBoundingClientRect();
             return [r.x+r.width/2,r.y+r.height/2,r.width,r.height,
                     it.classList.contains('hide')];}""")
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
        """()=>({vLight_vO:!!(typeof vO!=='undefined'&&vO&&vO.vLight),
                 vLight_paramLetter:!!(paramLetter&&paramLetter.vLight),
                 vLight_paramBody:!!(paramBody&&paramBody.vLight),
                 bodyState:(paramBody&&paramBody.vLight)?'light':'normal',
                 val:(function(){for(var i=0;i<paramRows.length;i++){
                        if(paramRows[i].spec.key==='vsize')return paramRows[i].val.textContent;}
                      return null;})(),
                 slider:(function(){for(var i=0;i<paramRows.length;i++){
                        if(paramRows[i].spec.key==='vsize')
                          return {max:paramRows[i].sl.max,value:paramRows[i].sl.value};}
                      return null;})()})""")
    return dict({"ok": True, "paramItem": p}, **st)


def close_panel(pg):
    pg.mouse.click(420, 780)
    pg.wait_for_timeout(160)


def drop_v(pg, tx, ty):
    """真实鼠标：从面板 v 拖到画布 (tx,ty)。返回拖出后的克隆态。"""
    c = dock_center(pg, "v")
    if not c:
        return {"ok": False, "why": "no dock v"}
    pg.mouse.move(c[0], c[1])
    pg.wait_for_timeout(60)
    pg.mouse.down()
    pg.wait_for_timeout(60)
    pg.mouse.move((c[0] + tx) / 2, (c[1] + ty) / 2, steps=18)
    pg.mouse.move(tx, ty, steps=18)
    pg.wait_for_timeout(90)
    mid = pg.evaluate(
        """()=>({gk:grab.kind||null,
                 ch:grab.obj?grab.obj.ch:null,
                 vLight:!!(grab.obj&&grab.obj.vLight),
                 vGive:(grab.obj&&grab.obj.vGive!=null)?grab.obj.vGive:null,
                 tx:pointer.x,ty:pointer.y})""")
    pg.mouse.up()
    pg.wait_for_timeout(120)
    return mid


BOSS_JS = """()=>{
  var B=BOSS;
  if(!B)return null;
  var rows=document.querySelectorAll('.bossplat .bossline');
  var out={n:B.n,ph:B.ph,t:+(B.t||0).toFixed(3),live:+(B.live||0).toFixed(1),
           y:(B.y!=null)?+B.y.toFixed(1):null,
           baseY:B.baseY,rowW:B.rowW,off:+(B.off||0).toFixed(2),
           reveal:B.reveal,total:(typeof bossTotalItems==='function')?bossTotalItems():-1,
           frozenEk:!!B._frozenEk,
           ekY:(B.ek&&!B.ek.dead)?+B.ek.y.toFixed(1):null,
           ekFrozen:!!(B.ek&&B.ek._bossFrozen),
           domLines:rows.length,
           mask:+(document.getElementById('bossfade')?
                  document.getElementById('bossfade').style.opacity||0:0)};
  out.rows=[];
  for(var i=0;i<rows.length;i++){
    var R=rows[i];
    var ph=R.querySelector('.bosstrack');
    out.rows.push({y:R.style.transform, tx:ph?ph.style.transform:null,
                   items:R.querySelectorAll('.bossterm').length,
                   opac:(R.querySelector('.bossterm')?R.querySelector('.bossterm').style.opacity:null)});
  }
  return out;
}"""

with Rig(html=HTML) as r:
    pg = r.page

    print("=" * 92)
    print("臂 A —— BOSS 全链路（真实鼠标：右键面板 v → 参数 → 输入 c → 拖到 ½mv²，共 3 次）")
    print("=" * 92)

    fx = r.build(FIX)
    show("0 夹具（½mv²）", fx)

    lite = light_on(pg)
    show("1 面板输入 c", lite)
    pg.screenshot(path=os.path.join(SHOT, "a1_light.png"))
    close_panel(pg)

    def ekp():
        return pg.evaluate("()=>[window.__Ek.x,window.__Ek.y]")

    # ---- 第 1 次 ----
    p = ekp()
    d1 = drop_v(pg, p[0], p[1])
    show("2 第1次拖出（克隆）", d1)
    r.tick(3)
    show("3 第1次放置后", r.probe(BOSS_JS))
    r.tick(40)
    show("4 排斥 40 帧后", r.probe(BOSS_JS))

    # ---- 第 2 次 ----
    p = ekp(); show("    (Ek 现位置)", [round(p[0], 1), round(p[1], 1)])
    d2 = drop_v(pg, p[0], p[1])
    show("5 第2次拖出", d2)
    r.tick(3)
    show("6 第2次放置后", r.probe(BOSS_JS))
    r.tick(40)
    show("    (2 次后 Ek)", r.probe("()=>[Math.round(window.__Ek.x),Math.round(window.__Ek.y)]"))

    # ---- 第 3 次 ----
    p = ekp(); show("    (Ek 现位置)", [round(p[0], 1), round(p[1], 1)])
    d3 = drop_v(pg, p[0], p[1])
    show("7 第3次拖出", d3)
    r.tick(3)
    show("8 第3次放置后（融合）", r.probe(BOSS_JS))

    for k in range(1, 7):
        r.tick(20)
        s = r.probe(BOSS_JS)
        pp = r.probe(
            """()=>{var n=0,s2=0,mn=1e9;for(var i=0;i<particles.length;i++){
                 var q=particles[i];if(!q.seek)continue;
                 var dd=Math.hypot(q.seek.x-q.x,q.seek.y-q.y);
                 n++;s2+=dd;if(dd<mn)mn=dd;}
                 return {seek:n,avg:n?+(s2/n).toFixed(1):null,min:n?+mn.toFixed(1):null,
                         total:particles.length};}""")
        print("    · rise %3d 帧  ph=%-7s ekY=%-6s 粒子%s" %
              (k * 20, s and s["ph"], s and s["ekY"], pp))
        if s and s["ph"] == "rise":
            pg.wait_for_timeout(120)
            pg.screenshot(path=os.path.join(SHOT, "a2_rise.png"))

    for k in range(1, 13):
        r.tick(20)
        s = r.probe(BOSS_JS)
        print("    · burst/build %2d 帧  ph=%-9s reveal=%3s/%3s  domLines=%s  mask=%s" %
              (k * 20, s and s["ph"], s and s["reveal"], s and s["total"],
               s and s["domLines"], s and s["mask"]))
        if s and s["ph"] == "platform":
            break
    plat = r.probe(BOSS_JS)
    show("9 平台成立", plat)
    # —— 截图前必须给**真实时间**：项飞入用的是 CSS transition(.55s)，手泵把 100 帧压进
    #    几毫秒真实时间 ⇒ transition 还停在起始态（opacity≈0），截图会误判成"公式看不见"。
    pg.wait_for_timeout(900)
    pg.screenshot(path=os.path.join(SHOT, "a3_platform.png"))

    print("  --- 平台三行（同帧）---")
    if plat and plat["rows"]:
        for i, row in enumerate(plat["rows"]):
            print("      行%d  y=%-42s tx=%-40s items=%s" %
                  (i, row["y"], row["tx"], row["items"]))
    phs = r.probe("()=>(BOSS&&BOSS.rows)?BOSS.rows.map(function(R){return +R.ph.toFixed(4);}):null")
    show("    三行相位 ph", phs)

    print("  --- 泰勒系数（n=1..6 判约分；n=30 判 BigInt）---")
    tex = r.probe("()=>{var o=[];for(var n=1;n<=6;n++)o.push(bossTermTex(n));"
                  "o.push('BIG:'+bossTermTex(30));return o;}")
    for i, t in enumerate(tex):
        print("      n=%-3s %s" % (i + 1 if i < 6 else "30", t))
    print("  --- 平台首行前 3 项的真实 HTML（验证 \\frac 渲染成分数）---")
    html = r.probe(
        """()=>{var sp=document.querySelectorAll('.bossplat .bossterm');
             var o=[];for(var i=0;i<3;i++)if(sp[i])o.push(sp[i].innerHTML);return o;}""")
    for h in html:
        print("      " + h[:150])

    print("  --- 平台期间逐帧（验证左右同相 / 上下异相 / 行距保障）---")
    trk = []
    for k in range(14):
        r.tick(10)
        s = r.probe(
            """()=>{var B=BOSS;if(!B||!B.rows)return null;
                 var ys=[],txs=[];
                 for(var i=0;i<B.rows.length;i++){
                   var m=/translate3d\\(0px,\\s*([-\\d.]+)px/.exec(B.rows[i].el.style.transform);
                   ys.push(m?parseFloat(m[1]):null);
                   txs.push(B.rows[i].track.style.transform);
                 }
                 return {y:ys,tx:txs,off:+B.off.toFixed(2)};}""")
        if s:
            trk.append(s)
            print("      y=%-28s off=%-8s tx同相=%s" % (
                [round(v, 2) for v in s["y"]], s["off"], len(set(s["tx"])) == 1))
    if trk:
        cols = list(zip(*[t["y"] for t in trk]))
        ext = [(round(min(c), 2), round(max(c), 2)) for c in cols]
        print("      三行 y 极值 [min,max]：", ext)
        if len(ext) >= 2:
            # ★★方向（先量后改）：y = baseY + (i-(N-1)/2)*LH + dy ⇒ **i 越大 y 越大 = 越靠下**。
            #   所以 rows[0] 是「上行」（y 最小），相邻对是 (0,1)、(1,2)。
            #   保障条件 = min(y[i+1]) - max(y[i]) > 2*AMP。
            #   首版探针把方向写反了（拿行0最低减行1最高），量出 -80 的假红。
            gaps = [round(ext[i + 1][0] - ext[i][1], 2) for i in range(len(ext) - 1)]
            print("      ★相邻行间隙 min(下行) - max(上行) =", gaps,
                  "（要求 > 2*BOSS_AMP = 22）")
            print("      ★全程严格行序（行0 恒在行1 上）：",
                  all(all(row[i] < row[i + 1] for i in range(len(row) - 1))
                      for row in [t["y"] for t in trk]))

    print("  --- 3 秒 HOLD → fade（★逐帧记 mask 台阶）---")
    seq = []
    for k in range(1, 240):
        r.tick(4)
        s = r.probe(BOSS_JS)
        if s is None:
            print("      第 %d 帧  已收尾（BOSS=null）" % (k * 4))
            break
        seq.append((round(s["t"], 3), s["mask"]))
        if k % 15 == 0:
            print("      %4d 帧  ph=%-9s t=%.2f  mask=%s" % (k * 4, s["ph"], s["t"], s["mask"]))
        if s["ph"] == "fade" and s["mask"] > 0.5 and not os.path.exists(
                os.path.join(SHOT, "a4_dark.png")):
            pg.wait_for_timeout(120)
            pg.screenshot(path=os.path.join(SHOT, "a4_dark.png"))
    if seq:
        changes = []
        last = None
        for t, m in seq:
            if m != last:
                changes.append((t, m))
                last = m
        print("      ★mask 台阶序列（时间, 值）:", changes)
    r.tick(120)

    fin = r.probe(
        """()=>({boss:(BOSS===null?'null':BOSS.ph),
                 platDom:document.querySelectorAll('.bossplat').length,
                 fadeDom:!!document.getElementById('bossfade'),
                 mask:(document.getElementById('bossfade')?
                       document.getElementById('bossfade').style.opacity:null),
                 bodies:bodies.length,
                 freeL:freeL.length,
                 freeV:(function(){var n=0;for(var i=0;i<freeL.length;i++)
                          if(freeL[i].ch==='v'&&!freeL[i].dead)n++;return n;})(),
                 vLight_vO:!!(typeof vO!=='undefined'&&vO&&vO.vLight),
                 vLight_lit:!!(window.__lit&&window.__lit.vLight),
                 timeScale:TIME_SCALE})""")
    show("10 收尾后", fin)
    pg.screenshot(path=os.path.join(SHOT, "a5_finish.png"))

    err = r.errors()
    show("11 JS 异常", {"err": err["err"], "n": len(err["errs"]), "first": err["errs"][:2]})

    # ---- 臂 B：负对照 ----------------------------------------------------------------
    print()
    print("=" * 92)
    print("臂 B —— 负对照（尺子有牙吗）：普通 v 落到 ½mv² 上，**不应**触发 boss")
    print("=" * 92)
    r.reload()
    fx2 = r.build(FIX)
    show("0 夹具", {"isEk": fx2["isEk"], "mem": fx2["mem"]})
    # 不输入 c，直接从面板把 v 拖上去
    d = drop_v(pg, fx2["x"], fx2["y"])
    show("1 普通 v 拖出", d)
    r.tick(40)
    neg = r.probe(
        """()=>({boss:(BOSS===null?'null':('n='+BOSS.n+' ph='+BOSS.ph)),
                 ekMem:(window.__Ek?window.__Ek.mem.length:-1),
                 ekVCount:(window.__Ek?window.__Ek.vCount:-1),
                 ekBodies:bodies.indexOf(window.__Ek)>=0})""")
    show("2 放置后（应为 boss=null）", neg)

    # 再放一次光速 v 到**非** ½mv² 上
    lite2 = light_on(pg)
    show("3 面板输入 c", {"ok": lite2.get("ok")})
    close_panel(pg)
    from _harness import drag_letter  # noqa: E402
    d = drop_v(pg, 300, 700)          # 空白处
    r.tick(40)
    neg2 = r.probe(
        """()=>({boss:(BOSS===null?'null':('n='+BOSS.n+' ph='+BOSS.ph)),
                 freeV:(function(){var n=0;for(var i=0;i<freeL.length;i++)
                          if(freeL[i].ch==='v'&&!freeL[i].dead)n++;return n;})()})""")
    show("4 光速 v 落到空白（应为 boss=null）", neg2)

    err2 = r.errors()
    show("5 JS 异常", {"err": err2["err"], "n": len(err2["errs"]), "first": err2["errs"][:2]})

print("TMP_R280_PROBE_DONE")
