# -*- coding: utf-8 -*-
"""_probe_r143z28_fixprogress.py —— Bug 修复列表顶部进度条。

用户 2026-11-20：「在 bug 修复列表里面的界面的上面加一个进度条，显示总条数和已修复数的进度条」。

判据：
  P1 进度条元素存在（#fixprogfill / #fixprogtxt）且在标题行之后、表格之前
  P2 打开列表后文字里的两个数字 == BUGFIX_LIST 里真实统计（已修复数 / 总数）
  P3 填充宽度 == 已修复/总数 的百分比（±0.2%）
  P4 负对照：临时把一条「待修复」改成「已修复」后重算，两个数字都 +1 —— 证明是动态算的、不是写死
"""
import pathlib, sys, re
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

S = r"""()=>{
  if(typeof openBugFixList!=='function')return {err:'openBugFixList 缺失'};
  openBugFixList();
  var fill=document.getElementById('fixprogfill'), txt=document.getElementById('fixprogtxt');
  if(!fill||!txt)return {err:'进度条元素缺失'};
  function stats(){
    var tot=0,fix=0;
    for(var i=0;i<BUGFIX_LIST.length;i++){
      if(!BUGFIX_LIST[i])continue;
      tot++;
      /* ★2026-11-25：分子 = 已修复 + 待提交（用户：「待提交的也算已修复的」） */
      if(BUGFIX_LIST[i][2]==='已修复'||BUGFIX_LIST[i][2]==='待提交')fix++;
    }
    return {tot:tot, fix:fix};
  }
  function snap(){
    var st=stats();
    var m=/已修复\s*(\d+)\s*\/\s*(\d+)/.exec(txt.textContent||'');
    return {truth:st, txt:txt.textContent,
            shownFix:m?+m[1]:null, shownTot:m?+m[2]:null,
            width:parseFloat(fill.style.width)||0};
  }
  var a=snap();
  /* 负对照：临时改一条状态再重算 */
  var changed=null;
  for(var i=0;i<BUGFIX_LIST.length;i++){
    if(BUGFIX_LIST[i]&&BUGFIX_LIST[i][2]==='待修复'){ changed=i; break; }
  }
  var saved=null;
  if(changed!=null){ saved=BUGFIX_LIST[changed][2]; BUGFIX_LIST[changed][2]='已修复'; }
  renderBugFixList();
  var b=snap();
  if(changed!=null)BUGFIX_LIST[changed][2]=saved;
  renderBugFixList();
  /* 位置：标题行之后、表格之前 */
  var box=document.getElementById('fixbox');
  var prog=box?box.querySelector('.fixprog'):null;
  var order=null;
  if(box&&prog){
    var kids=Array.prototype.slice.call(box.children);
    order={progIdx:kids.indexOf(prog),
           headIdx:kids.findIndex(function(e){return e.classList&&e.classList.contains('fmhead');}),
           wrapIdx:kids.findIndex(function(e){return e.classList&&e.classList.contains('fixtabwrap');})};
  }
  return {a:a, b:b, changed:changed, order:order};
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1400,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(700)
    r=pg.evaluate(S); br.close()

if "err" in r:
    chk("P0 夹具就位", False, r["err"])
else:
    a=r["a"]; b=r["b"]; o=r["order"] or {}
    print("  首次: 文字=%r ｜ 宽度=%.2f%% ｜ 真值=%s" % (a["txt"], a["width"], a["truth"]))
    print("  改一条后: 文字=%r ｜ 宽度=%.2f%% ｜ 真值=%s" % (b["txt"], b["width"], b["truth"]))
    chk("P1 进度条在标题行之后、表格之前",
        o.get("headIdx",9) < o.get("progIdx",-1) < o.get("wrapIdx",-1),
        "head=%s prog=%s wrap=%s" % (o.get("headIdx"), o.get("progIdx"), o.get("wrapIdx")))
    chk("P2 显示的两个数字 == 真实统计（已修复 / 总数）",
        a["shownFix"] == a["truth"]["fix"] and a["shownTot"] == a["truth"]["tot"],
        "显示 %s/%s ｜ 真实 %s/%s" % (a["shownFix"], a["shownTot"], a["truth"]["fix"], a["truth"]["tot"]))
    exp = a["truth"]["fix"]/a["truth"]["tot"]*100 if a["truth"]["tot"] else 0
    chk("P3 填充宽度 == 已修复/总数 百分比",
        abs(a["width"]-exp) < 0.21, "宽度 %.2f%% ｜ 期望 %.2f%%" % (a["width"], exp))
    chk("P4 **负对照**：改一条「待修复」→「已修复」后，两个数字都 +1（动态算，不是写死）",
        b["truth"]["fix"] == a["truth"]["fix"]+1 and b["truth"]["tot"] == a["truth"]["tot"]
        and b["shownFix"] == a["shownFix"]+1,
        "fix %s→%s ｜ 总数 %s→%s" % (a["truth"]["fix"], b["truth"]["fix"], a["truth"]["tot"], b["truth"]["tot"]))
chk("P5 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z28: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z28_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)