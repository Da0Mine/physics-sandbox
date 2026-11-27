# -*- coding: utf-8 -*-
"""_probe_r143z42_negmergegrav.py —— 本轮三项（长度负数 / mc²与GMm 拼接 / 万有引力只吸质点）。

## A. bug 1792159017422「在长度设置中，输入框出现允许长度为负的情况」
`mkSizeNum`（参数面板的尺寸输入框）**没有 `min`**，手打 `-50` 会被 `set(v)` 原样吃下去；
`applyParam` 那一层虽然都 clamp，但框里显示的还是负数、几何也会先抖一下。
修：长度类传入 `min=0`（输入框属性 + 输入时按最小值生效 + 回车纠正显示），角度类不传。

## B. 「mc² 拼不出来了，只能拼到 mc」+「同步检查其他拼接体」
`canMergeRaw` 里 **c 的独立守卫** 用的是 `B.mem.length>=2`，而 `promoteFreeLetter` 把 `massG`
也 push 进了 mem ⇒ `mc` 体 `mem=['m','c']` 长度就是 2 ⇒ **第二个 c 被拒**。
同一处病还有 **G 的独立分支**：`mM` 体 `mem=['m','M']` 长度 2 ⇒ **G 加不进去 ⇒ GMm 拼不出**。
修：两处都改用 `_effLen`（不含 massG）；c 那条还要区分「叠加成 c²」与「塞新常量（Gmc）」。

## C. 「万有引力应该只对 m 和 M 单个字符产生吸引，怎么也对 mc 也吸引」
`stepGravity` 的循环只排除 `kind/bh/isWell`，而**所有公式体的 kind 都是空** ⇒ `mc`/`mg`/`GM`
全被吸。修：只对「质点」（`isLoneMassBody`）或双星/轨道整体（`isMVR`）施加引力。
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
    pg = br.new_page(viewport={"width":790,"height":1102})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(1000)

    # ---------- A：尺寸输入框 min ----------
    # 直接测 mkSizeNum 本身（面板要满足特定条件才 buildSizeFields，间接测不稳）
    a = pg.evaluate("""()=>{
      var got=[];
      var el=mkSizeNum('宽 w','m',
        function(){return 1;},
        function(v){got.push(v);},
        0);
      var inp=el.querySelector('input');
      var minAttr=inp?inp.getAttribute('min'):null;
      /* 手打 -50（模拟用户输入） */
      if(inp){inp.value='-50';inp.dispatchEvent(new Event('input',{bubbles:true}));}
      /* 角度类不传 min ⇒ 应当没有 min 属性、且负值能落地 */
      var gotA=[];
      var el2=mkSizeNum('圆弧角度','°',
        function(){return 90;},
        function(v){gotA.push(v);});
      var inp2=el2.querySelector('input');
      var minAttr2=inp2?inp2.getAttribute('min'):null;
      if(inp2){inp2.value='-30';inp2.dispatchEvent(new Event('input',{bubbles:true}));}
      return {minAttr:minAttr, gotOnNegative:got, minAttrAngle:minAttr2, gotAngle:gotA};
    }""")
    print("  A: %s" % json.dumps(a, ensure_ascii=False))
    chk("A1 长度类尺寸框带 min=0（原来没有，可手打负数）", a.get("minAttr") == "0", "min=%s" % a.get("minAttr"))
    chk("A2 打 -50 时 setter 收到的是 0（负值不落地，几何不会出现负尺寸）",
        a.get("gotOnNegative") == [0] or (a.get("gotOnNegative") and min(a["gotOnNegative"]) >= 0),
        "got=%s" % a.get("gotOnNegative"))
    chk("A3 角度类**不传 min**（可为负），-30 能正常落地",
        a.get("minAttrAngle") is None and a.get("gotAngle") == [-30],
        "min=%s got=%s" % (a.get("minAttrAngle"), a.get("gotAngle")))

    # ---------- B：拼接可达性 ----------
    b = pg.evaluate("""()=>{
      function mkFree(ch,x,y){
        var d=GD(ch); d.pop=0;d.sx=0;d.sy=0; d.wx=x;d.wy=y;d.state='free';
        if(freeL.indexOf(d)<0)freeL.push(d); placeLetter(d); return d;
      }
      function build(letters){
        clearAll();
        var B=promoteFreeLetter(mkFree(letters[0],500,500));
        if(!B)return {ok:false,why:'base null'};
        var rej=[];
        for(var i=1;i<letters.length;i++){
          var d=mkFree(letters[i],505+i*4,500);
          if(canMerge(B,d))attach(B,d); else rej.push(letters[i]);
        }
        try{refresh(B);}catch(e){}
        return {ok:true,glyphs:(B.glyphs||[]).map(function(g){return g.type;}).join(''),rejected:rej};
      }
      return {
        mc2: build(['m','c','c']),
        mg:  build(['m','g']),
        mv2: build(['m','v','v']),
        GMm_from_m: build(['m','M','G']),
        GMm_from_M: build(['M','m','G']),
        neg_Gmc:    build(['m','G','c']),
        neg_mga:    build(['m','g','a'])
      };
    }""")
    print("  B: %s" % json.dumps(b, ensure_ascii=False))
    chk("B1 mc² 能逐字母拼出来（m→c→c），glyphs == 'mc²'",
        b["mc2"]["ok"] and b["mc2"]["glyphs"] == "mc²" and not b["mc2"]["rejected"], "%s" % b["mc2"])
    chk("B2 GMm 能逐字母拼出来（m→M→G 与 M→m→G 两路都行）",
        b["GMm_from_m"].get("glyphs") == "GMm" and b["GMm_from_M"].get("glyphs") == "GMm",
        "m→M→G=%s / M→m→G=%s" % (b["GMm_from_m"], b["GMm_from_M"]))
    chk("B3 回归对照：mg / mv² 仍可达",
        b["mg"].get("glyphs") == "mg" and b["mv2"].get("glyphs") == "mv²",
        "mg=%s mv²=%s" % (b["mg"].get("glyphs"), b["mv2"].get("glyphs")))
    chk("B4 负对照：Gmc 仍被拒（没把「已有表达式不许塞常量」放开）",
        b["neg_Gmc"]["ok"] and "c" in b["neg_Gmc"]["rejected"], "%s" % b["neg_Gmc"])
    chk("B5 负对照：m+g+a 仍被拒（不在任何预设里）",
        b["neg_mga"]["ok"] and "a" in b["neg_mga"]["rejected"], "%s" % b["neg_mga"])

    # ---------- C：万有引力只吸质点 ----------
    c = pg.evaluate("""()=>{
      function mkFree(ch,x,y){
        var d=GD(ch); d.pop=0;d.sx=0;d.sy=0; d.wx=x;d.wy=y;d.state='free';
        if(freeL.indexOf(d)<0)freeL.push(d); placeLetter(d); return d;
      }
      function trial(letters){
        clearAll();
        var pr=WHOLE_PRESETS.filter(function(p){return p.name==='GMm/r²';})[0];
        var Well=spawnWhole(pr,600,400);
        Well.fixed=true; if(Well.mb&&Matter&&Matter.Body)Matter.Body.setStatic(Well.mb,true);
        var tgt=promoteFreeLetter(mkFree(letters[0],450,400));
        for(var k=1;k<letters.length;k++) attach(tgt,mkFree(letters[k],455+k*4,400));
        tgt.vx=0;tgt.vy=0;
        var x0=tgt.x;
        for(var i=0;i<90;i++){ try{stepGravity(1/60);stepPhysics(1/60);}catch(e){} }
        return {glyphs:(tgt.glyphs||[]).map(function(g){return g.type;}).join(''),
                dx:Math.round(tgt.x-x0), lone:isLoneMassBody(tgt), isMVR:isMVR(tgt)};
      }
      return {m:trial(['m']), mc:trial(['m','c']), mg:trial(['m','g']), mv2r:trial(['m','v','v','r'])};
    }""")
    print("  C: %s" % json.dumps(c, ensure_ascii=False))
    chk("C1 正对照：孤立的 m 仍被万有引力吸引（|dx| ≥ 20）",
        abs(c["m"]["dx"]) >= 20, "dx=%s" % c["m"]["dx"])
    chk("C2 **mc 不再被吸引**（用户报的那条）", abs(c["mc"]["dx"]) <= 2 and c["mc"]["lone"] is False,
        "dx=%s lone=%s" % (c["mc"]["dx"], c["mc"]["lone"]))
    chk("C3 mg 也不被吸引（只有自身重力下落，水平位移≈0）",
        abs(c["mg"]["dx"]) <= 2, "dx=%s" % c["mg"]["dx"])
    chk("C4 回归对照：mv²/r（双星/轨道整体）仍走吸引通道",
        abs(c["mv2r"]["dx"]) >= 20 and c["mv2r"]["isMVR"] is True,
        "dx=%s isMVR=%s" % (c["mv2r"]["dx"], c["mv2r"]["isMVR"]))
    br.close()

chk("D 无 JS 异常", not errs, "无" if not errs else str(errs[:2]))
print("================================\nR143Z42: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z42_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)