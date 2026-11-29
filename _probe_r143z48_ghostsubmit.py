# -*- coding: utf-8 -*-
"""_probe_r143z48_ghostsubmit.py —— 本轮两项修复（器件虚影漏 ground / 提交表单残留）。

## A. bug 1792837384369「墙壁拖动时在拖的过程中没有显示物体」
`drawDeviceGhost(id,cx,cy)` 只覆盖了 `spring / rod / belt / hinge / rope` **五个器件**，
**漏了 `ground`（地面/墙面）** —— 从面板拖「地面/墙面」时，拖动全程一个虚影都不画，
只有松手才凭空出现。
修：补 ground 分支，走 `drawGroundBody` 喂桩对象（与松手后 `makeGround` 造的体同一份渲染）。

## B. bug 1792837560691「在 bug 提交页面时，上个提交的 bug 仍然会显示出来」
`bugSubmit()` 成功后只做了 `REC.submitted=true; recUI();`（切 UI），
**表单本身一个字都没清**：描述框 `bugdesc.value` 与截图数组 `BUG_SHOTS` 原样留着
⇒ 用户再打开提交框看到的是**上一次那条**的描述与截图。录屏只录画布，当然录不到这个残留。
修：成功即清空描述 + 截图 + 提示。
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
    pg = br.new_page(viewport={"width":1536,"height":960})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(1000)

    # ---------- A：器件虚影覆盖所有器件 ----------
    a = pg.evaluate("""()=>{
      clearAll();
      function inkAt(cx,cy){
        var c=document.getElementById('cv'); var x=c.getContext('2d');
        var d=x.getImageData(Math.max(0,cx-80), Math.max(0,cy-24), 160, 48).data, n=0;
        for(var i=0;i<d.length;i+=4){ if(d[i+3]>10 && (d[i]<200||d[i+1]<200||d[i+2]<200)) n++; }
        return n;
      }
      var out={};
      var ids=['spring','rod','belt','ground','hinge','rope'];
      for(var k=0;k<ids.length;k++){
        var id=ids[k], cx=300+k*180, cy=400;
        var before=inkAt(cx,cy);
        try{ drawDeviceGhost(id,cx,cy); }catch(e){ out[id+'_err']=String(e); }
        out[id]=inkAt(cx,cy)-before;
      }
      return out;
    }""")
    print("  A: %s" % json.dumps(a, ensure_ascii=False))
    chk("A1 「地面/墙面」(ground) 拖动虚影**会画出来**（原来 0 像素）",
        a.get("ground", 0) > 100, "ground 墨迹=%s" % a.get("ground"))
    chk("A2 其余 5 个器件的虚影仍正常（回归对照）",
        all(a.get(k, 0) > 100 for k in ("spring","rod","belt","hinge","rope")),
        "%s" % {k: a.get(k) for k in ("spring","rod","belt","hinge","rope")})

    # ---------- B：提交成功后清空表单 ----------
    b = pg.evaluate("""async ()=>{
      window.fetch=function(){return Promise.resolve({ok:true,json:function(){return Promise.resolve({ok:true,id:'TESTID'});}});};
      if(!bugdesc)return {err:'bugdesc 不存在'};
      bugdesc.value='上一次的描述内容';
      try{ BUG_SHOTS.push({w:10,h:10,d:'data:image/jpeg;base64,xx'}); }catch(e){}
      var before={desc:bugdesc.value, shots:(typeof BUG_SHOTS!=='undefined'?BUG_SHOTS.length:null)};
      try{ bugSubmit(); }catch(e){ return {err:String(e)}; }
      await new Promise(function(r){setTimeout(r,400);});
      return {before:before, after:{desc:bugdesc.value,
              shots:(typeof BUG_SHOTS!=='undefined'?BUG_SHOTS.length:null)}};
    }""")
    print("  B: %s" % json.dumps(b, ensure_ascii=False))
    chk("B1 提交成功后描述框**被清空**",
        b.get("after") and b["after"]["desc"] == "" , "%s" % b.get("after"))
    chk("B2 提交成功后截图数组**被清空**",
        b.get("after") and b["after"]["shots"] == 0, "%s" % b.get("after"))
    br.close()

chk("C 无 JS 异常", not errs, "无" if not errs else str(errs[:2]))
print("================================\nR143Z48: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z48_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)