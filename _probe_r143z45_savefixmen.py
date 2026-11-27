# -*- coding: utf-8 -*-
"""_probe_r143z45_savefixmen.py —— 本轮三项（存档组合体 / 录屏组合体 / 无 spec 字母右键菜单）。

## A. bug 1792324726953：「符号组合体保存后再加载，其符号和次方会跑到界面左上角」
**真因**：`scnFrame` 记的 `gl`（字形表）**不足以还原 `mem`**。
`tokenSeq`/`layoutBody` 会把「同一个字母叠成上标」的那种（`mc²` 的第二个 c）合并成一个 `²` 字形：
  · `²` 在 `glyphs` 里（role=2，只进 glyphs）；
  · `mem` 里那个 c 已被合并掉 ⇒ `gl` 的 role=0 只剩**一个** c。
还原只按 `gl` ⇒ `mem` 少一个 c ⇒ `cCount` 2→1 ⇒ `²` 不再生成 ⇒ 残留在 (0,0)。
修：`scnFrame` 补记 `mt`（不含 massG 的 mem 类型串）+ `cc`/`vc`；`scnPostBody` 在 `refresh` 前按 `mt` 补齐。
★残留：`refresh` 重建 `glyphs` 时把旧字形移出数组却**不清 `body` 引用** ⇒ 旧字形自称"属于某体"，
  z43 的孤儿清理（`if(_ad.body)continue`）放过它 ⇒ 仍停在 (0,0)。收紧成「真在那个体的 glyphs 里」。

## B. 「现在的 bug 记录能否记录到那些符号组合体，不能的话修复一下」
录屏本来就记了 `mem`（字符序列）与 `gs`（字形槽位），但**同样缺「上标合并」这一层**。
修：`recSnap` 与 `scnFrame` 同口径补 `mt`/`cc`/`vc`。

## C. bug 1792499990440：「c 的右键菜单呢」
`c` **没有 spec**（`specIdForLetter('c')===null`），自由字母右键那条分支靠
`promoteFreeLetter(d)` 造宿主，它对无 spec 字母**返回 null** ⇒ `if(B)` 不成立 ⇒ **一个字都不弹**。
修：promote 失败时**手工造一个只承载菜单的临时宿主**（造体 → 挂字形 → 摘出 bodies → `d.body=null`）。
"""
import pathlib, sys, json
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
TARGET = HERE / "index.html"
if len(sys.argv) > 1:
    TARGET = pathlib.Path(sys.argv[1]).resolve()

OK = 0; FAILED = []
def chk(name, cond, msg=""):
    global OK
    if cond: OK += 1; print("  OK   %s | %s" % (name, msg))
    else: FAILED.append(name); print("  FAIL %s | %s" % (name, msg))

with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={"width":1432,"height":751})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(1000)

    # ---------- A：存档往返 ----------
    a = pg.evaluate("""()=>{
      function mkFree(ch,x,y){
        var d=GD(ch); d.pop=0;d.sx=0;d.sy=0; d.wx=x;d.wy=y;d.state='free';
        if(freeL.indexOf(d)<0)freeL.push(d); placeLetter(d); return d;
      }
      function show(B){return B?{g:(B.glyphs||[]).map(function(x){return x.type;}).join(''),
                                 mem:(B.mem||[]).map(function(x){return x.type;}).join(''),
                                 cCount:B.cCount,vCount:B.vCount}:null;}
      clearAll();
      var B=promoteFreeLetter(mkFree('m',500,400));
      attach(B, mkFree('c',510,400));
      attach(B, mkFree('c',520,400));
      try{refresh(B);}catch(e){}
      var src=show(B);
      var fr=scnFrame();
      var rec=null;(fr.bs||[]).forEach(function(o){if(!rec)rec=o;});
      scnBuild(fr);
      /* ★字形摆位与「孤儿隐藏」都在 syncGlyphs 里 —— 不调它的话，源字形自己也没被摆过，
         左上角会出现一堆假残留（判据仪器问题，不是产品问题）。 */
      try{ syncGlyphs(); }catch(e){}
      var B2=bodies.filter(function(b){return b&&!b.dead&&b.kind==null&&(b.glyphs||[]).length;})[0];
      var topLeft=[];
      document.querySelectorAll('.char').forEach(function(e){
        var r=e.getBoundingClientRect();
        if(getComputedStyle(e).display!=='none'&&r.x<80&&r.y<80&&r.width>0)
          topLeft.push((e.textContent||'').trim());
      });
      return {src:src, restored:show(B2),
              rec:{mt:rec?rec.mt:null,cc:rec?rec.cc:null,gl:rec?rec.gl:null},
              topLeft:topLeft};
    }""")
    print("  A: src=%s restored=%s topLeft=%s" % (a["src"], a["restored"], a["topLeft"]))
    chk("A1 存档记下了 mt（不含 massG 的 mem 类型串）与 cCount",
        a["rec"]["mt"] == "cc" and a["rec"]["cc"] == 2, "%s" % a["rec"])
    chk("A2 加载后 glyphs 与源一致（mc²，不是 mc）",
        a["restored"] and a["restored"]["g"] == a["src"]["g"] == "mc²",
        "src=%s restored=%s" % (a["src"]["g"] if a["src"] else None,
                                a["restored"]["g"] if a["restored"] else None))
    chk("A3 加载后 mem 与 cCount 正确（cCount 回到 2）",
        a["restored"] and a["restored"]["mem"] == "cc" and a["restored"]["cCount"] == 2,
        "mem=%s cCount=%s" % (a["restored"]["mem"] if a["restored"] else None,
                              a["restored"]["cCount"] if a["restored"] else None))
    chk("A4 **界面左上角没有残留字形**（用户报的「跑到左上角」）",
        len(a["topLeft"]) == 0, "左上角=%s" % a["topLeft"])

    # ---------- B：录屏记录组合体 ----------
    b = pg.evaluate("""()=>{
      function mkFree(ch,x,y){
        var d=GD(ch); d.pop=0;d.sx=0;d.sy=0; d.wx=x;d.wy=y;d.state='free';
        if(freeL.indexOf(d)<0)freeL.push(d); placeLetter(d); return d;
      }
      clearAll();
      var B=promoteFreeLetter(mkFree('m',400,300));
      attach(B, mkFree('c',410,300)); attach(B, mkFree('c',420,300));
      try{refresh(B);}catch(e){}
      var s=recSnap(true),rec=null;(s.bs||[]).forEach(function(o){if(!rec)rec=o;});
      return {glyphs:(B.glyphs||[]).map(function(g){return g.type;}).join(''),
              mem:(B.mem||[]).map(function(g){return g.type;}).join(''),
              cCount:B.cCount,
              recMem:rec?rec.mem:null, recMt:rec?rec.mt:null, recCc:rec?rec.cc:null};
    }""")
    print("  B: %s" % json.dumps(b, ensure_ascii=False))
    chk("B1 录屏记下了组合体的 mem 与字形表", b["recMem"] == "mcc" and b["glyphs"] == "mc²",
        "recMem=%s glyphs=%s" % (b["recMem"], b["glyphs"]))
    chk("B2 录屏也记下了 mt 与 cCount（回放才能重建上标）",
        b["recMt"] == "cc" and b["recCc"] == 2, "mt=%s cc=%s" % (b["recMt"], b["recCc"]))

    # ---------- C：无 spec 字母的右键菜单 ----------
    c0 = pg.evaluate("""()=>{
      clearAll();
      var d=GD('c'); d.pop=0;d.sx=0;d.sy=0; d.wx=500;d.wy=300;d.state='free';
      if(freeL.indexOf(d)<0)freeL.push(d); placeLetter(d);
      var r=d.el.getBoundingClientRect();
      return {spec:(typeof specIdForLetter==='function')?(specIdForLetter('c')||null):null,
              x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2)};
    }""")
    pg.mouse.click(c0["x"], c0["y"], button="right")
    pg.wait_for_timeout(500)
    menu = pg.evaluate("""()=>{
      var e=document.getElementById('menu');
      if(!e)return {open:false,txt:''};
      var st=getComputedStyle(e);
      return {open:(st.display!=='none'&&e.offsetWidth>0),
              cls:e.className||'', txt:(e.textContent||'').trim().slice(0,120)};
    }""")
    print("  C: spec=%s menu=%s" % (c0["spec"], json.dumps(menu, ensure_ascii=False)))
    chk("C1 c（无 spec）右键**会弹菜单**（原来一个字都不弹）",
        menu["open"] is True, "%s" % json.dumps(menu, ensure_ascii=False))
    chk("C2 菜单里有「复制」这条通用动作",
        "复制" in (menu.get("txt") or ""), "%s" % menu.get("txt"))

    # C3：右键无 spec 字母**不能在左上角留残影**（上轮修 C 时引入过：GD() 新造的字形没人摆位）
    ghosts = pg.evaluate("""()=>{
      var tl=[];
      document.querySelectorAll('.char').forEach(function(e){
        var b=e.getBoundingClientRect();
        if(getComputedStyle(e).display!=='none'&&b.x<80&&b.y<80&&b.width>0)
          tl.push((e.textContent||'').trim());
      });
      return tl;
    }""")
    print("  C3: 左上角残影=%s" % ghosts)
    chk("C3 右键 c 之后**左上角不出现残影**", len(ghosts) == 0, "残影=%s" % ghosts)

    # D：录屏补全（stt/pr 只记起点帧，逐帧不记）
    d = pg.evaluate("""()=>{
      function mkFree(ch,x,y){
        var q=GD(ch); q.pop=0;q.sx=0;q.sy=0; q.wx=x;q.wy=y;q.state='free';
        if(freeL.indexOf(q)<0)freeL.push(q); placeLetter(q); return q;
      }
      clearAll();
      var B=promoteFreeLetter(mkFree('m',400,300));
      attach(B, mkFree('c',410,300));
      B.param.mass=2.5; B.param.mu=0.3;
      try{refresh(B);}catch(e){}
      var s1=recSnap(true), r1=null;(s1.bs||[]).forEach(function(o){if(!r1)r1=o;});
      var s2=recSnap(false), r2=null;(s2.bs||[]).forEach(function(o){if(!r2)r2=o;});
      return {fullStt:!!(r1&&r1.stt), fullPr:!!(r1&&r1.pr), pr:r1?r1.pr:null,
              frameStt:!!(r2&&r2.stt), framePr:!!(r2&&r2.pr),
              fullSize:r1?JSON.stringify(r1).length:0, frameSize:r2?JSON.stringify(r2).length:0};
    }""")
    print("  D: %s" % json.dumps(d, ensure_ascii=False))
    chk("D1 录屏**起点帧**记下了整包状态 stt 与参数 pr",
        d["fullStt"] and d["fullPr"] and d["pr"] and d["pr"].get("mass") == 2.5,
        "stt=%s pr=%s" % (d["fullStt"], d["pr"]))
    chk("D2 逐帧**不**重复记 stt/pr（体积可控：逐帧远小于起点帧）",
        (not d["frameStt"]) and (not d["framePr"]) and d["frameSize"] < d["fullSize"] / 2,
        "full=%d frame=%d" % (d["fullSize"], d["frameSize"]))
    br.close()

chk("E 无 JS 异常", not errs, "无" if not errs else str(errs[:2]))
print("================================\nR143Z45: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z45_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)