# -*- coding: utf-8 -*-
"""_probe_r143z44_copyneg.py —— 本轮两项（组合体复制 / 长度参数禁负号）。

## A. 「怎么会出这样的问题，对 mc² 复制，出来的是 m（m+c）？」
**真因 = 双表示差异**：
  · `promoteFreeLetter` 造的体把 `massG` **也 push 进了 mem**（手工拼 mc² ⇒ `mem=['m','c','c']`）
  · `spawnWhole` 造的体 `massG` **不在 mem 里**（预设 mc² ⇒ `mem=['c','c']`）
`copyBody` 旧代码**无条件照抄 `src.mem`** ⇒ 手工拼那一支的副本变成
`mem=[m,c,c]` **再加一个**新建的 `massG=m` ⇒ **mem 里两个 m**，`tokenSeq` 排出 `m(m+c)`。
修：复制时跳过与 `src.massG` 同对象的项。

## B. 「1792159017422 还是能打负号进去，回车后还是显示 -4」
**我第一次改错了地方**：改的是 `mkSizeNum`（尺寸框：半径/宽/高/角度），
而用户说的「长度设置」是**参数面板里那一行**（杆长/弹簧长/绳长/地面长）—— 由 `nu` 渲染。
三处真问题：
  1. `nu` **没有 `min`/`max`**，而且 `spec.min/max` 是**像素**、框里是**米**（要 `/siK`）；
  2. 负号没有拦截；
  3. `applyParam` 收到 `-4` 一路走到 `setRodLen`，那里**只保证 len>0**
     ⇒ 杆长被设成 **1px**（面板显示 0.004m），比负数更难发现；
     blur 里又**用用户输入的 v 写回框** ⇒ 参数已是 1、框里写着 -4。
修：① `nu` 按 `spec.min/max`（÷siK）设属性；② `keydown` 吞 `-`/`Subtract`（仅 `spec.min>=0`）；
    ③ `applyParam` 入口对**4 个长度 key**按 spec 钳制；④ blur 从真值回读（`paramV(B,spec.key)`）。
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

    # ---------- A：组合体复制 ----------
    a = pg.evaluate("""()=>{
      var out={};
      function mkFree(ch,x,y){
        var d=GD(ch); d.pop=0;d.sx=0;d.sy=0; d.wx=x;d.wy=y;d.state='free';
        if(freeL.indexOf(d)<0)freeL.push(d); placeLetter(d); return d;
      }
      function show(B){return B?{g:(B.glyphs||[]).map(function(x){return x.type;}).join(''),
                                 mem:(B.mem||[]).map(function(x){return x.type;}).join(''),
                                 massG:B.massG?B.massG.type:null,
                                 cCount:B.cCount, vCount:B.vCount}:null;}
      function doCopy(B){
        copyBody(B);
        for(var i=bodies.length-1;i>=0;i--){ if(bodies[i]&&bodies[i]!==B&&!bodies[i].dead) return bodies[i]; }
        return null;
      }
      /* 手工拼 mc² */
      clearAll();
      var B=promoteFreeLetter(mkFree('m',500,400));
      attach(B, mkFree('c',505,400)); attach(B, mkFree('c',510,400));
      try{refresh(B);}catch(e){}
      out.manualMc2={src:show(B), copy:show(doCopy(B))};
      /* 手工拼 mg / GMm */
      clearAll();
      var a1=promoteFreeLetter(mkFree('m',500,400)); attach(a1, mkFree('g',505,400));
      try{refresh(a1);}catch(e){}
      out.manualMg={src:show(a1), copy:show(doCopy(a1))};
      clearAll();
      var b1=promoteFreeLetter(mkFree('m',500,400));
      attach(b1, mkFree('M',505,400)); attach(b1, mkFree('G',510,400));
      try{refresh(b1);}catch(e){}
      out.manualGMm={src:show(b1), copy:show(doCopy(b1))};
      /* 全部预设 */
      out.presets={};
      WHOLE_PRESETS.forEach(function(p){
        clearAll();
        var X=spawnWhole(p,500,400);
        if(!X)return;
        var s1=show(X), s2=show(doCopy(X));
        out.presets[p.name]={src:s1?s1.g:null, copy:s2?s2.g:null,
                              same:!!(s1&&s2&&s1.g===s2.g)};
      });
      return out;
    }""")
    print("  A: manual mc² src=%s copy=%s" % (a["manualMc2"]["src"], a["manualMc2"]["copy"]))
    chk("A1 手工拼 mc² 复制后仍是 mc²（不是 m(m+c)）",
        a["manualMc2"]["copy"] and a["manualMc2"]["copy"]["g"] == "mc²",
        "src=%s copy=%s" % (a["manualMc2"]["src"]["g"], a["manualMc2"]["copy"]["g"]))
    chk("A2 副本 mem 不再含重复的 massG（手工来源 mem 从 mcc → cc）",
        a["manualMc2"]["copy"]["mem"] == "cc",
        "copy.mem=%s" % a["manualMc2"]["copy"]["mem"])
    chk("A3 手工拼 mg 复制后仍是 mg",
        a["manualMg"]["copy"] and a["manualMg"]["copy"]["g"] == "mg",
        "%s" % (a["manualMg"]["copy"]["g"] if a["manualMg"]["copy"] else None))
    chk("A4 手工拼 GMm 复制后仍是 GMm",
        a["manualGMm"]["copy"] and a["manualGMm"]["copy"]["g"] == "GMm",
        "%s" % (a["manualGMm"]["copy"]["g"] if a["manualGMm"]["copy"] else None))
    bad = [k for k,v in a["presets"].items() if not v["same"]]
    chk("A5 全部 %d 个预设复制后 glyphs 完全一致" % len(a["presets"]),
        len(bad) == 0, "不一致=%s" % bad)

    # ---------- B：长度参数禁负号 ----------
    b = pg.evaluate("""()=>{
      var out={};
      clearAll();
      var R=makeRod(400,500,170);
      R.fixed=true; if(R.mb&&Matter&&Matter.Body)Matter.Body.setStatic(R.mb,true);
      var spec=PARAM_DEFS['rodlen'];
      out.spec={min:spec.min,max:spec.max,siK:spec.siK};
      /* ① 钳制：直接喂 -1040（= -4m×260） */
      applyParam(R,spec,-4*spec.siK);
      out.lenAfterNeg=R.len;
      out.paramVAfter=paramV(R,'rodlen');
      /* ② 顺手确认上界也夹住 */
      applyParam(R,spec,999999);
      out.lenAfterBig=R.len;
      /* ③ 面板里这一行的 min/max 属性 */
      applyParam(R,spec,170);
      openParams(R,null);
      var t=null;
      document.querySelectorAll('#prows input[type=number], #prows input[type=text]').forEach(function(e){
        if(t)return; var row=e.closest('.prow');
        if(row&&/杆长/.test(row.textContent||''))t=e;
      });
      out.found=!!t;
      if(t){
        out.attrMin=t.getAttribute('min'); out.attrMax=t.getAttribute('max');
        var kd=new KeyboardEvent('keydown',{key:'-',code:'Minus',bubbles:true,cancelable:true});
        t.dispatchEvent(kd);
        out.dashBlocked=kd.defaultPrevented;
        var kd2=new KeyboardEvent('keydown',{key:'Subtract',code:'NumpadSubtract',bubbles:true,cancelable:true});
        t.dispatchEvent(kd2);
        out.numpadBlocked=kd2.defaultPrevented;
      }
      /* ④ 角度行不受限（- 键不该被吞） */
      var specAng=PARAM_DEFS['vang'];
      out.angMin = (specAng&&specAng.min!=null)?specAng.min:null;
      return out;
    }""")
    print("  B: %s" % json.dumps(b, ensure_ascii=False))
    chk("B1 喂 -4m（-1040px）时杆长被夹到 spec.min=60（不是 1）",
        b["lenAfterNeg"] == 60, "len=%s" % b["lenAfterNeg"])
    chk("B2 喂超大值时被夹到 spec.max=420", b["lenAfterBig"] == 420, "len=%s" % b["lenAfterBig"])
    chk("B3 面板「杆长」框的 min/max 按 siK 换算成米（0.2308 / 1.6154）",
        b["found"] and b["attrMin"] and abs(float(b["attrMin"]) - 60/260.0) < 0.01
        and abs(float(b["attrMax"]) - 420/260.0) < 0.01,
        "min=%s max=%s" % (b.get("attrMin"), b.get("attrMax")))
    chk("B4 「-」与数字键盘 Subtract 键都被吞掉",
        b.get("dashBlocked") is True and b.get("numpadBlocked") is True,
        "dash=%s numpad=%s" % (b.get("dashBlocked"), b.get("numpadBlocked")))
    br.close()

chk("C 无 JS 异常", not errs, "无" if not errs else str(errs[:2]))
print("================================\nR143Z44: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z44_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)