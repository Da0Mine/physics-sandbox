# -*- coding: utf-8 -*-
"""R137C 负对照 / 双版本标定（L071）：同一把尺子并排量 **新版** 与 **改前备份**。

为什么需要它：`_diag_r137c_recmode.py` 全绿只说明「新版对」，**不**说明这些判据
能区分新旧 —— 万一某条判据在旧版上也成立，它就是空转的尺子。这里把「新版专属事实」
逐条拉出来，并排跑两臂：

    臂 A = index.html                              （期望 8/8 全 True）
    臂 B = backups/index_20261008_R137C_pre-recmode.html（期望 8/8 全 False）

判据（每条都是**新版才可能有**的绝对事实）：
  N1 弹框里有 `#bugshotup`（「上传截图」）
  N2 弹框里有 `#bugshotgrab`（★R137D 起＝**纯剪刀图标**、按钮文字已去掉）
  N3 全局有 `bugShotCompose()`（画布合成函数）
  N4 页面里有 `#bugshots` 预览容器
  N5 待提交态 `#recbtn` 文案 == "继续提交"（旧版 = "导出记录"）
  N6 待提交态 `#recnew` 文案 == "重新录制"（旧版 = "清空并重录"）
  N7 `REC` 有 `submitted` / `downloaded` 两个状态位（旧版没有这两个字段）
  N8 提交体里带 `"shots"` 数组（旧版只有 desc + rec）

输出 `_negctl_r137c_recmode.out`。通过条件：臂 A 全 True **且** 臂 B 全 False。
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
NEW = os.path.join(HERE, "index.html")
OLD = os.path.join(HERE, "backups", "index_20261008_R137C_pre-recmode.html")

MOCK_FETCH = """
window.__REQ__=[];
window.fetch=function(u,o){
  try{ window.__REQ__.push({url:String(u),body:(o&&o.body)?String(o.body):''}); }catch(e){}
  return Promise.resolve({ok:true,status:200,
    json:function(){return Promise.resolve({ok:true,id:'NEG-0001'});}});
};
"""

PROBE = """()=>{
  var out={};
  out.N1=!!document.getElementById('bugshotup');
  out.N2=!!document.getElementById('bugshotgrab');
  out.N3=(typeof bugShotCompose==='function');
  out.N4=!!document.getElementById('bugshots');
  /* 摆出「待提交」末态：不录制、已录好一段 ⇒ 看两颗按钮各写什么。 */
  try{ REC.on=false;REC.ready=true;recUI(); }catch(e){}
  var rb=document.getElementById('recbtn'),rn=document.getElementById('recnew');
  out.N5=rb?((rb.textContent||'')==='继续提交'):false;
  out.N6=rn?((rn.textContent||'')==='重新录制'):false;
  var R=(typeof REC!=='undefined')?REC:null;
  out.N7=!!(R&&('submitted' in R)&&('downloaded' in R));
  out._raw={recbtn:rb?(rb.textContent||''):null,
            recnew:rn?(rn.textContent||''):null,
            recnewHidden:rn?rn.hidden:null};
  return out;
}"""

REQBODY = """()=>{
  var a=window.__REQ__||[];
  for(var i=0;i<a.length;i++){
    var b=String((a[i]&&a[i].body)||'');
    if(b.indexOf('"rec"')>=0)return {shots:b.indexOf('"shots"')>=0,len:b.length};
  }
  return {shots:false,len:0,err:'no submit captured'};
}"""

KEYS = ["N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8"]


def arm(pw, path, submit):
    """跑一臂，返回 {N1..N8: bool} + 原始文案（便于读差异）。"""
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto("file:///" + os.path.abspath(path).replace("\\", "/"))
    pg.wait_for_function("typeof recStart === 'function'", timeout=30000)
    pg.evaluate(MOCK_FETCH)
    pg.wait_for_timeout(400)
    pg.evaluate("""()=>{ var tg=document.getElementById('panelToggle');
      if(document.body.classList.contains('touch-panel-folded')&&tg)tg.click(); }""")
    pg.wait_for_timeout(400)
    pg.evaluate("()=>{ if(typeof openSettings==='function')openSettings(); }")
    pg.wait_for_timeout(300)
    out = dict(pg.evaluate(PROBE))
    raw = out.pop("_raw", {})
    out["N8"] = False
    if submit:
        # 造一段最短记录 → 开弹框 → 填字 → 提交 → 看请求体里有没有 shots
        try:
            pg.evaluate("()=>{ recStart(); }")
            pg.wait_for_timeout(500)
            pg.evaluate("""()=>{ recStop();
              if(document.body.classList.contains('touch-panel-folded')){
                var tg=document.getElementById('panelToggle');if(tg)tg.click();} }""")
            pg.wait_for_timeout(300)
            pg.evaluate("()=>{ openBugDlg(); }")
            pg.wait_for_timeout(300)
            # ★夹具：先真的合成一张截图塞进去 —— 否则 `shots` 为空数组（新版的代码会
            #   直接不吐 `,"shots":[...]` 字段），N8 就变成在量「没截图时的形状」。
            #   旧版没有这两个函数 ⇒ 抛异常被吞掉 ⇒ 依旧是在量旧版真实行为。
            pg.evaluate("""()=>{ try{ var s=bugShotCompose(); if(s)bugShotAdd(s,''); }catch(e){} }""")
            pg.wait_for_timeout(300)
            pg.fill("#bugdesc", "负对照：检查提交体结构")
            pg.click("#bugsubmit", force=True)
            pg.wait_for_timeout(800)
            out["N8"] = bool(pg.evaluate(REQBODY).get("shots"))
        except Exception as e:            # 探针绝不许抛（打断产品）
            out["N8"] = False
            raw["submitErr"] = str(e)[:120]
    b.close()
    return out, raw


def main():
    with sync_playwright() as pw:
        a, ra = arm(pw, NEW, True)
        b, rb = arm(pw, OLD, True)

    print("=== R137C 双版本标定 ===")
    print("%-4s %-34s %-8s %-8s" % ("#", "判据", "新版", "改前备份"))
    names = {
        "N1": "有「上传截图」#bugshotup",
        "N2": "有剪刀图标 #bugshotgrab（R137D 起无文字）",
        "N3": "有 bugShotCompose()",
        "N4": "有 #bugshots 预览容器",
        "N5": "待提交态 recbtn=「继续提交」",
        "N6": "待提交态 recnew=「重新录制」",
        "N7": "REC 有 submitted/downloaded",
        "N8": "提交体含 shots 数组",
    }
    for k in KEYS:
        print("%-4s %-34s %-8s %-8s" % (k, names[k], a.get(k), b.get(k)))
    print("\n新版原始文案: %s" % json.dumps(ra, ensure_ascii=False))
    print("旧版原始文案: %s" % json.dumps(rb, ensure_ascii=False))

    okA = all(a.get(k) is True for k in KEYS)
    okB = all(b.get(k) is False for k in KEYS)
    print("\n臂A 全 True = %s ; 臂B 全 False = %s" % (okA, okB))
    print("R137C_NEGCTL_ALL_OK: %s" % (okA and okB))
    for k in KEYS:
        if a.get(k) is not True:
            print("  FAIL 新版缺 %s (%s)" % (k, names[k]))
        if b.get(k) is not False:
            print("  FAIL 改前备份竟然也满足 %s (%s) ⇒ 该判据无区分力" % (k, names[k]))
    sys.exit(0 if (okA and okB) else 1)


main()
