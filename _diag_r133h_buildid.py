# -*- coding: utf-8 -*-
"""_diag_ 取证台 R133h-b：**判定用户那条录屏出自哪一代**。

为什么需要它：`REC_APP_VER` 从 R133e 之后就再没更新过（L17604），三代录屏都写 'R133e'
⇒ 版本字段**不可判代**。而 R133e / R133f / R133g 对「撞墙后轨迹」的行为**完全不同**：
  · R133e：`shatter` 不接轨迹 ⇒ 体没了，轨迹**当帧瞬失**、点数全丢；
  · R133f：有 `trailRetire` 残影池 ⇒ 旧轨迹淡出 1.6s，**碎出的字符没有轨迹** ⇒ 用户看到
            「轨迹自己关掉了」（且再也画不出来）；
  · R133g：`shatter('split')` 里 `trailInherit` ⇒ 字符继承开关，轨迹从碎点接着画。
判代方法：录屏 `events` 里记了**面板控件的绝对坐标**（`DIV.pval (1020.5,454)`、
`BUTTON.tsw (947,620.5)`、`BUTTON#pclose (1021,440)`）。把同一操作（`m` 拖到
`(919,361)` → 右键 → 参数）跑在三代快照上，谁的面板几何与录屏一致，谁就是用户当时那一代。

探针纪律：只读产品；参数走 CLI；末行只报 DONE。
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

JS_ELEM_AT = r"""
([sel])=>{
  var list=document.querySelectorAll(sel||'.char');
  var out=[];
  for(var i=0;i<list.length;i++){
    var r=list[i].getBoundingClientRect();
    if(r.width<2||r.height<2)continue;
    var st=getComputedStyle(list[i]);
    if(st.display==='none'||st.visibility==='hidden')continue;
    out.push({txt:String(list[i].textContent||'').slice(0,4),
      cx:Math.round(r.left+r.width/2), cy:Math.round(r.top+r.height/2),
      inPanel:!!list[i].closest('#panel')});
  }
  return out;
}
"""

JS_VER = r"""
()=>({
  appver:(typeof REC_APP_VER!=='undefined')?REC_APP_VER:null,
  hasInherit:(typeof trailInherit==='function'),
  hasRetire:(typeof trailRetire==='function'),
  hasReset:(typeof trailResetOn==='function'),
  hasSubpage:(typeof renderTrailSubview==='function'),
  tbtnCss:(function(){try{
     var ss=document.styleSheets,out=[];
     for(var i=0;i<ss.length;i++){var rr=ss[i].cssRules||[];
       for(var j=0;j<rr.length;j++){var t=rr[j].selectorText||'';
         if(t.indexOf('.tbtn')>=0)out.push(t);}}
     return out;}catch(e){return ['ERR'];}})()
})
"""


def one(path, label):
    url = "file:///" + os.path.abspath(path).replace("\\", "/")
    res = {"label": label, "path": os.path.basename(path)}
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1432, "height": 751}, device_scale_factor=2)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url); pg.wait_for_timeout(1400)
        res["ver"] = pg.evaluate(JS_VER)
        pg.evaluate("()=>{var t=document.getElementById('panelToggle');if(t)t.click();}")
        pg.wait_for_timeout(450)
        pal = pg.evaluate(JS_ELEM_AT, [".char"])
        m = None
        for c in pal:
            if c["txt"] == "m" and c["inPanel"]:
                m = c; break
        if not m:
            res["err"] = "no palette m"; br.close(); return res
        # 拖到录屏里那个位置 (919,361)
        pg.mouse.move(m["cx"], m["cy"]); pg.wait_for_timeout(50)
        pg.mouse.down(); pg.wait_for_timeout(40)
        for k in range(1, 9):
            pg.mouse.move(m["cx"] + (919 - m["cx"]) * k / 8.0, m["cy"] + (361 - m["cy"]) * k / 8.0)
            pg.wait_for_timeout(25)
        pg.mouse.up(); pg.wait_for_timeout(300)
        cs = [c for c in pg.evaluate(JS_ELEM_AT, [".char"]) if not c["inPanel"]]
        if not cs:
            res["err"] = "no canvas char"; br.close(); return res
        t = cs[0]
        pg.mouse.move(t["cx"], t["cy"]); pg.wait_for_timeout(60)
        pg.mouse.down(button="right"); pg.wait_for_timeout(50); pg.mouse.up(button="right")
        pg.wait_for_timeout(350)
        items = pg.evaluate(JS_ELEM_AT, [".menu-item"])
        pitem = None
        for it in items:
            if it["txt"] == "参数":
                pitem = it; break
        if pitem:
            pg.mouse.move(pitem["cx"], pitem["cy"]); pg.wait_for_timeout(50)
            pg.mouse.down(); pg.wait_for_timeout(50); pg.mouse.up(); pg.wait_for_timeout(320)
        res["bodyPos"] = [t["cx"], t["cy"]]
        res["pval"] = pg.evaluate(JS_ELEM_AT, [".pval"])
        res["tsw"] = pg.evaluate(JS_ELEM_AT, [".tsw"])
        res["pclose"] = pg.evaluate(JS_ELEM_AT, ["#pclose"])
        res["tdd"] = pg.evaluate(JS_ELEM_AT, [".tdd"])
        res["tpane"] = pg.evaluate(JS_ELEM_AT, [".tpane"])
        res["ptrail"] = pg.evaluate(JS_ELEM_AT, ["#ptrail"])
        res["errs"] = errs[:3]
        br.close()
    return res


def main():
    tgt = sys.argv[1] if len(sys.argv) > 1 else None
    cands = []
    if tgt:
        cands.append((os.path.join(HERE, tgt), "explicit"))
    else:
        cands = [
            (os.path.join(HERE, "backups/index_20261007_R133e_pre-splitreset.html"), "R133e(终)"),
            (os.path.join(HERE, "backups/index_20261007_R133f_post-panesync.html"), "R133f(终)=R133g_pre"),
            (os.path.join(HERE, "backups/index_20261007_R133g_post.html"), "R133g(终)"),
            (os.path.join(HERE, "index.html"), "index.html(当前)"),
        ]
    print("录屏基准： pval=(1020.5,454)  tsw=(947,620.5)  pclose=(1021,440)  [对象在 (919,360.5)]")
    for p, lab in cands:
        if not os.path.exists(p):
            print("%-26s 缺文件" % lab); continue
        r = one(p, lab)
        print("=" * 74)
        print("%s  (%s)" % (lab, r["path"]))
        print("  ver/feature: %s" % json.dumps(r.get("ver"), ensure_ascii=False))
        print("  对象落点: %s" % r.get("bodyPos"))
        print("  pval  : %s" % json.dumps(r.get("pval"), ensure_ascii=False))
        print("  tsw   : %s" % json.dumps(r.get("tsw"), ensure_ascii=False))
        print("  pclose: %s" % json.dumps(r.get("pclose"), ensure_ascii=False))
        print("  tdd   : %s" % json.dumps(r.get("tdd"), ensure_ascii=False))
        print("  tpane : %s" % json.dumps(r.get("tpane"), ensure_ascii=False))
        print("  errs  : %s" % r.get("errs"))
    print("DONE")


main()
