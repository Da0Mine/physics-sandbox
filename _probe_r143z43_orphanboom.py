# -*- coding: utf-8 -*-
"""_probe_r143z43_orphanboom.py —— 本轮三项（禁输负号 / 孤儿字形 / mc² 爆炸清空）。

## A. bug 1792159017422（第二轮：「我还是能在那个输入框输入负数并回车，改成不能输入负号」）
上一版只加了 `min` 属性 —— HTML 的 `min` **拦不住手打**。修：`keydown` 吞掉「-」与数字键盘
`Subtract`，`input` 里把负值改写回最小值。角度类（min 为 null）不受影响。

## B. 录屏 rec_2026-11-27-09-58-58：「m 拖不动 / 拖到旁边会拖动 c / 就像 c 覆盖在界面上方」
**真因**：存在「三不管」字形 —— `body=null`（不属任何体）、不在 `freeL`、也不是面板 dock 的字母。
**没有任何代码给它摆位置** ⇒ `left/top` 停在初始位置，而 `.char` 有 42×48 的命中区
⇒ 像一块透明板子盖在画布上，点它会命中它。
★实测：人为造一个孤儿放在 (922,180)，它的 rect 恰好是 **(901,156)** —— 与用户点击的 (922,180) 重合。
修：`syncGlyphs` 每帧把这类孤儿 `display:none`（排除正在拖的 / 面板的 / 属体的 / 自由字母）。

## C. 「mc² 的爆炸怎么炸不掉字符 m」
`explodeBody` 原来只清 `B.glyphs`。加固成 `glyphs ∪ massG ∪ mem` 并集，避免漏网。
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

    # ---------- A：禁输负号 ----------
    a = pg.evaluate("""()=>{
      var got=[];
      var el=mkSizeNum('宽 w','m',function(){return 1;},function(v){got.push(v);},0);
      var inp=el.querySelector('input');
      var kd=new KeyboardEvent('keydown',{key:'-',code:'Minus',bubbles:true,cancelable:true});
      inp.dispatchEvent(kd);
      var kd2=new KeyboardEvent('keydown',{key:'Subtract',code:'NumpadSubtract',bubbles:true,cancelable:true});
      inp.dispatchEvent(kd2);
      inp.value='-50'; inp.dispatchEvent(new Event('input',{bubbles:true}));
      var vAfter=inp.value;
      got.length=0;
      inp.value='3.5'; inp.dispatchEvent(new Event('input',{bubbles:true}));
      var posOk=(inp.value==='3.5' && got.length===1 && got[0]===3.5);
      /* 角度类不受限 */
      var gotA=[];
      var el2=mkSizeNum('圆弧角度','°',function(){return 90;},function(v){gotA.push(v);});
      var inp2=el2.querySelector('input');
      var kd3=new KeyboardEvent('keydown',{key:'-',code:'Minus',bubbles:true,cancelable:true});
      inp2.dispatchEvent(kd3);
      inp2.value='-30'; inp2.dispatchEvent(new Event('input',{bubbles:true}));
      return {dash:kd.defaultPrevented, numpad:kd2.defaultPrevented,
              negValue:vAfter, posOk:posOk,
              angleDash:kd3.defaultPrevented, angleVal:inp2.value, angleGot:gotA};
    }""")
    print("  A: %s" % json.dumps(a, ensure_ascii=False))
    chk("A1 「-」与数字键盘 Subtract 键都被吞掉（不能输入负号）",
        a["dash"] is True and a["numpad"] is True, "dash=%s numpad=%s" % (a["dash"], a["numpad"]))
    chk("A2 粘贴/程序写入 -50 ⇒ 框里被改回 0", a["negValue"] == "0", "value=%s" % a["negValue"])
    chk("A3 正数照常（3.5 正常落地）", a.get("posOk") is True, "%s" % a.get("posOk"))
    chk("A4 角度类不受限（- 键不被吞、-30 正常）",
        a["angleDash"] is False and a["angleVal"] == "-30" and a["angleGot"] == [-30],
        "dash=%s val=%s got=%s" % (a["angleDash"], a["angleVal"], a["angleGot"]))

    # ---------- B：孤儿字形 ----------
    b = pg.evaluate("""()=>{
      function mkFree(ch,x,y){
        var d=GD(ch); d.pop=0;d.sx=0;d.sy=0; d.wx=x;d.wy=y;d.state='free';
        if(freeL.indexOf(d)<0)freeL.push(d); placeLetter(d); return d;
      }
      clearAll();
      var m0=mkFree('m',600,400);
      var B=promoteFreeLetter(m0);
      attach(B, mkFree('M',605,400));
      var freeG=mkFree('g',700,400);
      var dockC=GD('c');
      try{ syncGlyphs(); render(); }catch(e){}
      var Mg=(B.glyphs||[]).filter(function(g){return g.type==='M';})[0];
      var normal={m:m0.el?getComputedStyle(m0.el).display:null,
                  M:Mg&&Mg.el?getComputedStyle(Mg.el).display:null,
                  g:freeG.el?getComputedStyle(freeG.el).display:null};
      /* 造孤儿：body=null 且移出 freeL */
      var orph=GD('m'); orph.pop=0; orph.sx=0;orph.sy=0;
      orph.wx=922; orph.wy=180; orph.state='free';
      if(freeL.indexOf(orph)<0)freeL.push(orph);
      placeLetter(orph);
      var fi=freeL.indexOf(orph); if(fi>=0)freeL.splice(fi,1);
      orph.body=null;
      var before=orph.el?getComputedStyle(orph.el).display:null;
      var rect=orph.el?(function(r){return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width)};})(orph.el.getBoundingClientRect()):null;
      try{ syncGlyphs(); render(); }catch(e){}
      var after=orph.el?getComputedStyle(orph.el).display:null;
      return {normal:normal, before:before, after:after, rect:rect};
    }""")
    print("  B: %s" % json.dumps(b, ensure_ascii=False))
    chk("B1 正常场景三处都**不误伤**（体字形 m/M、自由字母 g 都还显示）",
        b["normal"]["m"] not in ("none", None) and b["normal"]["M"] not in ("none", None)
        and b["normal"]["g"] not in ("none", None), "%s" % b["normal"])
    chk("B2 「三不管」孤儿被隐藏（清理前 block → 清理后 none）",
        b["before"] == "block" and b["after"] == "none",
        "before=%s after=%s" % (b["before"], b["after"]))
    chk("B3 ★孤儿的命中框确实盖在用户点击处附近（≈922,180）",
        b["rect"] is not None and abs(b["rect"]["x"] - 901) <= 40 and abs(b["rect"]["y"] - 156) <= 40,
        "rect=%s" % b["rect"])

    # ---------- C：mc² 爆炸清空 ----------
    c = pg.evaluate("""()=>{
      var out={};
      function mkFree(ch,x,y){
        var d=GD(ch); d.pop=0;d.sx=0;d.sy=0; d.wx=x;d.wy=y;d.state='free';
        if(freeL.indexOf(d)<0)freeL.push(d); placeLetter(d); return d;
      }
      /* C1：自动拼 mc² */
      clearAll();
      var pr=WHOLE_PRESETS.filter(function(p){return p.name==='mc²';})[0];
      var B=spawnWhole(pr,400,300);
      var mG=null; (B.glyphs||[]).forEach(function(g){ if((g.type||g.ch)==='m') mG=g; });
      for(var i=0;i<200;i++){ try{ stepExplode(1/60); stepPhysics(1/60); }catch(e){} if(bodies.indexOf(B)<0) break; }
      out.auto={removed:bodies.indexOf(B)<0, mDead:mG?!!mG.dead:null,
                mElParent:mG&&mG.el?(mG.el.parentNode?'still':'removed'):'noel',
                freeLeft:freeL.filter(function(d){return !d.dead;}).length};
      /* C2：手工拼 mc² */
      clearAll();
      var m0=mkFree('m',600,300);
      var B2=promoteFreeLetter(m0);
      attach(B2, mkFree('c',605,300));
      attach(B2, mkFree('c',610,300));
      var mG2=null; (B2.glyphs||[]).forEach(function(g){ if((g.type||g.ch)==='m') mG2=g; });
      for(var i2=0;i2<200;i2++){ try{ stepExplode(1/60); stepPhysics(1/60); }catch(e){} if(bodies.indexOf(B2)<0) break; }
      out.manual={removed:bodies.indexOf(B2)<0, mDead:mG2?!!mG2.dead:null,
                  mElParent:mG2&&mG2.el?(mG2.el.parentNode?'still':'removed'):'noel',
                  freeLeft:freeL.filter(function(d){return !d.dead;}).length,
                  massG:B2.massG===null?null:(B2.massG?B2.massG.type:'null'),
                  memLen:(B2.mem||[]).length};
      return out;
    }""")
    print("  C: %s" % json.dumps(c, ensure_ascii=False))
    chk("C1 mc²（自动拼）爆炸后：体消失、m 死、元素移除、无残留自由字母",
        c["auto"]["removed"] and c["auto"]["mDead"] and c["auto"]["mElParent"] == "removed"
        and c["auto"]["freeLeft"] == 0, "%s" % c["auto"])
    chk("C2 mc²（手工拼）爆炸后：同样彻底清空（massG/mem 也置空）",
        c["manual"]["removed"] and c["manual"]["mDead"] and c["manual"]["mElParent"] == "removed"
        and c["manual"]["freeLeft"] == 0 and c["manual"]["memLen"] == 0,
        "%s" % c["manual"])
    br.close()

chk("D 无 JS 异常", not errs, "无" if not errs else str(errs[:2]))
print("================================\nR143Z43: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z43_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)