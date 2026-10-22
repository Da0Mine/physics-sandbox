# -*- coding: utf-8 -*-
"""一次性：复制族「修复 + 回归」实测。
A 表达式（无质量字母）  r+Gcc   -> 副本不得凭空多 'm'
B 表达式（有质量字母）  mg/Ma/mv² -> 副本与原同型（回归）
C 装配体（字母+弹簧+方块）-> 右键复制应复制**整体**（回归 R131-55）
D 普通形状（矩形）      -> 复制出一个同形 W 体（回归）
E 传送带                -> 副本必须**仍是传送带**（belt/conv/几何/固定）
只读产品，不写任何产品文件。"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

JS_EXPR = r"""
(spec)=>{
  function mk(ch,x,y){var d=GD(ch);d.cat=1;d.pop=0;d.state='free';
    d.wx=x;d.wy=y;if(freeL.indexOf(d)<0)freeL.push(d);return d;}
  var a=mk(spec.head,480,320);
  var B=promoteFreeLetter(a);
  if(!B)return {err:'promote-null'};
  B.x=480;B.y=320;initWorld(B);
  for(var i=0;i<spec.more.length;i++){var g=mk(spec.more[i],520+40*i,320);attach(B,g);}
  var mm=(B.mem||[]).map(function(x){return x.type;}).join('');
  window.__SRC=B;
  return {head:spec.head, massG:(B.massG?B.massG.ch:null), mem:mm,
          nBodies:bodies.length, idx:bodies.indexOf(B)};
}
"""

JS_COPY_BODY = r"""
(idx)=>{
  var B=bodies[idx];
  if(!B)return {err:'no-body'};
  openMenu(B.x,B.y,B,null);
  var it=menu.querySelector('[data-act="copy"]');
  if(!it)return {err:'no-copy'};
  it.click();
  return {ok:true};
}
"""

JS_AFTER_BODY = r"""
(idx)=>{
  var out=[];
  for(var i=0;i<bodies.length;i++){
    var B=bodies[i];
    if(B.dead||i===idx||!B.massG&&!(B.glyphs&&B.glyphs.length))continue;
    out.push({massG:(B.massG?B.massG.ch:null),
              mem:(B.mem||[]).map(function(x){return x.type;}).join(''),
              glyphs:(B.glyphs||[]).map(function(x){return x.ch;}).join('')});
  }
  return {nBodies:bodies.length, copies:out};
}
"""

JS_ASSEMBLY = r"""
()=>{
  // 字母宿主 + 弹簧 + 矩形（W 体）三者连成一个装配体
  var d=GD('r');d.cat=1;d.pop=0;d.state='free';d.wx=420;d.wy=300;
  if(freeL.indexOf(d)<0)freeL.push(d);
  var host=promoteFreeLetter(d);
  if(!host)return {err:'promote-null'};
  host.x=420;host.y=300;initWorld(host);

  var rect=mkBoundary([[700,300],[800,300],[800,360],[700,360]],{shape:'poly',closed:true});
  if(!rect)return {err:'no-rect'};

  var S=makeSpring(480,310,700,320);
  S.anc[0]={B:host};  springAnchorOffset(S,0);
  S.anc[1]={B:rect};  springAnchorOffset(S,1);
  springSyncEnds(S);
  window.__ASM={host:host,rect:rect,S:S};
  return {hostIdx:bodies.indexOf(host), rectIdx:bodies.indexOf(rect),
          springIdx:bodies.indexOf(S), mem:springAssemblyOf(host).length,
          kinds:springAssemblyOf(host).map(function(x){return x.kind||'?'+'('+x.mem.length+')';})};
}
"""

JS_COPY_ASSEMBLY = r"""
()=>{
  var host=window.__ASM.host, S=window.__ASM.S, rect=window.__ASM.rect;
  var n0=bodies.length;
  var d=null;
  for(var i=0;i<(host.glyphs||[]).length;i++)d=host.glyphs[i];
  if(!d)return {err:'no-glyph'};
  openMenu(host.x,host.y,host,d);
  var it=menu.querySelector('[data-act="copy"]');
  if(!it)return {err:'no-copy'};
  it.click();
  var added=bodies.length-n0;
  var newS=0,newW=0,newLetter=0;
  for(var k=n0;k<bodies.length;k++){
    var B=bodies[k];
    if(B.kind==='S')newS++;
    else if(B.kind==='W')newW++;
    else newLetter++;
  }
  return {added:added,newS:newS,newW:newW,newOther:newLetter};
}
"""

JS_SHAPE = r"""
()=>{
  var B=mkBoundary([[300,200],[420,200],[420,260],[300,260]],{shape:'poly',closed:true});
  if(!B)return {err:'no-shape'};
  window.__SH=B;
  var n0=bodies.length;
  openMenu(B.x,B.y,B,null);
  var it=menu.querySelector('[data-act="copy"]');
  if(!it)return {err:'no-copy'};
  it.click();
  var copy=null;
  for(var i=n0;i<bodies.length;i++){
    var C=bodies[i];
    if(C.kind==='W')copy={wshape:C.wshape,closed:!!C.closed,
                          hw:+((C.hw||0).toFixed(1)),hh:+((C.hh||0).toFixed(1)),
                          pts:(C.pts||[]).length};
  }
  return {src:{wshape:B.wshape,hw:+((B.hw||0).toFixed(1)),hh:+((B.hh||0).toFixed(1)),
               pts:(B.pts||[]).length},
          copy:copy, added:bodies.length-n0};
}
"""

JS_BELT = r"""
()=>{
  var B=makeBelt(500,420);
  if(!B)return {err:'no-belt'};
  var before={belt:!!B.belt,conv:B.conv,fixed:!!B.fixed,wFrict:B.wFrict,
              hw:+((B.hw||0).toFixed(2)),hh:+((B.hh||0).toFixed(2)),
              pts:(B.pts||[]).length,th:+(B.th||0).toFixed(4)};
  var n0=bodies.length;
  openMenu(B.x,B.y,B,null);
  var it=menu.querySelector('[data-act="copy"]');
  if(!it)return {err:'no-copy',before:before};
  it.click();
  var copy=null;
  for(var i=n0;i<bodies.length;i++){
    var C=bodies[i];
    if(C.kind==='W')copy={belt:!!C.belt,conv:C.conv,fixed:!!C.fixed,wFrict:C.wFrict,
                          hw:+((C.hw||0).toFixed(2)),hh:+((C.hh||0).toFixed(2)),
                          pts:(C.pts||[]).length,th:+(C.th||0).toFixed(4)};
  }
  return {before:before,copy:copy,added:bodies.length-n0};
}
"""


def boot(pg):
    pg.wait_for_function("typeof openMenu === 'function'", timeout=30000)
    pg.wait_for_timeout(500)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    boot(pg)

    print("=== A 无质量字母的表达式（修复目标）===")
    for head, more in (("r", ["G", "c", "c"]), ("g", ["c", "c"]), ("m", [])):
        pg.reload(); boot(pg)
        info = pg.evaluate(JS_EXPR, {"head": head, "more": more})
        if info.get("err"):
            print("  %-8s 跳过（%s）" % (head + "+" + "".join(more), info["err"]))
            continue
        pg.evaluate(JS_COPY_BODY, info["idx"])
        pg.wait_for_timeout(250)
        after = pg.evaluate(JS_AFTER_BODY, info["idx"])
        cop = after["copies"][0]["mem"] if after["copies"] else None
        ok = (cop == info["mem"])
        print("  %-10s 原 mem=%-8r 副本 mem=%-8r %s"
              % (head + "+" + "".join(more), info["mem"], cop, "✅" if ok else "❌ 凭空多字符"))

    print("=== B 有质量字母的公式（回归）===")
    for head, more in (("m", ["g"]), ("M", ["a"]), ("m", ["v", "v"])):
        pg.reload(); boot(pg)
        info = pg.evaluate(JS_EXPR, {"head": head, "more": more})
        if info.get("err"):
            print("  %-8s 跳过（%s）" % (head + "+" + "".join(more), info["err"]))
            continue
        pg.evaluate(JS_COPY_BODY, info["idx"])
        pg.wait_for_timeout(250)
        after = pg.evaluate(JS_AFTER_BODY, info["idx"])
        cop = after["copies"][0]["mem"] if after["copies"] else None
        ok = (cop == info["mem"])
        print("  %-10s 原 mem=%-8r 副本 mem=%-8r %s"
              % (head + "+" + "".join(more), info["mem"], cop, "✅" if ok else "❌"))

    print("=== C 装配体整体复制（回归 R131-55）===")
    pg.reload(); boot(pg)
    asm = pg.evaluate(JS_ASSEMBLY)
    print("  装配体:", asm)
    if not asm.get("err"):
        res = pg.evaluate(JS_COPY_ASSEMBLY)
        print("  复制结果:", res)
        ok = res.get("added", 0) >= 2 and res.get("newS", 0) >= 1
        print("  ⇒ %s" % ("整体复制 ✅（新增体+弹簧）" if ok else "❌ 只复制了单个元素"))

    print("=== D 普通形状复制（回归）===")
    pg.reload(); boot(pg)
    print(" ", pg.evaluate(JS_SHAPE))

    print("=== E 传送带复制（修复目标）===")
    pg.reload(); boot(pg)
    belt = pg.evaluate(JS_BELT)
    print("  原带:", belt.get("before"))
    print("  副本:", belt.get("copy"))
    if belt.get("copy"):
        b1, c1 = belt["before"], belt["copy"]
        ok = (c1["belt"] and c1["conv"] == b1["conv"] and c1["fixed"]
              and c1["hw"] == b1["hw"] and c1["hh"] == b1["hh"]
              and c1["pts"] == b1["pts"] and c1["wFrict"] == b1["wFrict"])
        print("  ⇒ %s" % ("副本仍是传送带 ✅" if ok else "副本丢身份 ❌"))

    print("PAGEERRORS:", errs)
    b.close()
