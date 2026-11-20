# -*- coding: utf-8 -*-
"""_probe_r143z29_fixlayers.py —— Bug 修复列表分两层 + 各自排序。

用户 2026-11-20：「再把下面的列表进行一个分层，上面展示修复了的 bug，按照修复时间排序，
最新的在最上面，下面展示还未修复的 bug，按照提交时间排序，最新提交的在最上面」。

判据：
  L1 所有「已修复」行都排在所有「未修复」行之前（分层成立）
  L2 已修复组按修复时刻（BUGFIX_LIST[i][4]）**降序**（最新在上）；并列时按编号降序
  L3 未修复组按编号（= 提交毫秒时间戳）**降序**（最新提交在上）
  L4 两个分组标题行存在，且条数与实际分组一致
  L5 负对照：两组条数之和 == BUGFIX_LIST 总条数（没有行被漏渲染/重复渲染）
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
  var out=[], seps=[];
  rows.forEach(function(tr){
    if(tr.classList.contains('fxsep')){
      seps.push(tr.textContent.trim());
      out.push({sep:true});
      return;
    }
    var tds=tr.querySelectorAll('td');
    if(tds.length<5)return;
    out.push({id:tds[0].textContent.trim(), st:tds[3].textContent.trim()});
  });
  /* 从 BUGFIX_LIST 取每条的真实排序键 */
  var fx={}, keys={};
  for(var i=0;i<BUGFIX_LIST.length;i++){
    var r=BUGFIX_LIST[i]; if(!r)continue;
    fx[r[0]]=r[4]||0;
  }
  var fixedSeq=[], otherSeq=[], seenSep=0, bad=[];
  out.forEach(function(o){
    if(o.sep){ seenSep++; return; }
    if(!o.st)return;
    /* ★组标题行在该组**前面** ⇒ 已修复行只有在遇到**第二个**分隔行之后才算越界。 */
    if(o.st==='已修复'){ if(seenSep>=2)bad.push(o.id); fixedSeq.push(o); }
    else otherSeq.push(o);
  });
  function chkDesc(arr, keyFn){
    for(var i=1;i<arr.length;i++){
      var a=keyFn(arr[i-1]), b=keyFn(arr[i]);
      if(a<b) return false;
    }
    return true;
  }
  return {
    seps:seps,
    nFixed:fixedSeq.length, nOther:otherSeq.length,
    nList:BUGFIX_LIST.length,
    fixedDesc: chkDesc(fixedSeq, function(o){ return [fx[o.id]||0, o.id]; }),
    otherDesc: chkDesc(otherSeq, function(o){ return [o.id]; }),
    fixedAfterSep: bad.slice(0,5),
    firstFixed: fixedSeq.length?fixedSeq[0].id:null,
    firstOther: otherSeq.length?otherSeq[0].id:null,
    firstFixedKey: fixedSeq.length?fx[fixedSeq[0].id]:null,
    firstOtherId: otherSeq.length?otherSeq[0].id:null
  };
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1400,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(700)
    r=pg.evaluate(S); br.close()

if "err" in r:
    chk("L0 夹具就位", False, r["err"])
else:
    print("  分组标题: %s" % r["seps"])
    print("  已修复 %d 条（首条 %s, fixAt=%s）｜ 未修复 %d 条（首条 %s）｜ 表内总 %d"
          % (r["nFixed"], r["firstFixed"], r["firstFixedKey"], r["nOther"], r["firstOther"], r["nList"]))
    chk("L1 分层成立：已修复行全在未修复行之前",
        not r["fixedAfterSep"], "越界=%s" % r["fixedAfterSep"])
    chk("L2 已修复组按修复时刻降序（最新在上）", r["fixedDesc"], "desc=%s" % r["fixedDesc"])
    chk("L3 未修复组按提交时间（编号）降序（最新在上）", r["otherDesc"], "desc=%s" % r["otherDesc"])
    chk("L4 两个分组标题行存在且条数一致",
        len(r["seps"]) == 2
        and ("已修复 %d 条" % r["nFixed"]) in r["seps"][0]
        and ("未修复 %d 条" % r["nOther"]) in r["seps"][1],
        str(r["seps"]))
    chk("L5 负对照：两组之和 == 表内总条数（无漏渲染/重复）",
        r["nFixed"] + r["nOther"] == r["nList"],
        "%d + %d == %d" % (r["nFixed"], r["nOther"], r["nList"]))
chk("L6 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z29: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z29_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)