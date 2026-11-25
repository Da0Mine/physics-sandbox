# -*- coding: utf-8 -*-
"""_probe_r143z30_suggbox.py —— 「建议」板块。

用户 2026-11-25：「在 bug 记录上再增加一个板块，叫做建议，也是一标题一按钮，点击按钮后弹出输入框，
里面可以输入文字和提交图片，提交后也是到那个 bug 回收站里去，不过有建议的标签，就不用渲染了」。

判据：
  G1 设置面板里有「建议」标签 + 按钮（同一 .srow）
  G2 点按钮打开弹窗（mask/box 都有 .on），有关闭键
  G3 弹窗里有文本框 / 上传图片 / 提交 三件
  G4 提交体格式：desc 带「【建议】」前缀、tag='suggestion'、rec 是**空帧**（不产视频）
  G5 空内容时不发请求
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

S = r"""()=>{
  var out={};
  var btn=document.getElementById('suggbtn');
  var slab=null, row=btn?btn.parentNode:null;
  if(row){ var ss=row.querySelectorAll('.slab'); if(ss.length)slab=ss[0].textContent.trim(); }
  out.g1={hasBtn:!!btn, slab:slab, sameRow:!!(btn&&slab)};
  if(!btn)return out;
  /* 拦截 fetch，记录 body，不真的发出去 */
  var sent=null;
  var of=window.fetch;
  window.fetch=function(u,o){ sent={url:String(u), body:(o&&o.body)||''}; return Promise.resolve({ok:true,json:function(){return Promise.resolve({ok:true,id:'TEST'});}}); };
  btn.click();
  var mask=document.getElementById('suggmask'), box=document.getElementById('suggbox');
  out.g2={open:!!(mask&&mask.classList.contains('on'))&&!!(box&&box.classList.contains('on')),
          hasClose:!!document.getElementById('suggclose')};
  out.g3={ta:!!document.getElementById('suggdesc'),
          up:!!document.getElementById('suggshotup'),
          sb:!!document.getElementById('suggsubmit')};
  /* 空内容：不该发请求 */
  document.getElementById('suggdesc').value='';
  document.getElementById('suggsubmit').click();
  out.emptyNoSend = (sent===null);
  /* 有文字：发一次，检查 body */
  document.getElementById('suggdesc').value='加一个暂停按钮';
  document.getElementById('suggsubmit').click();
  out.g4={sent:!!sent};
  if(sent){
    try{
      var j=JSON.parse(sent.body);
      out.g4.desc=j.desc; out.g4.tag=j.tag;
      out.g4.recFrames=(j.rec&&j.rec.frames)?j.rec.frames.length:-1;
      out.g4.hasShots=!!j.shots;
    }catch(e){ out.g4.parseErr=String(e); }
  }
  window.fetch=of;
  return out;
}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(); pg=br.new_page(viewport={"width":1400,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(TARGET.as_uri()); pg.wait_for_timeout(700)
    r=pg.evaluate(S); br.close()

print("  g1=%s" % (r.get("g1"),))
print("  g2=%s g3=%s" % (r.get("g2"), r.get("g3")))
print("  g4=%s" % (r.get("g4"),))
chk("G1 设置面板有「建议」标签 + 按钮，且同一 .srow",
    (r.get("g1") or {}).get("slab") == "建议" and (r.get("g1") or {}).get("sameRow"),
    str(r.get("g1")))
chk("G2 点按钮打开弹窗（mask+box 都有 on），有关闭键",
    (r.get("g2") or {}).get("open") and (r.get("g2") or {}).get("hasClose"), str(r.get("g2")))
chk("G3 弹窗含 文本框 / 上传图片 / 提交",
    all((r.get("g3") or {}).get(k) for k in ("ta","up","sb")), str(r.get("g3")))
g4 = r.get("g4") or {}
chk("G4 提交体：desc 带【建议】前缀 + tag=suggestion + rec 空帧",
    (g4.get("desc") or "").startswith("【建议】") and g4.get("tag") == "suggestion"
    and g4.get("recFrames") == 0,
    "desc=%s tag=%s frames=%s" % ((g4.get("desc") or "")[:24], g4.get("tag"), g4.get("recFrames")))
chk("G5 空内容时不发请求", r.get("emptyNoSend") is True, "sent=%s" % (not r.get("emptyNoSend")))
chk("G6 无 JS 异常", not errs, "无" if not errs else errs[:2])

print("================================\nR143Z30: pass=%d fail=%d" % (OK, len(FAILED)))
print("R143Z30_ALL_OK:", not FAILED)
sys.exit(0 if not FAILED else 1)