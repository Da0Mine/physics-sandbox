# -*- coding: utf-8 -*-
"""_diag_r133f_panesync_ab.py —— 证明 U20 这条**新判据有牙**（同夹具 A/B，一次只差一处改动）。

背景：`_verify_r133_trail_ui.py` 的 U20 是为「面板展开块首次/重新展开要显示该物体自己的设置」
新立的判据（真缺陷漏网后补的，见该文件头「尺子**新增**记录」）。按 L044，判据变绿之后必须
**自证判别力** —— 否则可能是一条「改前也绿」的假尺子。

做法（照 `_diag_r133f_smooth_ab.py` 的家规）：
  ① 真产品：直接跑 U20 的夹具 + 读值 ⇒ 期望全绿；
  ② 变异体：把**同一处根因**回退（`syncTrailPane` 从**文档**按 id 找，而不是用传进来的 pane），
     其余一字不动 ⇒ 期望在「文案 / 数字框 / 颜色 / 线型」上判红；
  ③ 两边点数、夹具前提都相同（同一段夹具代码）。

★锚点必须**唯一**（`assert count == 1`），否则说明变异体与产品不是同一基线，直接报错不猜。
★只读真 index.html，只写 `_tmp_*` 变异体，跑完删掉。`_diag_*` 只报 DONE。
"""
import io
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.join(HERE, "index.html")
MUT = os.path.join(HERE, "_tmp_mut_r133f_panesync.html")

ANCHOR = ("  var pane=paneArg||DD.getElementById('tpane');\n"
          "  if(!pane||!pane.classList.contains('on'))return;\n"
          "  var eff=trailCfgOf(trailTgtOf());\n"
          "  var q=function(id){return pane.querySelector('#'+id);};")
REPL = ("  var pane=DD.getElementById('tpane');\n"
        "  if(!pane||!pane.classList.contains('on'))return;\n"
        "  var eff=trailCfgOf(trailTgtOf());\n"
        "  var q=function(id){return DD.getElementById(id);};")

FIXTURE = """()=>{
  if(typeof closeParams==='function')closeParams();
  if(typeof clearAll==='function')clearAll();
  var o=shapeOutline('rect',430,240,150,150);
  var A=mkBoundary(o.pts,{shape:o.shape});
  A.trailOn=1;
  A.trailCfg={color:'#ff8800',dash:true,life:3.5,fade:false};   /* 四件全偏离创建默认值 */
  window.__U=A; openParams(A); return true;}"""

READ = """()=>{
  var pane=document.getElementById('tpane');
  var g=function(id){return document.getElementById(id);};
  var val=function(id){var e=g(id);return e?e.value:null;};
  var act=function(id){var e=g(id);return !!(e&&e.classList.contains('act'));};
  var leaf=[];
  if(pane){var all=pane.querySelectorAll('*');
    for(var i=0;i<all.length;i++){var e=all[i];
      if(e.tagName==='BUTTON'||e.tagName==='INPUT')continue;
      if(e.children.length)continue;
      var t=(e.textContent||'').trim(); if(t)leaf.push(t);}}
  var ft=g('tfade');
  return {paneOn:pane?pane.classList.contains('on'):null,
          fadeTxt:ft?(ft.textContent||''):null,
          life:val('tlifen'), slider:val('tlife'), color:val('tcolor'),
          dashAct:act('tlineDash'), solidAct:act('tlineSolid'),
          leaf:leaf, eff:trailCfgOf(window.__U)};}"""


def make_mutant():
    t = io.open(REAL, encoding="utf-8").read()
    n = t.count(ANCHOR)
    assert n == 1, "锚点出现 %d 次（期望 1）—— 与产品不是同一基线" % n
    t2 = t.replace(ANCHOR, REPL)
    assert t2 != t
    io.open(MUT, "w", encoding="utf-8", newline="\n").write(t2)
    return len(t) - len(t2)


def run(pg, url):
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url)
    pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
    pg.wait_for_timeout(700)
    pg.evaluate("""()=>{ if(typeof setUIMode==='function')setUIMode('desktop');
      if(typeof applyUIModeClasses==='function')applyUIModeClasses(); return true;}""")
    pg.wait_for_timeout(300)
    pg.evaluate(FIXTURE)
    pg.wait_for_timeout(900)
    pg.locator("#ptrail [data-trailappear]").click(timeout=8000)
    pg.wait_for_timeout(380)
    r = pg.evaluate(READ)
    r["_err"] = errs
    return r


def checks(r):
    """逐条列出 U20 的分项判定，方便看**具体哪一分项**被变异体打红。"""
    e = r["eff"]
    want_fade = "逐渐变淡消失" if e["fade"] else "一直保持不消失"
    out = {
        "①是否消失文案非空且正确": (r["fadeTxt"] not in (None, "")) and r["fadeTxt"] == want_fade,
        "②数字框=该物体 life": abs(float(r["life"]) - e["life"]) < 1e-6,
        "③滑块=min(8,life)": abs(float(r["slider"]) - min(8, e["life"])) < 1e-6,
        "④颜色=该物体 color": (r["color"] or "").lower() == e["color"].lower(),
        "⑤线型选中态=该物体 dash": r["dashAct"] == bool(e["dash"]) and r["solidAct"] == (not e["dash"]),
        "⑥无整句说明文案(L051)": len(r["leaf"]) > 0 and all(len(x) <= 4 for x in r["leaf"]),
    }
    return out


def fmt(r):
    return ("展开=%s ｜ 文案=%r ｜ 数字框=%s 滑块=%s 颜色=%s ｜ 虚/实选中=%s/%s ｜ 叶子文本=%s"
            " ｜ 生效值=%s"
            % (r["paneOn"], r["fadeTxt"], r["life"], r["slider"], r["color"],
               r["dashAct"], r["solidAct"], r["leaf"], r["eff"]))


def main():
    d = make_mutant()
    print("变异体已生成：_tmp_mut_r133f_panesync.html（%d 字符差）" % d)
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            res = {}
            for tag, path in (("real", REAL), ("mut", MUT)):
                pg = b.new_page(viewport={"width": 1280, "height": 860})
                r = run(pg, "file:///" + path.replace("\\", "/"))
                res[tag] = (r, checks(r))
                print("\n[%s] %s" % (tag, fmt(r)))
                for k, v in res[tag][1].items():
                    print("      %s %s" % ("✅" if v else "❌", k))
                print("      PAGEERRORS: %s" % (r["_err"] if r["_err"] else "无"))
                pg.close()
            b.close()

        real_all = all(res["real"][1].values()) and not res["real"][0]["_err"]
        mut_red = [k for k, v in res["mut"][1].items() if not v]
        # ★判别力成立 = 真产品全绿 ∧ 变异体**至少一处**判红 ∧ 变异体没崩
        has_teeth = real_all and bool(mut_red) and not res["mut"][0]["_err"]
        print()
        print("真产品全绿: %s" % real_all)
        print("变异体红项: %s" % (mut_red if mut_red else "[] （**判据无牙**）"))
        print("判别力成立: %s" % has_teeth)
        print("DIAG_R133F_PANESYNC_AB_DONE")
    finally:
        try:
            os.remove(MUT)
        except Exception:
            pass


try:
    main()
except Exception as ex:
    print("DIAG_R133F_PANESYNC_AB_ERROR:", type(ex).__name__, ex)
