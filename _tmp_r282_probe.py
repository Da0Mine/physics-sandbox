# -*- coding: utf-8 -*-
"""R282 定位仪器：用户四条抱怨的**客观量**（先量后改，不入册）。

用户原话（逐字）：
  ① 「那个 mv²/2 这个式子应该一直不消失才对啊，融合后飞到屏幕中央，
     （现在是拼完之后就消失了，然后在屏幕中央不知道什么炸了一下）」
  ② 「其他字符开始从虚空中汇聚组成完整表达式（那些字符要**逐个或几个快速汇聚**，
     而不是一个一个**大的表达式完整**的显示）」
  ③ 「且**字符大小要和原来的一样**啊，你怎么能把他们缩小呢？要就和之前拼的一样大小」
  ④ 「这个边界问题也没处理好……第一行写满后触及到右边的墙，然后从左边出来啊，
     就好像有**传送门**一样，让整个式子在屏幕上从左到右完整的显示，
     但是现在这个式子**全都集中在屏幕左边**，都没有触及到右边界，
     而且**很大一部分消失在了左边界以外**看不见」

本仪器只**读**产品字段与 DOM 几何，不改产品。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig              # noqa: E402
from _harness import dock_center  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
SHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_shot_r282")
if not os.path.isdir(SHOT):
    os.makedirs(SHOT)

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
        return {"ok": False}
    pg.mouse.click(c[0], c[1], button="right")
    pg.wait_for_timeout(220)
    p = pg.evaluate(
        """()=>{var it=document.querySelector('#menu [data-act="param"]');
             if(!it||it.classList.contains('hide'))return null;
             var r=it.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];}""")
    if not p:
        return {"ok": False}
    pg.mouse.click(p[0], p[1])
    pg.wait_for_timeout(240)
    n = pg.evaluate(
        """()=>{for(var i=0;i<paramRows.length;i++){
             if(paramRows[i].spec.key==='vsize'){
               var r=paramRows[i].nu.getBoundingClientRect();
               return [r.x+r.width/2,r.y+r.height/2];}}
             return null;}""")
    if not n:
        return {"ok": False}
    pg.mouse.click(n[0], n[1])
    pg.keyboard.press("c")
    pg.wait_for_timeout(160)
    return {"ok": True}


def close_panel(pg):
    pg.mouse.click(420, 800)
    pg.wait_for_timeout(160)


def drop_v(pg, tx, ty):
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
    pg.mouse.up()
    pg.wait_for_timeout(140)
    return {"ok": True}


def ekp(pg):
    return pg.evaluate("()=>[window.__Ek.x,window.__Ek.y]")


# ---- ★①/③ Ek 本体在融合前后的**真实几何**（用户说「原来拼的大小」= 这个） ----------
EKGEOM = r"""()=>{
  var Ek=window.__Ek;
  if(!Ek)return {gone:true};
  var inBodies=bodies.indexOf(Ek)>=0;
  var out={gone:false,dead:!!Ek.dead,inBodies:inBodies,sc:+(Ek.sc||1).toFixed(4),
           x:+Ek.x.toFixed(1),y:+Ek.y.toFixed(1),
           th:+(Ek.th||0).toFixed(4),
           ng:Ek.glyphs?Ek.glyphs.length:0,frozen:!!Ek._bossFrozen};
  var hs=[],ws=[],fs=[],els=0;
  if(Ek.glyphs)for(var i=0;i<Ek.glyphs.length;i++){
    var g=Ek.glyphs[i];
    if(!g||g.dead||!g.el)continue;
    var r=g.el.getBoundingClientRect();
    hs.push(+r.height.toFixed(2));ws.push(+r.width.toFixed(2));
    fs.push(g.el.style.fontSize||'');
    els++;
  }
  out.rectH=hs;out.rectW=ws;out.els=els;out.elsFontSize=fs;
  /* 墨迹包围盒（视觉尺寸） */
  var x0=1e9,y0=1e9,x1=-1e9,y1=-1e9,first=null;
  for(var j=0;j<(Ek.glyphs||[]).length;j++){
    var q=Ek.glyphs[j];
    if(!q||q.dead||!q.el)continue;
    var rr=q.el.getBoundingClientRect();
    if(rr.width<0.1)continue;
    if(!first)first={w:+rr.width.toFixed(2),h:+rr.height.toFixed(2),ch:q.ch};
    x0=Math.min(x0,rr.left);y0=Math.min(y0,rr.top);
    x1=Math.max(x1,rr.right);y1=Math.max(y1,rr.bottom);
  }
  out.ink=first?{w:+(x1-x0).toFixed(2),h:+(y1-y0).toFixed(2),
                 left:+x0.toFixed(1),right:+x1.toFixed(1),
                 top:+y0.toFixed(1),bottom:+y1.toFixed(1)}:null;
  /* 公式体「模型尺寸」：hw/hh（碰撞盒半宽高，与墨迹同步） */
  out.hw=Ek.hw!=null?+Ek.hw.toFixed(2):null;
  out.hh=Ek.hh!=null?+Ek.hh.toFixed(2):null;
  return out;
}"""

# ---- ★②/③④ 平台几何：字号、项数、每行「可见覆盖」与「空隙」 ------------------------
PLAT = r"""()=>{
  var B=BOSS;
  if(!B)return {gone:true};
  var lines=document.querySelectorAll('.bossplat .bossline');
  var L=[];
  for(var i=0;i<lines.length;i++){
    var line=lines[i];
    /* ★★只看**第一遍副本**（用户看到的那一遍）：项容器 opacity 恒 0，
     *   真正的可见性在内部 `.bcharg` 上。若混着两遍副本一起量，
     *   「可见覆盖」会被重复区间污染，测不出「是否有空洞」。 */
    var tr=line.querySelector('.bosstrack');
    var grp0=tr?tr.children[0]:null;
    var spans=grp0?grp0.querySelectorAll('.bossterm'):[];
    var vis=[],inv=0,fs=null,hs=[],chs=0,chVis=0;
    var gl=[],gr=[];                       // 每个可见 span 的左右（项级）
    for(var j=0;j<spans.length;j++){
      var sp=spans[j];
      var cs=getComputedStyle(sp);
      if(fs===null)fs=cs.fontSize;
      var r=sp.getBoundingClientRect();
      if(r.width<0.5)continue;
      hs.push(+r.height.toFixed(1));
      /* 字符级可见性 */
      var cks=sp.querySelectorAll('.bcharg');
      chs+=cks.length;
      for(var ci=0;ci<cks.length;ci++){
        var cc=cks[ci];
        var cr=cc.getBoundingClientRect();
        if(cr.width<0.2)continue;
        if(parseFloat(getComputedStyle(cc).opacity)>0.05){
          chVis++;
          vis.push([+cr.left.toFixed(1),+cr.right.toFixed(1)]);
        }else inv++;
      }
      gl.push(+r.left.toFixed(1));gr.push(+r.right.toFixed(1));
    }
    vis.sort(function(a,b){return a[0]-b[0];});
    var cov=[],cur=null;
    for(var k=0;k<vis.length;k++){
      var a=Math.max(0,vis[k][0]),b=Math.min(W,vis[k][1]);
      if(b<=a)continue;
      if(cur&&a<=cur[1]+3){cur[1]=Math.max(cur[1],b);}
      else{cur=[a,b];cov.push(cur);}
    }
    var gaps=[];
    if(!cov.length)gaps.push([0,W]);
    else{
      if(cov[0][0]>3)gaps.push([0,cov[0][0]]);
      for(var m=0;m+1<cov.length;m++)
        if(cov[m+1][0]-cov[m][1]>3)gaps.push([cov[m][1],cov[m+1][0]]);
      if(W-cov[cov.length-1][1]>3)gaps.push([cov[cov.length-1][1],W]);
    }
    L.push({nspans:spans.length,itemL:gl,itemR:gr,
            nChars:chs,chVis:chVis,chHidden:inv,fontSize:fs,
            hMin:hs.length?Math.min.apply(null,hs):0,
            hMax:hs.length?Math.max.apply(null,hs):0,
            nVis:vis.length,
            minLeft:vis.length?vis[0][0]:null,
            maxRight:vis.length?vis[vis.length-1][1]:null,
            nGaps:gaps.length,
            maxGap:gaps.length?Math.max.apply(null,gaps.map(function(g){return g[1]-g[0];})):0,
            gaps:gaps.slice(0,4).map(function(g){return [+g[0].toFixed(0),+g[1].toFixed(0)];})});
  }
  var rows=B.rows||[];
  return {gone:false,W:W,H:H,ph:B.ph,
          off:(B.off!=null)?+B.off.toFixed(1):null,
          rowW:(B.rowW!=null)?+B.rowW.toFixed(1):null,
          baseY:(B.baseY!=null)?+B.baseY.toFixed(1):null,
          LH:typeof BOSS_LH!=='undefined'?BOSS_LH:null,
          amp:typeof BOSS_AMP!=='undefined'?BOSS_AMP:null,
          reveal:(B.reveal!=null)?B.reveal:null,lines:L,
          nItems:(typeof bossTotalItems==='function')?bossTotalItems():-1,
          nChars:(typeof bossTotalChars==='function')?bossTotalChars():-1,
          rowsPh:rows.map(function(r){return +r.ph.toFixed(3);}),
          ekAlive:!!(B.ek&&!B.ek.dead&&bodies.indexOf(B.ek)>=0),
          frozenEk:!!B._frozenEk};
}"""

# ---- ④ 平台的**内容总宽**（判「是否够填满一行 + 两遍内容是否真的一样宽」） ------------
CONTENT = r"""()=>{
  var lines=document.querySelectorAll('.bossplat .bossline');
  var out=[];
  for(var i=0;i<lines.length;i++){
    var tr=lines[i].querySelector('.bosstrack');
    var grps=tr?tr.children:[];
    var g=[];
    for(var j=0;j<grps.length;j++){
      var r=grps[j].getBoundingClientRect();
      g.push({w:+r.width.toFixed(1),styleW:grps[j].style.width||''});
    }
    /* 第一遍里最后一个 term 的右边界（= 真实内容宽） */
    var first=grps[0];
    var spans=first?first.querySelectorAll('.bossterm'):[];
    var cw=0;
    for(var k=0;k<spans.length;k++){
      var rr=spans[k].getBoundingClientRect();
      cw=Math.max(cw,rr.right-first.getBoundingClientRect().left);
    }
    out.push({grps:g,contentW:+cw.toFixed(1),nTerms:spans.length});
  }
  return out;
}"""


print("=" * 96)
print("R282 定位 —— 用户四条抱怨的客观量")
print("=" * 96)

with Rig(html=HTML) as r:
    pg = r.page
    fx = r.build(FIX_EK)
    print("\n[夹具] %s" % fx)

    print("\n--- ③ 「原来拼的大小」= 融合前 Ek 本体的真实几何 ---")
    g0 = r.probe(EKGEOM)
    print("  Ek 本体: sc=%s  glyph 数=%s  各 element 尺寸 h=%s" % (g0["sc"], g0["els"], g0["rectH"]))
    print("  墨迹包围盒: %s" % g0["ink"])
    print("  模型半宽高 hw/hh = %s / %s" % (g0["hw"], g0["hh"]))

    light_on(pg)
    close_panel(pg)

    for n in (1, 2, 3):
        p = ekp(pg)
        drop_v(pg, p[0], p[1])
        r.tick(12)
    r.tick(30)
    s = r.probe(PLAT)
    print("\n--- ① 融合后 Ek 是否还在（用户：现在拼完就消失了）---")
    gg = r.probe(EKGEOM)
    print("  Ek: gone=%s dead=%s inBodies=%s frozen=%s  els=%s" % (
        gg.get("gone"), gg.get("dead"), gg.get("inBodies"), gg.get("frozen"), gg.get("els")))
    print("  BOSS.ekAlive=%s  frozenEk=%s" % (s.get("ekAlive"), s.get("frozenEk")))

    # 推到 platform
    while True:
        s2 = r.probe(PLAT)
        if not s2 or s2.get("gone") or s2["ph"] == "platform":
            break
        r.tick(1)
    pg.wait_for_timeout(900)
    pg.screenshot(path=os.path.join(SHOT, "b0_now.png"))

    s3 = r.probe(PLAT)
    ct = r.probe(CONTENT)
    print("\n--- ④ 边界 / 传送门：每行的可见覆盖 ---")
    print("  视口 W=%s H=%s  rowW=%s  off=%s  LH=%s" % (
        s3.get("W"), s3.get("H"), s3.get("rowW"), s3.get("off"), s3.get("LH")))
    for i, ln in enumerate(s3.get("lines", [])):
        print("  行%d: 字号=%s  span=%s  字符 %s/%s 可见  h %.1f..%.1f" % (
            i, ln["fontSize"], ln["nspans"], ln["chVis"], ln["nChars"],
            ln["hMin"], ln["hMax"]))
        print("       可见跑 %s..%s  空隙=%s 最大=%.1f px %s" % (
            ln["minLeft"], ln["maxRight"], ln["nGaps"], ln["maxGap"], ln["gaps"]))
        print("       项左缘=%s" % ln["itemL"])
    print("  内容宽/副本: %s" % ct)
    print("  ★组宽 vs 真实内容宽：见上（rowW=%s）" % s3.get("rowW"))

    print("\n--- ② 汇聚粒度（现在每项 = 一整个 \\frac，是「大表达式完整显示」）---")
    print("  项数 total=%s  每行 span 数=%s" % (
        s3.get("nItems"), [l["nspans"] for l in s3.get("lines", [])]))
    print("  ★若「每行 span 数 == 每行项数」，说明粒度就是「整项」而非「逐字符」")

    print("\n[errors] %s" % r.errors())
