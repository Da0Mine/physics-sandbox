# -*- coding: utf-8 -*-
"""R283 验收仪器：用户四条抱怨的**修后客观量**（先量后改，不入册）。

对应用户原话（逐字）：
  ① 「那个 mv²/2 这个式子应该一直不消失才对啊，融合后飞到屏幕中央」
  ② 「其他字符开始从虚空中汇聚组成完整表达式（那些字符要逐个或几个快速汇聚，
     而不是一个一个大的表达式完整的显示）」
  ③ 「且字符大小要和原来的一样啊」—— 基准 = 融合前 Ek 本体的字形高度
  ④ 「第一行写满后触及到右边的墙，然后从左边出来啊，就好像有传送门一样，
     让整个式子在屏幕上从左到右完整的显示」

判据（全部用**末态 + 绝对量**）：
  T1  Ek 在 rise 末帧的 x ≈ W/2（|Δ| ≤ 1px）、y ≈ max(150, H*0.22)
  T2  Ek 在 shake / build / platform 全程 `bodies` 里都在（不消失）
  T3  平台每行 `.bossterm` 字号 == 48px（== Ek 字形高）
  T4  每行「平台上真实内容宽」== rowW（误差 ≤ 0.5px）⇒ 首项贴左、末项贴右
  T5  三副本首尾相接 ⇒ 左边缘无空洞（off 任意取值下 cov 起点 ≤ 0）
  T6  build 相位逐字符（可见 `.bcharg` 数随时间**单调增**，且步长 ≈ 1~4 字/帧）
  T7  收尾后 Ek 被清干净（bossFinish 后 bodies 里无 `_bossKept`）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig              # noqa: E402
from _harness import dock_center  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

# ★判据用的产品常量镜像（改产品须同步；不镜像产品运行值，只镜像**门槛**）
BOSS_AMP_CHECK = 11.0        # BOSS_AMP：Ek 墨迹底 到 平台首行盒顶 的最小容许间距

# ★★T9/T10 的解析量法（R132-6 用）：**质心水平条带内最长连续近黑行程** = 分数线宽。
#   ⛔绝不可以用「canvas 全屏近黑像素 bbox」——`bossBurst()` 同帧撒 240 颗粒子，
#     粒子 bbox 会从 15px 膨胀到 441px，量到的不是分数线（第一版量尺就栽在这）。
JM2 = r"""()=>{
  var Ek=window.__Ek;if(!Ek)return null;
  var cvs=document.getElementById('cv');
  var ctx=cvs.getContext('2d'),Wc=cvs.width,Hc=cvs.height;
  var img=ctx.getImageData(0,0,Wc,Hc).data;
  function dark(x,y){var o=((y|0)*Wc+(x|0))*4;
    return img[o+3]>200&&img[o]<80&&img[o+1]<80&&img[o+2]<80;}
  var best=0;
  for(var dy=-8;dy<=8;dy++){
    var y=Math.round(Ek.y+dy);
    if(y<0||y>=Hc)continue;
    var run=0;
    for(var x=0;x<Wc;x++){
      if(dark(x,y)){run++;if(run>best)best=run;}else run=0;}}
  var g0=1e9,g1=-1,gt=1e9,gb=-1;
  for(var i=0;i<Ek.glyphs.length;i++){
    var g=Ek.glyphs[i];
    if(!g||g.dead||!g.el)continue;
    if(g.el.style.display==='none')continue;
    var rr=g.el.getBoundingClientRect();
    if(rr.width<0.05)continue;
    if(rr.left<g0)g0=rr.left;if(rr.right>g1)g1=rr.right;
    if(rr.top<gt)gt=rr.top;if(rr.bottom>gb)gb=rr.bottom;}
  return {pop:+(Ek.pop||0).toFixed(3),barW:best,
          glyW:(g1>g0?+(g1-g0).toFixed(1):-1),
          glyH:(gb>gt?+(gb-gt).toFixed(1):-1)};}"""

FIX_EK = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  var ps=null,name='';
  for(var k=0;k<WHOLE_PRESETS.length;k++){
    var q=WHOLE_PRESETS[k];
    if(q.mem&&q.mem.length===3&&!/frac/.test(String(q.tex))&&q.mem[0]===HALF
       &&q.mem[1]==='v'&&q.mem[2]==='v'){ps=q;name=String(q.name);break;}
  }
  if(!ps)return {found:false};
  var Ek=spawnWhole(ps,700,420);
  window.__Ek=Ek;
  return {found:true,preset:name,isEk:bossIsEk(Ek)};
}"""


def light_on(pg):
    c = dock_center(pg, "v")
    if not c:
        return False
    pg.mouse.click(c[0], c[1], button="right")
    pg.wait_for_timeout(220)
    p = pg.evaluate(
        """()=>{var it=document.querySelector('#menu [data-act="param"]');
             if(!it||it.classList.contains('hide'))return null;
             var r=it.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
    if not p:
        return False
    pg.mouse.click(p[0], p[1])
    pg.wait_for_timeout(240)
    n = pg.evaluate(
        """()=>{for(var i=0;i<paramRows.length;i++){
             if(paramRows[i].spec.key==='vsize'){
               var r=paramRows[i].nu.getBoundingClientRect();
               return [r.x+r.width/2,r.y+r.height/2];}}
             return null;}""")
    if not n:
        return False
    pg.mouse.click(n[0], n[1])
    pg.keyboard.press("c")
    pg.wait_for_timeout(160)
    return True


def close_panel(pg):
    pg.mouse.click(420, 800)
    pg.wait_for_timeout(160)


def drop_v(pg, tx, ty):
    c = dock_center(pg, "v")
    if not c:
        return False
    pg.mouse.move(c[0], c[1])
    pg.wait_for_timeout(50)
    pg.mouse.down()
    pg.wait_for_timeout(50)
    pg.mouse.move((c[0] + tx) / 2, (c[1] + ty) / 2, steps=16)
    pg.mouse.move(tx, ty, steps=16)
    pg.wait_for_timeout(80)
    pg.mouse.up()
    pg.wait_for_timeout(140)
    return True


SNAP = r"""()=>{
  /* ★★有效透明度 = 自身 opacity × 所有祖先 opacity 之积（CSS opacity 沿 DOM 树相乘）。
   *  本会话踩过的坑：探针只量 `.bcharg` 自己的 computed opacity ⇒
   *  项容器 `opacity:0` 时内部字符明明全不可见，探针却报「可见」，
   *  于是 `contentW=1400` 全绿、截图里却**整块平台空白**。 */
  function effOp(el){
    var o=1,cur=el;
    while(cur&&cur.nodeType===1){
      var v=parseFloat(getComputedStyle(cur).opacity);
      if(!isNaN(v))o*=v;
      cur=cur.parentElement;
    }
    return o;
  }
  window.__effOp=effOp;
  var B=BOSS; if(!B)return {gone:true};
  var Ek=B.ek;
  var o={ph:B.ph,t:+(B.t).toFixed(3),live:+(B.live).toFixed(3),
         x:+B.x.toFixed(1),y:+B.y.toFixed(1),
         x0:B.x0,x1:B.x1,y0:B.y0,y1:B.y1,
         W:W,H:H,rowW:B.rowW,
         ekGone:!Ek||!!Ek.dead||bodies.indexOf(Ek)<0,
         ekX:Ek?+Ek.x.toFixed(1):null,ekY:Ek?+Ek.y.toFixed(1):null,
         kept:!!(Ek&&Ek._bossKept),
         reveal:B.reveal,revealT:+(B.revealT||0).toFixed(3),
         nch:(typeof bossTotalChars==='function')?bossTotalChars():-1};
  /* 平台每行：真实内容宽 vs 行宽；字号；可见字符数 */
  var lines=document.querySelectorAll('.bossplat .bossline');
  var L=[];
  for(var i=0;i<lines.length;i++){
    var tr=lines[i].querySelector('.bosstrack');
    var grp0=tr?tr.children[0]:null;
    var spans=grp0?grp0.querySelectorAll('.bossterm'):[];
    var cw=0,fs=null,nvis=0,nch=0,hmax=0;
    var gl0=null,gr0=null;
    for(var k=0;k<spans.length;k++){
      var rr=spans[k].getBoundingClientRect();
      if(fs===null&&rr.width>0.5)fs=getComputedStyle(spans[k]).fontSize;
      if(rr.width<0.5)continue;
      if(gl0===null)gl0=+rr.left.toFixed(1);
      gr0=+rr.right.toFixed(1);
      cw=Math.max(cw,rr.right-grp0.getBoundingClientRect().left);
      hmax=Math.max(hmax,rr.height);
      var cks=spans[k].querySelectorAll('.bcharg');
      nch+=cks.length;
      for(var ci=0;ci<cks.length;ci++){
        var cc=cks[ci];
        var cr0=cc.getBoundingClientRect();
        if(cr0.width<0.05)continue;
        if(effOp(cc)>0.05)nvis++;
      }
    }
    L.push({nspans:spans.length,contentW:+cw.toFixed(2),fs:fs,
            nvis:nvis,nchars:nch,hmax:+hmax.toFixed(2),
            firstL:gl0,lastR:gr0});
  }
  o.lines=L;
  /* 可见字符总数（第一遍副本） */
  var tv=0;for(var q=0;q<L.length;q++)tv+=L[q].nvis;
  o.visTotal=tv;
  /* 平台项数 */
  o.nItems=(typeof bossTotalItems==='function')?bossTotalItems():-1;
  return o;
}"""

print("=" * 96)
print("R283 验收 —— 用户四条抱怨的修后客观量")
print("=" * 96)

fails = []
with Rig(html=HTML) as r:
    pg = r.page
    fx = r.build(FIX_EK)
    print("\n[夹具] %s" % fx)
    if not fx.get("found"):
        print("!! 夹具建不起来，退出")
        sys.exit(1)

    g0 = r.probe(
        """()=>{var Ek=window.__Ek;var hs=[];
             for(var i=0;i<Ek.glyphs.length;i++){var g=Ek.glyphs[i];
               if(!g||g.dead||!g.el)continue;
               var rr=g.el.getBoundingClientRect();
               if(rr.height>0.5)hs.push(+rr.height.toFixed(2));}
             return {hs:hs,sc:+(Ek.sc||1).toFixed(3),ng:Ek.glyphs.length};}""")
    print("  融合前 Ek 字形高 hs=%s  sc=%s" % (g0["hs"], g0["sc"]))
    EKH = max(g0["hs"]) if g0["hs"] else 48.0

    light_on(pg)
    close_panel(pg)
    for n in (1, 2, 3):
        p = pg.evaluate("()=>[window.__Ek.x,window.__Ek.y]")
        drop_v(pg, p[0], p[1])
        r.tick(12)
    r.tick(30)

    # ---------- T2a：爆发的瞬间 Ek 是否还在 ----------
    sw = r.probe(SNAP)
    print("\n[融合完成] ph=%s  Ek.kept=%s  x1=%s y1=%s  rowW=%s"
          % (sw.get("ph"), sw.get("kept"), sw.get("x1"), sw.get("y1"), sw.get("rowW")))
    ob = r.probe("()=>{var Ek=window.__Ek;return {inB:!!Ek&&bodies.indexOf(Ek)>=0,"
                 "frozen:!!(Ek&&Ek._bossFrozen),dead:!!(Ek&&Ek.dead)};}")
    print("  → T2a Ek 在 bodies=%s frozen=%s dead=%s" % (ob["inB"], ob["frozen"], ob["dead"]))
    if not ob["inB"] or ob["dead"]:
        fails.append("T2a 融合后 Ek 消失了")

    # ---------- T1：rise 末帧落点 ----------
    rise_trace = []
    for i in range(200):
        s = r.probe(SNAP)
        rise_trace.append((s["ph"], s["x"], s["y"], s["ekX"], s["ekY"]))
        if s["ph"] != "rise":
            break
        r.tick(1)
    last_rise = [q for q in rise_trace if q[0] == "rise"][-1]
    W = sw["W"]
    H = sw["H"]
    want_x = W / 2.0
    want_y = max(150, round(H * 0.22))
    print("\n[T1] rise 轨迹 %d 帧, 末帧 ph=%s x=%s y=%s (Ek x=%s y=%s)"
          % (len(rise_trace), last_rise[0], last_rise[1], last_rise[2],
             last_rise[3], last_rise[4]))
    print("     目标中心 x=%.1f y=%s  ⇒ |Δx|=%.2f |Δy|=%.2f"
          % (want_x, want_y, abs(last_rise[1] - want_x), abs(last_rise[2] - want_y)))
    if abs(last_rise[1] - want_x) > 1.0:
        fails.append("T1 Ek 未落在屏幕中央 x (=%s)" % last_rise[1])
    if abs(last_rise[2] - want_y) > 1.0:
        fails.append("T1 Ek 未落在 y1 (=%s)" % last_rise[2])

    # ---------- T2b：shake 期间 Ek 还在 ----------
    sh = r.probe(SNAP)
    ob2 = r.probe("()=>{var Ek=window.__Ek;return {inB:!!Ek&&bodies.indexOf(Ek)>=0,"
                  "dead:!!(Ek&&Ek.dead)};}")
    print("[T2b] shake 开始时 ph=%s Ek inBodies=%s dead=%s"
          % (sh["ph"], ob2["inB"], ob2["dead"]))
    if not ob2["inB"] or ob2["dead"]:
        fails.append("T2b shake 期间 Ek 消失了")
    if not sh.get("kept"):
        fails.append("T2b Ek 未被标记 _bossKept（收尾清不掉）")

    # ---------- T3/T4：平台几何 ----------
    while True:
        s2 = r.probe(SNAP)
        if not s2 or s2.get("gone") or s2["ph"] == "platform":
            break
        r.tick(1)
    pg.wait_for_timeout(900)
    s3 = r.probe(SNAP)
    print("\n[T3] 平台每行字号: %s   （融合前 Ek 字形高 %s）"
          % ([l["fs"] for l in s3["lines"]], EKH))
    print("[T3b] 每行项高 hMax: %s   （恒等 97.81 = 48px 下 \\frac 的真实高）"
          % [l["hmax"] for l in s3["lines"]])
    if any(l["fs"] != "48px" for l in s3["lines"]):
        fails.append("T3 平台字号不是 48px: %s" % [l["fs"] for l in s3["lines"]])

    # ---------- T4：项盒间距**处处相等**（行内 vs 跨副本）—— 传送门周期性的解析判据 ----------
    gaps = r.probe(
        """()=>{var out=[];
             for(var i=0;i<BOSS.rows.length;i++){
               var R=BOSS.rows[i],m=R.lefts.length;
               var inner=[];
               for(var j=0;j+1<m;j++)
                 inner.push(+(R.lefts[j+1]-R.lefts[j]-R.items[j].wUse).toFixed(3));
               /* 跨副本：末项盒右缘 → (W) → 下一副本首项盒左缘 */
               var seam=+(BOSS.rowW-R.lefts[m-1]-R.items[m-1].wUse
                          +R.lefts[0]).toFixed(3);
               out.push({m:m,g:+R.gap.toFixed(3),inner:inner,seam:seam,
                         sumW:+R.items.reduce(function(a,it){return a+it.wUse;},0)
                              .toFixed(3),
                         rowW:BOSS.rowW});}
             return out;}""")
    for i, gp in enumerate(gaps):
        allg = gp["inner"] + [gp["seam"]]
        spread = max(allg) - min(allg)
        print("     行%d m=%d  解析 g=%.3f  行内间距=%s  跨副本间距=%.3f  极差=%.4f"
              % (i, gp["m"], gp["g"], gp["inner"], gp["seam"], spread))
        print("          ΣwUse=%.3f  m·g=%.3f  和=%.3f  行宽=%s"
              % (gp["sumW"], gp["m"] * gp["g"], gp["sumW"] + gp["m"] * gp["g"], gp["rowW"]))
        if spread > 0.01:
            fails.append("T4 行%d 间距不齐（极差 %.4f）" % (i, spread))
        if abs(gp["sumW"] + gp["m"] * gp["g"] - gp["rowW"]) > 0.02:
            fails.append("T4 行%d ΣwUse+m·g != 行宽" % i)

    # ---------- T5：传送门 = 「接缝看不出来」。两层判据 ----------
    # T5a 结构层：屏幕空间内**所有**项盒空隙必须恒 == g（不存在异常大洞）
    # T5b 视觉层：跨副本的**墨水间隙**必须落在行内墨水间隙的分布区间内
    holes = []
    for offk in (0, 137, 700, 1399):
        r.probe("(v)=>{BOSS.off=v;BOSS.ph='platform';"
                "for(var i=0;i<BOSS.rows.length;i++){var R=BOSS.rows[i];"
                "for(var j=0;j<R.items.length;j++){R.items[j].el.style.opacity='1';}}"
                "bossPlatLayout();return 1;}", offk)
        cov = r.probe(
            """()=>{var line=document.querySelector('.bossplat .bossline');
                 var tr=line.querySelector('.bosstrack');
                 var out=[];
                 for(var g=0;g<tr.children.length;g++){
                   var grp=tr.children[g];
                   var spans=grp.querySelectorAll('.bossterm');
                   for(var i=0;i<spans.length;i++){
                     var rr=spans[i].getBoundingClientRect();
                     if(rr.width<0.5)continue;
                     out.push([rr.left,rr.right]);
                   }
                 }
                 out.sort(function(a,b){return a[0]-b[0];});
                 /* ★不许把项盒裁剪到 [0,W] 再算间隙（跨视口边界的项会被截断
                  *  ⇒ 造出假空隙，实测 off=1399 时报出 [1,24.11] 两个假洞）。
                  *  改用**未截断**几何：间隙取实值，只保留**中点落在窗口内**的。 */
                 var gp=[];
                 for(var k=0;k+1<out.length;k++){
                   var gap=out[k+1][0]-out[k][1];
                   var mid=(out[k+1][0]+out[k][1])/2;
                   if(mid>0.5&&mid<W-0.5)gp.push(+gap.toFixed(2));
                 }
                 return {gaps:gp};}""")
        gs = cov["gaps"]
        gg = gaps[0]["g"]
        bad = [x for x in gs if abs(x - gg) > 0.5]
        print("      off=%4d 屏幕空隙 n=%d  实际值域=[%.2f,%.2f]  解析 g=%.3f  异常=%s"
              % (offk, len(gs), min(gs) if gs else -1, max(gs) if gs else -1, gg, bad))
        if bad:
            holes.append((offk, bad))
    if holes:
        fails.append("T5a 屏幕存在异常大的空隙（接缝可见）: %s" % holes)

    # T5b 视觉层：接缝墨水间隙 vs 行内墨水间隙分布
    print("\n     [T5b] 墨水间隙均匀度（px）")
    for i, gp in enumerate(gaps):
        r.probe("(v)=>{BOSS.off=v;BOSS.ph='platform';bossPlatLayout();return 1;}", 0)
        ink = r.probe(
            """()=>{var R=BOSS.rows[%d];
                 var g0=document.querySelectorAll('.bossplat .bossline')[%d];
                 var tr=g0.querySelector('.bosstrack'),grp=tr.children[0];
                 var gL=grp.getBoundingClientRect().left;
                 function inked(el){
                   var cks=el.querySelectorAll('.bcharg');
                   var L=null,Rr=null;
                   for(var c=0;c<cks.length;c++){
                     var cr=cks[c].getBoundingClientRect();
                     if(cr.width<0.05)continue;
                     if(L===null)L=cr.left;Rr=cr.right;
                   }
                   return L===null?null:[L-gL,Rr-gL];
                 }
                 var inks=[];
                 for(var j=0;j<R.items.length;j++){
                   var q=inked(R.items[j].el);inks.push(q);}
                 var inner=[];
                 for(var k=0;k+1<inks.length;k++)
                   if(inks[k]&&inks[k+1])inner.push(+(inks[k+1][0]-inks[k][1]).toFixed(2));
                 var seam=+((BOSS.rowW-inks[inks.length-1][1])+inks[0][0]).toFixed(2);
                 /* 屏幕层同样量一次「跨视口边」的墨水间隙 */
                 return {inner:inner,seam:seam};}""" % (i, i))
        allv = ink["inner"] + [ink["seam"]]
        print("      行%d 行内=%s  接缝=%.2f  值域=[%.2f,%.2f]  接缝在值域内=%s"
              % (i, ink["inner"], ink["seam"], min(allv), max(allv),
                 min(allv) - 0.01 <= ink["seam"] <= max(allv) + 0.01))
        if not (min(allv) - 0.01 <= ink["seam"] <= max(allv) + 0.01):
            fails.append("T5b 行%d 接缝墨水间隙 %.2f 不在行内值域 [%.2f,%.2f] 内"
                         % (i, ink["seam"], min(allv), max(allv)))

    # ---------- T8：Ek 与平台**不重叠**（用户「mv²/2 一直不消失」⇒ 它必须看得清） ----------
    ov = r.probe(
        """()=>{var Ek=BOSS.ek;
             if(!Ek||Ek.dead)return {gone:true};
             /* Ek 墨迹底（与 render 用同一套字形几何） */
             var y1=0;
             for(var i=0;i<Ek.glyphs.length;i++){
               var g=Ek.glyphs[i];
               if(!g||g.dead||!g.el)continue;
               var r=g.el.getBoundingClientRect();
               if(r.width<0.1)continue;
               y1=Math.max(y1,r.bottom);
             }
             /* 平台第一行**盒顶**（含抖动振幅余量） */
             var line=document.querySelector('.bossplat .bossline');
             if(!line)return {gone:true};
             var lr=line.getBoundingClientRect();
             return {ekBottom:+y1.toFixed(1),lineTop:+lr.top.toFixed(1),
                     gap:+(lr.top-y1).toFixed(1),
                     baseY:BOSS.baseY,H:H,rowH:BOSS_ROW_H,amp:BOSS_AMP};}""")
    print("\n[T8] Ek 墨迹底=%.1f  平台第一行盒顶=%.1f  间距=%.1f px  (baseY=%s H=%s)"
          % (ov["ekBottom"], ov["lineTop"], ov["gap"], ov["baseY"], ov["H"]))
    if ov["gap"] < BOSS_AMP_CHECK:
        fails.append("T8 Ek 与平台重叠/过近（间距 %.1f < %.1f）"
                     % (ov["gap"], BOSS_AMP_CHECK))

    # ---------- T6：build 逐字符 ----------
    r.probe("()=>{BOSS.ph='build';BOSS.t=0;BOSS.reveal=0;BOSS.revealT=0;"
            "for(var i=0;i<BOSS.chars.length;i++){var c=BOSS.chars[i];"
            "if(c){c.style.transition='none';c.style.opacity='0';"
            "c.style.transform='translate(60px,0) scale(1.5)';}}return 1;}")
    seq = []
    for i in range(180):
        s = r.probe(SNAP)
        seq.append((s["ph"], s["reveal"], s["visTotal"]))
        if s["ph"] != "build":
            break
        r.tick(1)
    print("\n[T6] build 逐字符：共 %d 帧" % len(seq))
    print("     reveal 序列(前12) %s ... 末值=%s"
          % ([q[1] for q in seq[:12]], seq[-1][1]))
    print("     可见字符序列(前12) %s ... 末值=%s"
          % ([q[2] for q in seq[:12]], seq[-1][2]))
    steps = [seq[i + 1][1] - seq[i][1] for i in range(len(seq) - 1)]
    mono = all(s >= 0 for s in steps)
    print("     步长 min=%s max=%s 单调不减=%s" % (min(steps) if steps else None,
                                                 max(steps) if steps else None, mono))
    if not mono:
        fails.append("T6 reveal 非单调")
    if steps and max(steps) > 8:
        fails.append("T6 单帧字符数 %s 过大（退化成整项）" % max(steps))
    if steps and max(steps) < 1:
        fails.append("T6 完全没有逐字符推进")

    # ---------- T9/T10：★R132-6 爆发脉冲的「同口径缩放」（注入法，避开爆发粒子）----------
    #   ★放在 T7（收尾）**之前**：此刻会话仍活着、Ek 仍在平台上，直接注入 pop 最省事。
    #   ★为什么必须注入而不是等真实的 bossBurst：那会同时撒 240 颗粒子，
    #     全屏墨水 bbox 被粒子撑到 400+px ⇒ 量不到分数线（第一版量尺就栽在这）。
    def _pop_shrink(popv):
        pg.evaluate("(p)=>{window.__Ek.pop=p;return 1;}", popv)
        r.tick(1)
        pg.evaluate("(p)=>{window.__Ek.pop=p;return 1;}", popv)   # 抗一帧衰减
        return r.probe(JM2)

    q0 = _pop_shrink(0.0)
    q9 = _pop_shrink(0.9)
    b_r = (q9["barW"] / q0["barW"]) if (q0["barW"] and q9["barW"]) else -1
    g_r = (q9["glyH"] / q0["glyH"]) if (q0["glyH"] and q9["glyH"]) else -1
    ratio9 = (b_r / g_r) if (g_r and g_r > 0) else 999
    print("\n[T9] 脉冲同口径：pop 0→0.9  分数线宽 %s→%s（收缩比 %.4f）  字形并集高 %s→%s"
          "（收缩比 %.4f）  ★两者之比=%.3f"
          % (q0["barW"], q9["barW"], b_r, q0["glyH"], q9["glyH"], g_r, ratio9))
    if not (0.30 <= b_r <= 0.85):
        fails.append("T9 分数线不随脉冲缩放（收缩比 %.4f，应 0.30..0.85）" % b_r)
    if ratio9 > 1.10:
        fails.append("T9 分数线与字形缩放**不同口径**（之比 %.3f > 1.10）" % ratio9)

    ar0 = (q0["glyW"] / q0["glyH"]) if q0["glyH"] else 0
    ar9 = (q9["glyW"] / q9["glyH"]) if q9["glyH"] else 0
    print("[T10] 不散架：字形并集长宽比 pop=0 → %.4f；pop=0.9 → %.4f；漂移=%.4f"
          % (ar0, ar9, abs(ar9 - ar0)))
    if abs(ar9 - ar0) > 0.05:
        fails.append("T10 字形散架（长宽比漂移 %.4f > 0.05）" % abs(ar9 - ar0))
    #   量完把 pop 复位，免得影响 T7 的收尾判据
    pg.evaluate("()=>{window.__Ek.pop=0;return 1;}")

    # ---------- T7：收尾清干净 ----------
    r.probe("()=>{bossFinish();return 1;}")
    r.tick(3)
    left = r.probe("()=>{var n=0;for(var i=0;i<bodies.length;i++)"
                   "if(bodies[i]&&bodies[i]._bossKept)n++;"
                   "return {kept:n,hasBoss:(typeof BOSS!=='undefined'&&!!BOSS),"
                   "plat:document.querySelectorAll('.bossplat').length};}")
    print("\n[T7] 收尾后 kept=%s  plat 元素=%s" % (left["kept"], left["plat"]))
    if left["kept"] != 0:
        fails.append("T7 收尾后仍有 %s 件保留体" % left["kept"])
    if left["plat"] != 0:
        fails.append("T7 收尾后 .bossplat 仍在 DOM")

    print("\n[errors] %s" % r.errors())

print("\n" + "=" * 96)
if fails:
    print("R283 FAIL：")
    for f in fails:
        print("   ✗ %s" % f)
    sys.exit(1)
print("R283_ALL_OK: True")
