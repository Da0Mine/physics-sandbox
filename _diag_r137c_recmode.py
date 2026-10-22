# -*- coding: utf-8 -*-
"""R137C 验收：①「Bug 记录」两颗按钮改为「继续提交 / 重新录制」并**状态驱动显隐**；
② 提交框里新增「上传截图 / 截图」两颗按钮 + 缩略图预览与增删；③ 提交体带 `shots`。

判据（全部量末态 + 绝对量）：
  C1 空闲        ⇒ #recbtn 文案「开始记录」、#recnew 隐藏
  C2 录制中      ⇒ #recbtn 文案以「停止并导出（」开头、#recnew 隐藏
  C3 停止后      ⇒ #recbtn「继续提交」、#recnew 可见且文案「重新录制」
  C4 点「继续提交」⇒ #bugbox 打开，且**录制内容没被清**（frames 数不变）
  C5 关弹框后    ⇒ 文案仍是「继续提交」+「重新录制」（用户：「那个框关闭后…」）
  C6 点「重新录制」⇒ 开新一轮：REC.on=true / ready=false / 弹框关 / 文案回到「停止并导出（…」
  C7 下载过      ⇒ 只留一颗「开始记录」、#recnew 隐藏（用户：「点击提交了或者下载了文件就…」）
  C8 提交成功    ⇒ 同上（submitted）
  C9 提交成功后点「开始记录」⇒ 开新一轮且 submitted 复位
  S1 弹框里有 #bugshotup/#bugshotgrab：前者是文字「上传截图」，
     ★后者的文字已被 R137D 用户要求**去掉**（改纯剪刀图标 ⇒ 钉「无文字 + 有 svg + title 非空」）
  S2 点那颗剪刀图标 ⇒ 弹框先关后开；缩略图 +1；BUG_SHOTS 长度 = 1
  S3 ★合成图**真的有内容**（非背景像素占比 > 0.5%），且是 jpeg dataURL
  S4 点缩略图 ✕ ⇒ 删除；BUG_SHOTS 长度 = 0
  S5 上传一张 PNG（set_input_files）⇒ 缩略图 +1，且被转成 jpeg 并被限长边
  S6 上限 4 张（第 5 张被拒）
  S7 提交体含 shots 数组（拦截 fetch 读 body）
  S8 全程无 pageerror
输出：_diag_r137c_recmode.out + _shot_r137c/cmp_*.jpg（肉眼看合成结果）
"""
import base64
import json
import os
import struct
import sys
import zlib

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
# ★双版本标定法（L071）：可传一个 HTML 路径当**负对照**（例如改前的 backups/*.html）。
#   同一把尺子跑旧版 ⇒ 必须报红，否则「绿」不说明任何问题。
_TGT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "index.html")
if not os.path.isabs(_TGT):
    _TGT = os.path.join(HERE, _TGT)
URL = "file:///" + os.path.abspath(_TGT).replace("\\", "/")
TAG = os.path.splitext(os.path.basename(_TGT))[0]
OUTD = os.path.join(HERE, "_shot_r137c")
os.makedirs(OUTD, exist_ok=True)

R = []
PFX = "" if TAG == "index" else (TAG[:14] + "_")


def chk(name, ok, detail=""):
    R.append((name, bool(ok), detail))
    print("%-6s %s   %s" % ("PASS" if ok else "FAIL", name, detail))


def mk_png(path, w=300, h=200, rgb=(200, 40, 40)):
    """手搓一张纯色 PNG（不依赖 Pillow）—— 用来测「上传截图」。"""
    raw = b""
    for _ in range(h):
        raw += b"\x00" + bytes(rgb) * w

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    open(path, "wb").write(png)
    return path


MOCK_FETCH = """
window.__REQ__=[];
window.fetch=function(u,o){
  try{ window.__REQ__.push({url:String(u),body:(o&&o.body)?String(o.body):'',
    st:String((new Error()).stack||'').split('\\n').slice(1,5).join(' | ')}); }catch(e){}
  return Promise.resolve({ok:true,status:200,
    json:function(){return Promise.resolve({ok:true,id:'TEST-0001'});}});
};
"""

INFO = """()=>{
  var R=(typeof REC!=='undefined')?REC:(window.REC||{});
  var ne=document.getElementById('recnew');
  var re=document.getElementById('recbtn');
  return {
  btn:re?(re.textContent||null):null,
  newExists:!!ne,
  newHidden:ne?ne.hidden:null,
  newText:ne?(ne.textContent||null):null,
  on:!!R.on, ready:!!R.ready,
  sub:!!R.submitted, dl:!!R.downloaded,
  nFrames:R.frames?R.frames.length:-1,
  dlgOn:!!(document.getElementById('bugbox')&&document.getElementById('bugbox').classList.contains('on')),
  shots:(typeof BUG_SHOTS!=='undefined')?BUG_SHOTS.length:-1,
  nthumbs:document.querySelectorAll('#bugshots .bshot').length,
  status:(document.getElementById('bugstatus')||{}).textContent||''
  };
}"""

SHOT_DUMP = """()=>{
  if(typeof BUG_SHOTS==='undefined'||!BUG_SHOTS.length)return null;
  var s=BUG_SHOTS[0];
  return new Promise(function(res){
    var img=new Image();
    img.onload=function(){
      var c=document.createElement('canvas');c.width=img.width;c.height=img.height;
      var g=c.getContext('2d');g.drawImage(img,0,0);
      var d=g.getImageData(0,0,c.width,c.height).data,diff=0;
      for(var i=0;i<d.length;i+=4){
        if(Math.abs(d[i]-244)>14||Math.abs(d[i+1]-241)>14||Math.abs(d[i+2]-234)>14)diff++;
      }
      res({w:img.width,h:img.height,kb:s.kb,head:String(s.d).slice(0,24),
           nonBg:diff,pct:+(100*diff/(c.width*c.height)).toFixed(2)});
    };
    img.onerror=function(){res({err:'img load fail'});};
    img.src=s.d;
  });
}"""

COMPOSE_ABS = """()=>{
  /* 合成一张并**立刻**统计尺寸/体积（不经过 BUG_SHOTS）。 */
  var s=bugShotCompose();
  if(!s)return {err:'compose null'};
  return {w:s.w,h:s.h,kb:s.kb,len:String(s.d).length};
}"""

# S7 专用：**在页面内**把拦截到的请求体统计成小对象再回传。
# 别把整个 body（几十~几百 KB）经 Playwright 序列化回传 —— 观测口径要在页内收敛。
# 逐条汇总（不假设只有一次调用；只挑真的带 `shots` 的那条当判据）。
REQINFO = """()=>{
  var a=window.__REQ__||[];
  var hooked=String(window.fetch||'').indexOf('__REQ__')>=0;
  var rows=[],hit=null;
  for(var i=0;i<a.length;i++){
    var b=String((a[i]&&a[i].body)||'');
    var r={i:i,url:String((a[i]&&a[i].url)||'').slice(0,80),len:b.length,
           shots:b.indexOf('"shots"')>=0,rec:b.indexOf('"rec"')>=0,
           desc:b.indexOf('"desc"')>=0,nShot:b.split('data:image/jpeg').length-1,
           st:String((a[i]&&a[i].st)||'').slice(0,220)};
    rows.push(r);
    if(r.shots&&!hit)hit=r;
  }
  return {n:a.length,hooked:hooked,rows:rows,hit:hit};
}"""


def main():
    up = mk_png(os.path.join(OUTD, "_upload_probe.png"))
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        ERR = []
        pg.on("pageerror", lambda e: ERR.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof recStart === 'function'", timeout=30000)
        pg.evaluate(MOCK_FETCH)
        pg.wait_for_timeout(600)

        # ★R136 起两版初始都把 `#panel` 收起（`body.touch-panel-folded`，面板在 y≈−269）
        #   ⇒ 面板里的 `.char` 全在屏幕外，合成截图会「只剩 canvas、没有字母」。这里按
        #   真实用户的做法点一次把手把它展开（借 `#panelToggle`），再做后面的量。
        pg.evaluate("""()=>{ var tg=document.getElementById('panelToggle');
                            if(document.body.classList.contains('touch-panel-folded')&&tg)tg.click(); }""")
        pg.wait_for_timeout(500)

        # 场上造点东西（W 体 + 公式体），这样合成图里应该同时有 canvas 内容与 DOM 字母
        pg.evaluate("""()=>{ try{ placeDevice('belt', W*0.35, H*0.30); }catch(e){}
                            try{ spawnWhole(WHOLE_PRESETS[0], W*0.55, H*0.55); }catch(e){}
                            try{ mkBoundary([{x:W*0.18,y:H*0.58},{x:W*0.30,y:H*0.58},
                                             {x:W*0.30,y:H*0.70},{x:W*0.18,y:H*0.70}]); }catch(e){} }""")
        pg.wait_for_timeout(400)
        pg.evaluate("()=>{ if(typeof openSettings==='function')openSettings(); }")
        pg.wait_for_timeout(300)

        # ---------- C1 空闲 ----------
        d = pg.evaluate(INFO)
        chk("C1 空闲 ⇒ #recbtn「开始记录」且 #recnew 隐藏",
            d["btn"] == "开始记录" and d["newExists"] is True and d["newHidden"] is True,
            json.dumps(d, ensure_ascii=False))

        # ---------- C2 录制中 ----------
        pg.evaluate("()=>{ recStart(); }")
        pg.wait_for_timeout(600)
        d = pg.evaluate(INFO)
        chk("C2 录制中 ⇒ #recbtn 以「停止并导出（」开头、#recnew 隐藏",
            str(d["btn"]).startswith("停止并导出（") and d["newHidden"] is True and d["on"],
            "btn=%r hidden=%s frames=%s" % (d["btn"], d["newHidden"], d["nFrames"]))

        # ---------- C3 停止后 ----------
        pg.evaluate("()=>{ recStop(); }")
        pg.wait_for_timeout(200)
        d3 = pg.evaluate(INFO)
        chk("C3 停止后 ⇒ 「继续提交」+「重新录制」",
            d3["btn"] == "继续提交" and d3["newHidden"] is False and d3["newText"] == "重新录制"
            and d3["ready"] and not d3["on"],
            "btn=%r new=%r hidden=%s frames=%s" % (d3["btn"], d3["newText"], d3["newHidden"], d3["nFrames"]))

        # ---------- C4 点「继续提交」⇒ 开弹框且不清录制 ----------
        nf0 = d3["nFrames"]
        pg.click("#recbtn", force=True)
        pg.wait_for_timeout(350)
        d4 = pg.evaluate(INFO)
        chk("C4 点「继续提交」⇒ 弹框打开且录制内容没被清",
            d4["dlgOn"] is True and d4["nFrames"] == nf0 and d4["ready"],
            "dlgOn=%s frames %s→%s" % (d4["dlgOn"], nf0, d4["nFrames"]))

        # ---------- S1 两颗截图按钮 ----------
        # ★★2026-10-08 R137D：用户要求「截图按钮你改成那个剪刀的图标，而不是这个文字」
        #   ⇒ `#bugshotgrab` 的文字**已去掉**（改纯图标）⇒ 旧尺子「gr == '截图'」失效。
        #   这是**规格变更**（不是产品退化）：本断言改钉「上传截图仍是文字 + 截图那颗 = 纯图标
        #   （无文字 / 有 svg / title 非空）」—— 与 `_diag_r137d_ui.py` 的 G1 同语义。
        s1 = pg.evaluate("""()=>({
          up:(document.getElementById('bugshotup')||{}).textContent||null,
          gr:(document.getElementById('bugshotgrab')||{}).textContent||null,
          hasSvg:(function(){var e=document.getElementById('bugshotgrab');
            return !!(e&&e.querySelector('svg'));})(),
          title:(function(){var e=document.getElementById('bugshotgrab');
            return (e&&(e.getAttribute('title')||''))||null;})(),
          vis:(function(){var e=document.getElementById('bugshotgrab');
            if(!e)return null;var r=e.getBoundingClientRect();
            var st=getComputedStyle(e);
            return {w:r.width,h:r.height,disp:st.display,vis:st.visibility};})()
        })""")
        chk("S1 弹框里有「上传截图」（文字）+「截图」（★纯剪刀图标·无文字）两颗按钮且可见",
            s1["up"] == "上传截图" and (s1["gr"] or "").strip() == ""
            and s1["hasSvg"] and bool(s1["title"])
            and s1["vis"] and s1["vis"]["w"] > 10 and s1["vis"]["h"] > 10, json.dumps(s1, ensure_ascii=False))

        # ---------- S2 点「截图」 ----------
        pg.click("#bugshotgrab", force=True)
        pg.wait_for_timeout(900)          # bugShotGrab 内部 240ms 延迟 + 合成
        d5 = pg.evaluate(INFO)
        chk("S2 点「截图」⇒ 弹框回到打开态、缩略图 +1、BUG_SHOTS=1",
            d5["dlgOn"] is True and d5["shots"] == 1 and d5["nthumbs"] == 1,
            json.dumps(d5, ensure_ascii=False))

        # ---------- S3 合成图真的有内容 ----------
        sd = pg.evaluate(SHOT_DUMP)
        chk("S3 ★合成图真有内容（非背景像素 > 0.5%）且是 jpeg",
            bool(sd) and sd.get("pct", 0) > 0.5 and str(sd.get("head", "")).startswith("data:image/jpeg"),
            json.dumps(sd, ensure_ascii=False))
        if sd and sd.get("head"):
            dpng = pg.evaluate("()=>BUG_SHOTS[0].d")
            open(os.path.join(OUTD, PFX + "cmp_01_合成截图.jpg"), "wb").write(
                base64.b64decode(dpng.split(",", 1)[1]))
        pg.screenshot(path=os.path.join(OUTD, PFX + "cmp_01_弹框.png"))

        # ---------- S5 上传 ----------
        pg.set_input_files("#bugshotfile", up)
        pg.wait_for_timeout(900)
        d6 = pg.evaluate(INFO)
        chk("S5 上传一张 PNG ⇒ 变成第 2 张（缩略图 +1）",
            d6["shots"] == 2 and d6["nthumbs"] == 2, json.dumps(d6, ensure_ascii=False))

        # ---------- S6 上限 ----------
        pg.set_input_files("#bugshotfile", [up, up, up, up])
        pg.wait_for_timeout(1600)
        d7 = pg.evaluate(INFO)
        chk("S6 上限 4 张（多余的被拒）", d7["shots"] == 4 and d7["nthumbs"] == 4,
            "shots=%s thumbs=%s status=%r" % (d7["shots"], d7["nthumbs"], d7["status"]))

        # ---------- S4 删一张 ----------
        pg.click("#bugshots .bshot .bx", force=True)
        pg.wait_for_timeout(250)
        d8 = pg.evaluate(INFO)
        chk("S4 点缩略图 ✕ ⇒ 删掉一张",
            d8["shots"] == 3 and d8["nthumbs"] == 3, json.dumps(d8, ensure_ascii=False))

        # ---------- S7 提交体带 shots ----------
        pg.fill("#bugdesc", "自动化验收：检查 shots 是否随提交体发出")
        pg.click("#bugsubmit", force=True)
        pg.wait_for_timeout(900)
        ri = pg.evaluate(REQINFO)
        hit = ri.get("hit") or {}
        chk("S7 提交体 = {desc, rec, shots}（shots 里 3 张 JPEG）",
            ri["hooked"] and bool(hit) and hit.get("rec") and hit.get("desc")
            and hit.get("nShot") == 3, json.dumps(ri, ensure_ascii=False))

        # ---------- C8 提交成功 ⇒ 只留「开始记录」 ----------
        d9 = pg.evaluate(INFO)
        chk("C8 提交成功 ⇒ #recbtn「开始记录」+#recnew 隐藏（submitted=true）",
            d9["btn"] == "开始记录" and d9["newHidden"] is True and d9["sub"] is True,
            json.dumps(d9, ensure_ascii=False))

        # ★提交成功后弹框**故意**留在屏幕上（文案就是「可以关掉这个框了」）⇒ 它的遮罩会挡住
        #   面板按钮。要测面板按钮，必须像真实用户那样先关掉这个框。
        pg.click("#bugclose", force=True)
        pg.wait_for_timeout(250)

        # ---------- C9 提交后点「开始记录」⇒ 新一轮且复位 ----------
        pg.click("#recbtn", force=True)
        pg.wait_for_timeout(400)
        d10 = pg.evaluate(INFO)
        chk("C9 点「开始记录」⇒ 开新一轮且 submitted 复位、截图清空",
            d10["on"] is True and d10["sub"] is False and d10["dl"] is False
            and str(d10["btn"]).startswith("停止并导出（") and d10["shots"] == 0,
            json.dumps(d10, ensure_ascii=False))

        # ---------- C5/C6 关框后文案 + 重新录制 ----------
        pg.evaluate("()=>{ recStop(); }")
        pg.wait_for_timeout(250)
        pg.click("#recbtn", force=True)      # 继续提交 → 开框
        pg.wait_for_timeout(300)
        pg.click("#bugclose", force=True)    # 关框
        pg.wait_for_timeout(300)
        d11 = pg.evaluate(INFO)
        chk("C5 关弹框后仍显示「继续提交」+「重新录制」",
            d11["btn"] == "继续提交" and d11["newHidden"] is False
            and d11["newText"] == "重新录制" and d11["dlgOn"] is False,
            json.dumps(d11, ensure_ascii=False))

        nf1 = d11["nFrames"]
        pg.click("#recnew", force=True)
        pg.wait_for_timeout(400)
        d12 = pg.evaluate(INFO)
        chk("C6 点「重新录制」⇒ 开新一轮（弹框关、ready=false、文案回「停止并导出（…」）",
            d12["on"] is True and d12["ready"] is False and d12["dlgOn"] is False
            and d12["nFrames"] < nf1 + 2 and str(d12["btn"]).startswith("停止并导出（"),
            "frames %s→%s %s" % (nf1, d12["nFrames"], json.dumps(d12, ensure_ascii=False)))

        # ---------- C7 下载过 ⇒ 只留「开始记录」 ----------
        pg.evaluate("()=>{ recStop(); }")
        pg.wait_for_timeout(250)
        pg.evaluate("()=>{ recDump(); }")
        pg.wait_for_timeout(300)
        d13 = pg.evaluate(INFO)
        chk("C7 下载过 ⇒ #recbtn「开始记录」+#recnew 隐藏（downloaded=true）",
            d13["btn"] == "开始记录" and d13["newHidden"] is True and d13["dl"] is True,
            json.dumps(d13, ensure_ascii=False))

        chk("S8 全程无 pageerror", not ERR, str(ERR[:3]))
        b.close()

    print("\n=== 汇总 ===")
    nf = [x for x in R if not x[1]]
    print("pass=%d fail=%d" % (len(R) - len(nf), len(nf)))
    print("R137C_RECMODE_ALL_OK: %s" % (len(nf) == 0))
    for n, ok, dd in R:
        if not ok:
            print("  FAIL %s   %s" % (n, dd))
    sys.exit(0 if not nf else 1)


main()
