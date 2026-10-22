# -*- coding: utf-8 -*-
"""R137D 验收：①「截图」按钮 = 剪刀图标（无文字）②点缩略图 → **完整**显示原图
③后端 429 限速 → 前端给出人话提示。

判据（全部量末态 + 绝对量）：
  G1 #bugshotgrab 无文字子节点、内含 <svg>（2 圆 3 线 = 剪刀），且 title 非空
  G2 点它仍然照旧合成一张截图（图标化没把绑定改坏）
  V1 点缩略图里的 <img> ⇒ #shotview 打开、#shotimg.src === BUG_SHOTS[i].d
  V2 ★「完整显示」：object-fit=contain **且** 渲染宽高比 ≈ 原图宽高比（<1%）
     **且** 渲染框不超出视口、**且** 图片中心点的最上层元素就是这张图
     —— 用 120×600 的**瘦高图**做夹具（缩略图 cover 必裁，contain 才完整）
  V3 缩略图本体确实是 cover 裁切（对照项，证明 V2 量到了真差别）
  V4 点遮罩 ⇒ 关；V5 点 ✕ ⇒ 关；V6 按 Esc ⇒ 关
  V7 关掉提交框 ⇒ 看图浮层被一并收掉（否则会孤零零盖在界面上）
  Q1 后端返回 429 rate_limited ⇒ #bugstatus 出现「一小时内最多 20 次」+ 剩余分钟
输出：_diag_r137d_ui.out
"""
import base64
import json
import os
import struct
import sys
import zlib

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")
OUTD = os.path.join(HERE, "_shot_r137d")
os.makedirs(OUTD, exist_ok=True)

R = []


def chk(name, ok, detail=""):
    R.append((name, bool(ok), detail))
    print("%-6s %s   %s" % ("PASS" if ok else "FAIL", name, detail))


def mk_png(path, w, h, rgb=(200, 40, 40)):
    """手搓纯色 PNG（不依赖 Pillow）。"""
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


def mock_fetch(status, payload):
    return """
window.__REQ__=[];
window.fetch=function(u,o){
  try{ window.__REQ__.push({url:String(u),body:(o&&o.body)?String(o.body):''}); }catch(e){}
  return Promise.resolve({ok:%s,status:%d,
    json:function(){return Promise.resolve(%s);}});
};
""" % ("true" if status < 400 else "false", status, json.dumps(payload))


MOCK_OK = mock_fetch(200, {"ok": True, "id": "D-0001"})
MOCK_429 = mock_fetch(429, {"ok": False, "err": "rate_limited", "limit": 20, "retryAfter": 900})

INFO = """()=>{
  var R=(typeof REC!=='undefined')?REC:(window.REC||{});
  var v=document.getElementById('shotview'), im=document.getElementById('shotimg');
  var m=document.getElementById('shotmask');
  return {
    btn:!!document.getElementById('recbtn'),
    shots:(typeof BUG_SHOTS!=='undefined')?BUG_SHOTS.length:-1,
    nthumbs:document.querySelectorAll('#bugshots .bshot').length,
    viewOn:!!(v&&v.classList.contains('on')),
    maskOn:!!(m&&m.classList.contains('on')),
    hasSrc:!!(im&&im.getAttribute('src')),
    dlgOn:!!(document.getElementById('bugbox')&&document.getElementById('bugbox').classList.contains('on')),
    status:(document.getElementById('bugstatus')||{}).textContent||'',
    on:!!R.on, ready:!!R.ready
  };
}"""

# ★不要经 Playwright 回传 dataURL（几十~几百 KB）—— 在页内比完只回传布尔。
SRC_EQ = """(i)=>((typeof BUG_SHOTS!=='undefined'&&BUG_SHOTS[i])
  ?(document.getElementById('shotimg').getAttribute('src')===BUG_SHOTS[i].d):false)"""

ICON_INFO = """()=>{
  var b=document.getElementById('bugshotgrab');
  if(!b)return {exists:false};
  var svg=b.querySelector('svg');
  return {exists:true,
    text:(b.textContent||'').trim(),
    hasSvg:!!svg,
    circles:svg?svg.querySelectorAll('circle').length:0,
    lines:svg?svg.querySelectorAll('line').length:0,
    title:b.getAttribute('title')||'',
    aria:b.getAttribute('aria-label')||'',
    w:Math.round(b.getBoundingClientRect().width),
    h:Math.round(b.getBoundingClientRect().height)};
}"""

# 先点第 1 张缩略图，再量「完整显示」的四项事实
VIEW_INFO = """()=>{
  var im=document.getElementById('shotimg'),v=document.getElementById('shotview');
  if(!im||!v)return {err:'no viewer'};
  var cs=getComputedStyle(im), r=im.getBoundingClientRect();
  var top=document.elementFromPoint(r.left+r.width/2, r.top+r.height/2);
  return {
    on:v.classList.contains('on'),
    fit:cs.objectFit,
    natW:im.naturalWidth, natH:im.naturalHeight,
    rendW:+r.width.toFixed(1), rendH:+r.height.toFixed(1),
    vw:window.innerWidth, vh:window.innerHeight,
    topTag:top?top.tagName:null, topId:top?(top.id||''):null,
    srcOk:!!im.getAttribute('src')
  };
}"""

# 对照：缩略图自身的裁切情况（★必须指定第几张 —— 第 1 张是画布截图 1280×900，
# 比例本来就接近缩略框，量它得不出「有没有裁」的结论）
THUMB_INFO = """(n)=>{
  var t=document.querySelector('#bugshots .bshot:nth-child('+n+') img');
  if(!t)return {err:'no thumb '+n};
  var cs=getComputedStyle(t), r=t.getBoundingClientRect();
  return {fit:cs.objectFit,natW:t.naturalWidth,natH:t.naturalHeight,
          rendW:+r.width.toFixed(1),rendH:+r.height.toFixed(1)};
}"""


def ratio(a, b):
    return (a / b) if b else 0


def main():
    tall = mk_png(os.path.join(OUTD, "_tall_120x600.png"), 120, 600)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        ERR = []
        pg.on("pageerror", lambda e: ERR.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof recStart === 'function'", timeout=30000)
        pg.evaluate(MOCK_OK)
        pg.wait_for_timeout(500)
        # 展开托盘（R136 起两版初始收起），并造点画面内容
        pg.evaluate("""()=>{ var tg=document.getElementById('panelToggle');
                            if(document.body.classList.contains('touch-panel-folded')&&tg)tg.click(); }""")
        pg.wait_for_timeout(400)
        pg.evaluate("""()=>{ try{ placeDevice('belt', W*0.35, H*0.30); }catch(e){} }""")
        pg.wait_for_timeout(300)
        pg.evaluate("()=>{ if(typeof openSettings==='function')openSettings(); }")
        pg.wait_for_timeout(300)

        # 进入「待提交」态并开框
        pg.evaluate("()=>{ recStart(); }")
        pg.wait_for_timeout(500)
        pg.evaluate("()=>{ recStop(); }")
        pg.wait_for_timeout(200)
        pg.click("#recbtn", force=True)
        pg.wait_for_timeout(350)

        # ---------- G1 剪刀图标 ----------
        ic = pg.evaluate(ICON_INFO)
        chk("G1 「截图」= 纯图标（无文字 / 有 svg 剪刀 / title 非空）",
            ic.get("exists") and ic.get("text") == "" and ic.get("hasSvg")
            and ic.get("circles") == 2 and ic.get("lines") == 3
            and ic.get("title") and ic.get("aria") == "截图", json.dumps(ic, ensure_ascii=False))

        # ---------- G2 图标化后点击仍然好用 ----------
        pg.click("#bugshotgrab", force=True)
        pg.wait_for_timeout(900)
        d = pg.evaluate(INFO)
        chk("G2 点剪刀图标 ⇒ 仍然合成出 1 张截图",
            d["shots"] == 1 and d["nthumbs"] == 1 and d["dlgOn"], json.dumps(d, ensure_ascii=False))

        # 再上传一张**瘦高**图当「完整显示」的夹具（缩略图 cover 必裁）
        pg.set_input_files("#bugshotfile", tall)
        pg.wait_for_timeout(900)
        d = pg.evaluate(INFO)
        chk("夹具：共 2 张（第 2 张 = 120×600 瘦高图）", d["shots"] == 2 and d["nthumbs"] == 2,
            "shots=%s thumbs=%s" % (d["shots"], d["nthumbs"]))

        # ---------- V3 缩略图本体确实被 cover 裁过（对照项）----------
        th = pg.evaluate(THUMB_INFO, 2)
        thumb_ratio = ratio(th.get("rendW", 0), th.get("rendH", 1))
        nat_ratio = ratio(th.get("natW", 0), th.get("natH", 1))
        chk("V3 对照：第 2 张缩略图 = cover 且渲染比例 ≠ 原图比例（确实裁了）",
            th.get("fit") == "cover" and abs(thumb_ratio - nat_ratio) > 0.3,
            json.dumps(th, ensure_ascii=False))

        # ---------- V1 点第 2 张（瘦高图）打开看图浮层 ----------
        pg.click("#bugshots .bshot:nth-child(2) img", force=True)
        pg.wait_for_timeout(400)
        d = pg.evaluate(INFO)
        same = pg.evaluate(SRC_EQ, 1)
        chk("V1 点缩略图 ⇒ 看图浮层打开且挂的是**那张**图",
            d["viewOn"] and d["maskOn"] and same and d["hasSrc"],
            "viewOn=%s maskOn=%s src匹配=%s" % (d["viewOn"], d["maskOn"], same))

        # ---------- V2 「完整显示」四项事实 ----------
        vi = pg.evaluate(VIEW_INFO)
        r_rend = ratio(vi.get("rendW", 0), vi.get("rendH", 1))
        r_nat = ratio(vi.get("natW", 0), vi.get("natH", 1))
        ok_v2 = (vi.get("on") and vi.get("fit") == "contain"
                 and r_nat > 0 and abs(r_rend - r_nat) / r_nat < 0.01
                 and vi.get("rendW", 0) <= vi.get("vw", 0) + 0.5
                 and vi.get("rendH", 0) <= vi.get("vh", 0) + 0.5
                 and vi.get("topId") == "shotimg")
        chk("V2 ★完整显示：contain + 渲染比例≈原图比例 + 不超视口 + 中心点是最上层",
            ok_v2, json.dumps(vi, ensure_ascii=False))

        pg.screenshot(path=os.path.join(OUTD, "viewer_完整显示.png"))

        # ---------- V4 点图片**以外**的留白 ⇒ 关 ----------
        # ★别点元素中心：屏幕正中被那张瘦高图占据 ⇒ 会点到 <img>（点图不关是设计）。
        #   真实用户点的是图四周的留白 ⇒ 这里点 (30,30)。
        pg.mouse.click(30, 30)
        pg.wait_for_timeout(250)
        d = pg.evaluate(INFO)
        chk("V4 点图外留白 ⇒ 关", d["viewOn"] is False and d["maskOn"] is False,
            "viewOn=%s maskOn=%s" % (d["viewOn"], d["maskOn"]))

        # ---------- V6 Esc 关 ----------
        pg.click("#bugshots .bshot:nth-child(2) img", force=True)
        pg.wait_for_timeout(250)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(250)
        d = pg.evaluate(INFO)
        chk("V6 按 Esc ⇒ 关", d["viewOn"] is False, "viewOn=%s" % d["viewOn"])

        # ---------- V5 ✕ 关 ----------
        pg.click("#bugshots .bshot:nth-child(2) img", force=True)
        pg.wait_for_timeout(250)
        pg.click("#shotclose", force=True)
        pg.wait_for_timeout(250)
        d = pg.evaluate(INFO)
        chk("V5 点 ✕ ⇒ 关", d["viewOn"] is False, "viewOn=%s" % d["viewOn"])

        # ---------- V7 看图时若走别的路径关掉提交框 ⇒ 浮层必须一并收掉 ----------
        # ★不能用「点 #bugclose」来造这个场景：浮层 inset:0 盖住整屏，那颗 ✕ 根本点不到
        #   （那一次点击会落到浮层自己的留白上，把**浮层**关掉）。真正会触发
        #   `closeBugDlg()` 的还有「重新录制」那条路 ⇒ 直接调它，量的才是产品不变式。
        pg.click("#bugshots .bshot:nth-child(2) img", force=True)
        pg.wait_for_timeout(250)
        pg.evaluate("()=>{ closeBugDlg(); }")
        pg.wait_for_timeout(250)
        d = pg.evaluate(INFO)
        chk("V7 closeBugDlg 时浮层一并收掉（不留孤儿层）",
            d["viewOn"] is False and d["maskOn"] is False and d["dlgOn"] is False,
            "viewOn=%s maskOn=%s dlgOn=%s" % (d["viewOn"], d["maskOn"], d["dlgOn"]))

        # ---------- Q1 限速 429 的人话提示 ----------
        pg.evaluate(MOCK_429)
        pg.click("#recbtn", force=True)          # 继续提交 → 开框
        pg.wait_for_timeout(400)
        d = pg.evaluate(INFO)
        chk("Q0 前置：提交框已打开", d["dlgOn"] is True, "dlgOn=%s" % d["dlgOn"])
        pg.fill("#bugdesc", "限速提示验收")
        pg.click("#bugsubmit", force=True)
        pg.wait_for_timeout(900)
        d = pg.evaluate(INFO)
        st = d["status"]
        chk("Q1 429 ⇒ 提示「一小时内最多 20 次」+ 剩余约 15 分钟 + 说明记录不丢",
            ("20" in st) and ("15" in st) and ("分钟" in st) and ("不会丢" in st),
            "status=%r" % st)

        chk("Z9 全程无 pageerror", not ERR, str(ERR[:3]))
        b.close()

    print("\n=== 汇总 ===")
    nf = [x for x in R if not x[1]]
    print("pass=%d fail=%d" % (len(R) - len(nf), len(nf)))
    print("R137D_UI_ALL_OK: %s" % (len(nf) == 0))
    for n, ok, dd in R:
        if not ok:
            print("  FAIL %s   %s" % (n, dd))
    sys.exit(0 if not nf else 1)


main()
