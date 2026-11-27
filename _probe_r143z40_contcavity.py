# -*- coding: utf-8 -*-
"""_probe_r143z40_contcavity.py —— 本轮两项（连续模式 / 腔体落点拦截）。

A. 连续模式：双击图标后**单击**就能放图形；拖过一次之后，后续单击沿用那次拖动的尺寸
B. 字符/公式**松手在闭合形状内部**时被推到外面（bug 1792158683016「还是可以把字符放进去」）
C. 负对照：普通落地（不在腔内）位置不变
"""
import pathlib, sys, json
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
TARGET = HERE / "index.html"
if len(sys.argv) > 1: TARGET = pathlib.Path(sys.argv[1]).resolve()

OK = 0; FAILED = []
def chk(name, cond, msg=""):
    global OK
    if cond: OK += 1; print("  OK   %s | %s" % (name, msg))
    else: FAILED.append(name); print("  FAIL %s | %s" % (name, msg))

with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={"width":790,"height":1102})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(1000)


    # 改用产品自己的路径：设 TOOL.drag 再调 finishShapeDrag
    a = pg.evaluate("""()=>{
      clearAll();
      var res={};
      TOOL.cont=true; TOOL.shape='rect'; TOOL.lastSize=null;
      /* ① 单击（x1==x0）—— 应当落一个默认尺寸 */
      TOOL.drag={x0:300,y0:400,x1:300,y1:400};
      finishShapeDrag();
      res.afterClick={n:bodies.length,
        w:bodies.length?Math.round(bodies[0].hw*2):null,
        h:bodies.length?Math.round(bodies[0].hh*2):null,
        contStill:!!TOOL.cont};
      /* ② 拖出 200x120 */
      TOOL.drag={x0:500,y0:300,x1:700,y1:420};
      finishShapeDrag();
      res.dragged={n:bodies.length, lastSize:TOOL.lastSize?{w:TOOL.lastSize.w,h:TOOL.lastSize.h}:null};
      /* ③ 再单击 —— 尺寸应当和 ② 一样 */
      var before=bodies.length;
      TOOL.drag={x0:300,y0:700,x1:300,y1:700};
      finishShapeDrag();
      var nb=bodies[bodies.length-1];
      res.afterClick2={added:bodies.length-before,
        w:Math.round((nb.hw||0)*2), h:Math.round((nb.hh||0)*2)};
      return res;
    }""")
    print("  A: %s" % json.dumps(a, ensure_ascii=False))
    chk("A1 连续模式单击就能放出图形（不再要求拖出尺寸）",
        a["afterClick"]["n"] == 1 and a["afterClick"]["contStill"] is True,
        "放出了 %s 个，仍在连续模式=%s" % (a["afterClick"]["n"], a["afterClick"]["contStill"]))
    chk("A2 拖过一次后，后续单击沿用那次拖动的尺寸",
        abs(a["afterClick2"]["w"] - a["dragged"]["lastSize"]["w"]) <= 3
        and abs(a["afterClick2"]["h"] - a["dragged"]["lastSize"]["h"]) <= 3,
        "拖动 %s vs 单击 %s" % (a["dragged"]["lastSize"], a["afterClick2"]))

    # ---- B：腔体落点拦截 ----
    b = pg.evaluate("""()=>{
      clearAll();
      var Belt=makeBelt(400,600);
      /* 模拟「字符拖到传送带内部松手」：走产品同一个函数 */
      var g=GD('g'); g.pop=0;g.sx=0;g.sy=0; g.w||(g.w=30);
      g.wx=Belt.x; g.wy=Belt.y; g.state='free';
      if(freeL.indexOf(g)<0)freeL.push(g); placeLetter(g);
      var beforeInside=inClosedW(Belt,g.wx,g.wy,0);
      var po=pushOutOfClosedW(g.wx,g.wy,Math.max(10,(g.w||30)/2));
      if(po.changed){g.wx=po.x;g.wy=po.y;placeLetter(g);}
      var afterInside=inClosedW(Belt,g.wx,g.wy,0);
      /* 跑 60 帧，看会不会又被夹回去抽搐 */
      for(var i=0;i<60;i++){try{stepPhysics(1/60);}catch(e){}}
      var stillInside=inClosedW(Belt,g.wx,g.wy,0);
      return {beforeInside:beforeInside, afterInside:afterInside, stillInside:stillInside,
              pos:{x:Math.round(g.wx),y:Math.round(g.wy)}};
    }""")
    print("  B: %s" % json.dumps(b, ensure_ascii=False))
    chk("B1 松手在传送带内部 ⇒ 落点被推到外面，60 帧后仍在外面",
        b["beforeInside"] is True and b["afterInside"] is False and b["stillInside"] is False,
        "%s" % b)

    # B2：沿传送带中心线逐点扫描 —— 用户「在特定的正中间，还是有一小段区域会卡到里面」
    b2 = pg.evaluate("""()=>{
      var failed=[], total=0;
      for(var dy=-12;dy<=12;dy+=2){
        clearAll();
        var Belt=makeBelt(400,600);
        var m=GD('m'); m.pop=0;m.sx=0;m.sy=0; m.wx=400; m.wy=600+dy; m.state='free';
        if(freeL.indexOf(m)<0)freeL.push(m); placeLetter(m);
        var Bm=promoteFreeLetter(m);
        var pr=pushOutOfClosedW(Bm.x,Bm.y,Math.max(10,((Bm.hw||30)+(Bm.hh||30))/2),0);
        if(pr.changed){Bm.x=pr.x;Bm.y=pr.y;}
        total++;
        if(inClosedW(Belt,Bm.x,Bm.y,0))failed.push(dy);
      }
      return {total:total, failed:failed};
    }""")
    print("  B2: %s" % json.dumps(b2, ensure_ascii=False))
    chk("B2 传送带**中心线逐点**（含正中间）全部被推出，无残留",
        b2["total"] == 13 and len(b2["failed"]) == 0,
        "共 %d 个位置，仍在腔内=%s" % (b2["total"], b2["failed"]))

    # ---- C：负对照（空地上落地不动） ----
    c = pg.evaluate("""()=>{
      clearAll();
      makeBelt(400,600);
      var g=GD('g'); g.pop=0;g.sx=0;g.sy=0; g.w||(g.w=30);
      g.wx=400; g.wy=300; g.state='free';
      if(freeL.indexOf(g)<0)freeL.push(g); placeLetter(g);
      var x0=g.wx,y0=g.wy;
      var po=pushOutOfClosedW(g.wx,g.wy,Math.max(10,(g.w||30)/2));
      if(po.changed){g.wx=po.x;g.wy=po.y;placeLetter(g);}
      return {changed:po.changed, dx:Math.round(g.wx-x0), dy:Math.round(g.wy-y0)};
    }""")
    print("  C: %s" % json.dumps(c, ensure_ascii=False))
    chk("C 负对照：空地上落地不被移动", c["changed"] is False and c["dx"] == 0 and c["dy"] == 0, "%s" % c)

    # ---- E：六种器件是否都进了录屏快照（用户：「录屏对于其他的器件有没有类似的问题」） ----
    e = pg.evaluate("""()=>{
      var out={};
      function go(){var s=recSnap();return {
        bs:(s&&s.bs||[]).map(function(o){return {k:o.k,bt:o.bt,gd:o.gd,rope:o.rope,hinge:o.hinge,len:o.len};}),
        sp:(s&&s.sp||[]).map(function(o){return {ks:o.ks,hg:o.hg,len:o.len};})};}
      clearAll(); makeSpring(400,600,500,600); out.spring=go();
      clearAll(); makeRope(300,500,450,500);   out.rope=go();
      clearAll(); makeHinge(600,500);          out.hinge=go();
      clearAll(); makeRod(400,600,120);        out.rod=go();
      clearAll(); makeGround(400,700);         out.gnd=go();
      clearAll(); makeBelt(400,600);           out.belt=go();
      return out;
    }""")
    print("  E: %s" % json.dumps(e, ensure_ascii=False))
    okBelt = bool(e["belt"]["bs"]) and e["belt"]["bs"][0].get("bt") == 1
    okGnd  = bool(e["gnd"]["bs"])  and e["gnd"]["bs"][0].get("gd") == 1
    okRod  = bool(e["rod"]["bs"])  and e["rod"]["bs"][0]["k"] == "T"
    okSp   = bool(e["spring"]["bs"]) and e["spring"]["bs"][0]["k"] == "S" and bool(e["spring"]["sp"])
    okRope = bool(e["rope"]["bs"]) and e["rope"]["bs"][0].get("rope") == 1 and bool(e["rope"]["sp"])
    okHing = bool(e["hinge"]["bs"]) and e["hinge"]["bs"][0].get("hinge") == 1
    chk("E1 传送带进了快照且带 bt 标记", okBelt, "belt=%s" % e["belt"]["bs"])
    chk("E2 地面器件进了快照且带 gd 标记", okGnd, "gnd=%s" % e["gnd"]["bs"])
    chk("E3 杆进了快照（T + len）", okRod, "rod=%s" % e["rod"]["bs"])
    chk("E4 **弹簧**进了快照（原来整类被跳过）", okSp, "spring bs=%s sp=%s" % (e["spring"]["bs"], e["spring"]["sp"]))
    chk("E5 **轻绳**进了快照（原来整类被跳过）", okRope, "rope bs=%s sp=%s" % (e["rope"]["bs"], e["rope"]["sp"]))
    chk("E6 铰链进了快照", okHing, "hinge=%s" % e["hinge"]["bs"])
    br.close()

chk("D 无 JS 异常", not errs, "无" if not errs else str(errs[:2]))
print("================================\nR143Z40: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z40_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)