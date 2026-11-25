# -*- coding: utf-8 -*-
"""_probe_r143z29_fixlayers.py —— Bug 修复列表分三层 + 各自排序。

用户 2026-11-25：「再把下面的列表进行一个分层，上面展示修复了的 bug，按照修复时间排序，最新的在最上面，
下面展示还未修复的 bug，按照提交时间排序，最新提交的在最上面」
后又：「待提交的记录新建一个板块，就放到已修复板块下面」。

判据：
  L1 三层顺序：已修复 → 待提交 → 未修复（待修复+未判定）
  L2 已修复组按修复时刻（BUGFIX_LIST[i][4]）降序（并列按编号降序）
  L3 待提交组按编号（提交毫秒时间戳）降序
  L4 未修复组按编号降序
  L5 三个分组标题存在且条数一致
  L6 负对照：三层之和 == BUGFIX_LIST 总条数（无漏渲染/重复）
"""
import pathlib, sys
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
  var tb=document.getElementById('fixrows');
  if(!tb)return {err:'#fixrows 缺失'};
  var rows=Array.prototype.slice.call(tb.querySelectorAll('tr'));
  var seq=[], seps=[];
  rows.forEach(function(tr){
    if(tr.classList.contains('fxsep')){ seps.push(tr.textContent.trim()); seq.push({sep:true}); return; }
    var tds=tr.querySelectorAll('td'); if(tds.length<5)return;
    seq.push({id:tds[0].textContent.trim(), st:tds[3].textContent.trim()});
  });
  var fx={};
  for(var i=0;i<BUGFIX_LIST.length;i++){var r=BUGFIX_LIST[i]; if(r)fx[r[0]]=r[4]||0;}
  var groups={fixed:[],pending:[],other:[]}, seen=0, bad=[];
  seq.forEach(function(o){
    if(o.sep){ seen++; return; }
    if(!o.st)return;
    if(o.st==='已修复'){ if(seen!==1)bad.push(o.id); groups.fixed.push(o); }
    else if(o.st==='待提交'){ if(seen!==2)bad.push(o.id); groups.pending.push(o); }
    else { if(seen!==3)bad.push(o.id); groups.other.push(o); }
  });
  function desc(arr,key){ for(var i=1;i<arr.length;i++){ if(key(arr[i-1])<key(arr[i]))return false; } return true; }
  return {seps:seps, n:{fixed:groups.fixed.length,pending:groups.pending.length,other:groups.other.length},
          nList:BUGFIX_LIST.length, bad:bad.slice(0,5),
          fixedDesc: desc(groups.fixed, function(o){return [fx[o.id]||0,o.id];}),
          pendDesc: desc(groups.pending, function(o){return [o.id];}),
          otherDesc: desc(groups.other, function(o){return [o.id];}),
          firstFixed: groups.fixed.length?groups.fixed[0].id:null,
          firstPend: groups.pending.length?groups.pending[0].id:null};
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1400,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(700)
    r=pg.evaluate(S); br.close()

if "err" in r:
    chk("L0 夹具就位", False, r["err"])
else:
    n=r["n"]
    print("  分组标题: %s" % r["seps"])
    print("  已修复 %d / 待提交 %d / 未修复 %d ｜ 表内总 %d" % (n["fixed"], n["pending"], n["other"], r["nList"]))
    chk("L1 三层顺序：已修复 → 待提交 → 未修复", not r["bad"], "错层=%s" % r["bad"])
    chk("L2 已修复组按修复时刻降序", r["fixedDesc"], "首条 %s" % r["firstFixed"])
    chk("L3 待提交组按提交时间降序", r["pendDesc"], "首条 %s" % r["firstPend"])
    chk("L4 未修复组按提交时间降序", r["otherDesc"])
    chk("L5 三个分组标题存在且条数一致",
        len(r["seps"]) == 3
        and ("已修复 %d 条" % n["fixed"]) in r["seps"][0]
        and ("待提交 %d 条" % n["pending"]) in r["seps"][1]
        and ("未修复 %d 条" % n["other"]) in r["seps"][2], str(r["seps"]))
    chk("L6 负对照：三层之和 == 总条数", n["fixed"]+n["pending"]+n["other"] == r["nList"],
        "%d+%d+%d == %d" % (n["fixed"], n["pending"], n["other"], r["nList"]))
chk("L7 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z29: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z29_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)