# -*- coding: utf-8 -*-
"""_tmp_todo_probe.py —— 「扫待修复 40 条」的**只读**机器预筛（不修产品、不入册）。

覆盖 6 条**可以低成本证伪**的申报：

  P1  #24a `1791084025924` 「暂停的时候瓦西里半径还在吸」——TIME_SCALE=0 时黑洞还吸不吸？
  P2  #24b 同上「地面会被吸」——黑洞对 fixed 体的作用（R132-9s 的 15s 兜底会强制清场）
  P3  #20  `1791086731524` 「黑洞没有轮廓」——stage 1 时画布上到底有没有可见的洞/光子环
  P4  #35  `1791043250702` 「公式渲染缺 +」——10 预设 + 两个手搭组合的「排版串 vs 可见字形」
  P5  #29  `1791077178901` 「悬挂结构 z-order 反了」——墙体/弹簧/方块在 bodies 里的绘制序
  P6  #21  `1791084661295` 「一次造两个黑洞后物品不刷新」——清场后再放新体能不能出现

只打印，**不下「已修复/不存在」结论**：读数只说明"现在实测到什么"，判定留给紧跟的人工环节。
用法： python _tmp_todo_probe.py
"""
import json
import sys

sys.path.insert(0, r"D:\Workbuddy 工作文件\2026-09-03-15-20-58")
from _rig import Rig  # noqa: E402

# ---------------------------------------------------------------- P1 暂停门控
P1_SETUP = r"""()=>{
  clearAll();
  var B=spawnWhole(WHOLE_PRESETS[7], 500, 420);       // 2GM/c² ⇒ 会自行坍缩
  window.__H=B;
  return {name:WHOLE_PRESETS[7].name, bh:!!B.bh};
}"""
P1_WAIT = r"""()=>{
  var B=window.__H;
  return {stage:(B&&B.bh)?B.bh.stage:null, r:(B&&B.bh)?Math.round(B.bh.r||0):null,
          age:(B&&B.bh)?+(B.bh.age||0).toFixed(2):null};
}"""
P1_PUT = r"""()=>{
  /* 在洞旁边放一个自由体，记录起点；然后把 Δt 归零（= 产品自己的「暂停」）。 */
  var H=window.__H;
  var o=shapeOutline('rect', H.x+300, H.y, H.x+300+60, H.y+60);
  var C=mkBoundary(o.pts,{shape:o.shape});
  window.__T=C;
  return {cx:C.x, cy:C.y, nL:freeL.length};
}"""
P1_TICK = r"""()=>{
  var H=window.__H, C=window.__T;
  return {T:(typeof TIME_SCALE!=='undefined')?TIME_SCALE:null,
          hole:{stage:H.bh?H.bh.stage:null,r:H.bh?Math.round(H.bh.r||0):null,age:H.bh?+H.bh.age.toFixed(2):null},
          body:{x:Math.round(C.x),y:Math.round(C.y),alive:!C.dead},
          nBodies:bodies.length, nFree:freeL.length};
}"""

# ---------------------------------------------------------------- P3 黑洞可见性
P3_PIX = r"""()=>{
  var HB=window.__H; if(!HB||!HB.bh) return {err:'no hole'};
  /* ★cv.width=W*dpr（见 resize()）⇒ getImageData 是**设备像素**，坐标必须乘 dpr。 */
  var dpr=(window.devicePixelRatio||1), DW=cv.width, DH=cv.height;
  var d=cvx.getImageData(0,0,DW,DH).data;
  function alphaAt(cssX,cssY){
    var x=Math.round(cssX*dpr), y=Math.round(cssY*dpr);
    if(x<0||y<0||x>=DW||y>=DH)return null;
    return d[(y*DW+x)*4+3];
  }
  var r=Math.max(4,HB.bh.r), cx=HB.x, cy=HB.y;
  /* alpha 通道 = 是否画了东西。取洞心 / 光子环 / 视界外两处 */
  var a0=alphaAt(cx,cy), aRing=alphaAt(cx+r,cy), aOut=alphaAt(cx+r*2.2,cy);
  /* 沿 +x 方向扫一条直径线（CSS 像素步长 1），统计非零像素个数 = 真的有可见笔画 */
  var nz=0, n=0;
  for(var t=-3*r;t<=3*r;t+=1){ if(alphaAt(cx+t,cy)) nz++; n++; }
  return {bhR:Math.round(r), stage:HB.bh.stage, dpr:dpr, cssW:W, cssH:window.innerHeight,
          devW:DW, devH:DH,
          alphaCenter:a0, alphaPhotonRing:aRing, alphaOutside:aOut,
          paintedOnDiameterLine:nz, lineLen:n,
          dead:!!HB.dead, visible:!HB.dead};
}"""

# ---------------------------------------------------------------- P4 公式排版 vs 显示
P4 = r"""(ix)=>{
  clearAll();
  var B=spawnWhole(WHOLE_PRESETS[ix], 700, 420);
  if(!B) return {err:'no body'};
  var seq=[];
  try{ seq=tokenSeq(B).map(function(g){return (g&&(g.ch||g.type))||'?';}); }catch(e){ seq=['ERR']; }
  var gl=(B.glyphs||[]).map(function(g){
    return {ch:(g&&(g.ch||g.type))||'?', disp:(g.el&&g.el.style)?g.el.style.display:null};});
  return {name:WHOLE_PRESETS[ix].name, tex:WHOLE_PRESETS[ix].tex, family:B.family,
          mem:(B.mem||[]).map(function(g){return g.type;}),
          st:{open:!!B.st.open, plus:!!B.st.plus, close:!!B.st.close, sq:!!B.st.sq},
          seq:seq.join(''),
          shown:gl.filter(function(g){return g.disp!=='none';}).map(function(g){return g.ch;}).join('')};
}"""
P4_MANUAL = r"""(ch)=>{
  /* 手搭：mass=m + 一串 mem（走产品真实的并体路径：B.glyphs / B.mem + refresh(B)） */
  clearAll();
  var mg=GD('m');mg.pop=0;
  var B=BODY(700,420);
  B.massG=mg;mg.body=B;mg.inBody=true;B.glyphs=[mg];B.mem=[];
  var seq=String(ch).split(',');
  for(var i=0;i<seq.length;i++){
    var d=GD(seq[i]);d.pop=0;d.body=B;d.inBody=true;B.glyphs.push(d);B.mem.push(d);
  }
  refresh(B);
  var s=[];
  try{ s=tokenSeq(B).map(function(g){return (g&&(g.ch||g.type))||'?';}); }catch(e){ s=['ERR']; }
  var gl=(B.glyphs||[]).map(function(g){
    return {ch:(g&&(g.ch||g.type))||'?', disp:(g.el&&g.el.style)?g.el.style.display:null};});
  return {mem:B.mem.map(function(g){return g.type;}), family:B.family,
          open:!!B.st.open, plus:!!B.st.plus, close:!!B.st.close,
          seq:s.join(''),
          shown:gl.filter(function(g){return g.disp!=='none';}).map(function(g){return g.ch;}).join('')};
}"""

# ---------------------------------------------------------------- P5 绘制序
P5 = r"""()=>{
  /* 悬挂结构：一根横梁（静止，用 setStatic 钉住）+ 一根竖直弹簧吊着一个方块。
     读 bodies 的**下标序** —— render() 的 `for(i=0;i<bodies.length;i++)` 是严格数组序，
     下标越大画得越靠上（= 越"前面"）。 */
  clearAll();
  var wall=mkBoundary(shapeOutline('rect',440,180,560,210).pts,{shape:'rect',closed:true});
  var blk =mkBoundary(shapeOutline('rect',440,540,560,660).pts,{shape:'rect',closed:true});
  var sp  =makeSpring(500,210,500,540);            // ★签名是**四坐标**，不是两个 body
  if(sp){ sp.anc[0]=wall; sp.anc[1]=blk; refreshSpringGeom(sp); }
  return {wallIdx:bodies.indexOf(wall), blockIdx:bodies.indexOf(blk),
          springIdx:bodies.indexOf(sp),
          wallKind:wall?wall.kind:null, blockKind:blk?blk.kind:null,
          order:bodies.map(function(b,i){return i+':'+(b.kind||'?');}),
          n:bodies.length, hasSpring:!!sp};
}"""

# ---------------------------------------------------------------- P6 两黑洞后新体
P6a = r"""()=>{
  clearAll();
  var a=spawnWhole(WHOLE_PRESETS[7], 420, 300);
  var b=spawnWhole(WHOLE_PRESETS[7], 980, 300);
  return {n:bodies.length, holes:bodies.filter(function(x){return !!x.bh;}).length};
}"""
P6b = r"""()=>{
  var o=shapeOutline('rect',700,560,80,80);
  var C=mkBoundary(o.pts,{shape:o.shape});
  return {made:!!C, x:C?Math.round(C.x):null, y:C?Math.round(C.y):null,
          nBodies:bodies.length, nFree:freeL.length,
          live:bodies.filter(function(x){return !x.dead;}).length,
          holes:bodies.filter(function(x){return !!x.bh;}).length};
}"""


def main():
    with Rig(html="index.html", viewport=(1400, 900)) as r:
        r.page.evaluate("()=>{try{setUIMode('desktop');applyUIModeClasses();}catch(e){}}")
        r.page.wait_for_timeout(300)

        def make_hole(x=500, y=420, max_rounds=24):
            """自己造一个黑洞并 tick 到 stage 1；返回 (setup, wait, 轮数)。"""
            r.probe("""(p)=>{
              clearAll();
              var B=spawnWhole(WHOLE_PRESETS[7], p.x, p.y);   // 2GM/c² ⇒ 自行坍缩
              window.__H=B;
              return {name:WHOLE_PRESETS[7].name, bh:!!B.bh,
                      groundY:groundY, nBodies:bodies.length};
            }""", {"x": x, "y": y})
            w, k = None, 0
            for k in range(max_rounds):
                r.tick(20)
                w = r.probe(P1_WAIT)
                if w.get("stage") == 1:
                    break
            return w, k + 1

        print("#" * 92)
        print("# P1/P2  #24 黑洞：暂停（TIME_SCALE=0）后还吸不吸？（`1791084025924`）")
        print("#" * 92)
        print("setup :", json.dumps(r.probe("""()=>({
          groundY:groundY, W:W, H:H,
          /* 地面到底是「场上的一个 body」还是「引擎里的一块静地板」？ */
          groundInBodies:bodies.some(function(b){return b&&b.isGround;}),
          nBodies:bodies.length
        })"""), ensure_ascii=False))
        w, rounds = make_hole()
        print("stage1:", json.dumps(w, ensure_ascii=False), "（tick %d 次×20 帧）" % rounds)
        put = r.probe("""()=>{
          var H=window.__H;
          var o=shapeOutline('rect', H.x+300, H.y-30, H.x+300+60, H.y+30);
          var C=mkBoundary(o.pts,{shape:o.shape});
          window.__T=C; window.__P0={x:C.x,y:C.y, nL:freeL.length};
          TIME_SCALE=0;                                  // ★产品自己的「暂停」
          return {T:TIME_SCALE, cx:C.x, cy:C.y, holeX:H.x, holeY:H.y, nFree:freeL.length};
        }""")
        print("上闸  :", json.dumps(put, ensure_ascii=False))
        r.tick(180)
        after = r.probe("""()=>{
          var H=window.__H,C=window.__T,P=window.__P0;
          return {T:TIME_SCALE, holeAge:+(H.bh.age||0).toFixed(3),
                  dx:Math.round(C.x-P.x), dy:Math.round(C.y-P.y), alive:!C.dead,
                  nFree:freeL.length, dFree:freeL.length-P.nL};
        }""")
        print("180 帧:", json.dumps(after, ensure_ascii=False))
        print("★读数解释：T=0 时 dx/dy=0 且 holeAge 不变、dFree=0 ⇒ 暂停期间黑洞**没有任何推进**。")

        r.page.evaluate("()=>{TIME_SCALE=1;}")
        r.tick(120)
        print("恢复后:", json.dumps(r.probe("""()=>{
          var H=window.__H,C=window.__T;
          return {T:TIME_SCALE, holeAge:+(H.bh.age||0).toFixed(2),
                  x:Math.round(C.x),y:Math.round(C.y),alive:!C.dead,nFree:freeL.length};
        }"""), ensure_ascii=False))

        print()
        print("#" * 92)
        print("# P3  #20 黑洞有没有**可见**轮廓？（`1791086731524`）")
        print("#" * 92)
        w3, rounds3 = make_hole(x=700, y=380)
        print("stage1:", json.dumps(w3, ensure_ascii=False), "（tick %d 次×20 帧）" % rounds3)
        r.tick(30)
        print("像素  :", json.dumps(r.probe(P3_PIX), ensure_ascii=False))

        print()
        print("#" * 92)
        print("# P4  #35 公式渲染缺 +（`1791043250702`）：10 预设「排版串 / 实际可见」")
        print("#" * 92)
        for ix in range(10):
            d = r.probe(P4, ix)
            print("[%d] %-9s fam=%s st(o/p/c/sq)=%s/%s/%s/%s  seq=%-14s shown=%s"
                  % (ix, d.get("name"), d.get("family"), d["st"]["open"], d["st"]["plus"],
                     d["st"]["close"], d["st"]["sq"], d.get("seq"), d.get("shown")))
        print("-- 手搭（family1 + hasGrav / hasR 的边界）--")
        for mem in ("G,a", "M,v", "G,M,v", "g,a", "v,v", "c,c", "r,v"):
            d = r.probe(P4_MANUAL, mem)
            print("mem=[%-6s] fam=%s o/p/c=%s/%s/%s  seq=%-12s shown=%s"
                  % (mem, d.get("family"), d.get("open"), d.get("plus"), d.get("close"),
                     d.get("seq"), d.get("shown")))

        print()
        print("#" * 92)
        print("# P5  #29 悬挂结构绘制序（`1791077178901`）")
        print("#" * 92)
        print(json.dumps(r.probe(P5), ensure_ascii=False))
        print("★cvx 的绘制 = `for(i=0;i<bodies.length;i++)` ⇒ **数组序 = 绘制序**（后者画在上面）。")

        print()
        print("#" * 92)
        print("# P6  #21 一次造两个黑洞后物品不刷新（`1791084661295`）")
        print("#" * 92)
        print("两洞  :", json.dumps(r.probe(P6a), ensure_ascii=False))
        r.tick(120)
        print("120帧 :", json.dumps(r.probe(P6b), ensure_ascii=False))
        r.tick(400)
        print("520帧 :", json.dumps(r.probe(P6b), ensure_ascii=False))

        print()
        print("pageerrors =", [e for e in r.pageerrors if "ResizeObserver" not in e][:4])
    print("TODO_PROBE_DONE")


if __name__ == "__main__":
    main()
