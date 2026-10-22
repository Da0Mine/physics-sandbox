# -*- coding: utf-8 -*-
"""_diag_r126b.py —— R126 定位仪器②：面板行会不会在**两帧之间挪位**（坐标缓存失效的证据）

## 为什么要量这个
守卫 `_verify_r61.py` 的 D15 **第一轮绿、第二轮红**：
    `W-circle/wbounc 出生 0.52 → 点后 0.55`（0.55 正好是 arm 值 ⇒ 这次点击**没落到按钮上**）。
「时红时绿」先判**哪把尺子坏了**（MEMORY §0.2）；本轮产品侧没有动过面板布局，可疑的是仪器。

## 假设（待本仪器证实/否证）
`index.html:12768` 的 `updateParamContacts()` **在帧循环里逐帧调用**，而它在 `7075` 行会调
`clampParamPanel()`「接触行每帧增减，面板高度变了就重新夹紧」⇒ 对 **W 体**（只有 W 体带接触区）
面板会**整体重新定位** ⇒ 「先读矩形、随后点鼠标」这条缓存链会在两帧之间失效。
⇒ 预测：**W 体的按钮会挪位；弹簧/绳/杆/地面（无接触区）不该挪**。

## 量法（★盯住**同一个 DOM 元素**，不是重造一个）
开面板 → `window.__BTN` 存下该行「默认」按钮的元素引用 → 读它的 `getBoundingClientRect()`
→ 等 400ms（≈24 帧）→ **再读同一个元素**的矩形。
★第一版写错了：它「重新造一次器件再取坐标」，那等于重置布局，量的根本不是同一个东西
（仪器自证：同一元素引用 + 同一会话）。位移量单位 px，阈值 0.5px。

## 纪律
- **定位仪器**：末行只报 `R126B_DONE`，不带 `ALL_OK`。
- 只读：不改产品。
"""

import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
_BASE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
HTML = _BASE if os.path.isabs(_BASE) else os.path.join(HERE, _BASE)
URL = "file:///" + HTML.replace("\\", "/")
VW, VH = 1400, 900

SETUP = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
    if(typeof removeMatterBody==='function')removeMatterBody(B);bodies.splice(i,1);}
  paramBody=null;paramLetter=null;
  PHYS_MODE='uni';
  if(typeof ensureMatter==='function')ensureMatter();
  return {n:bodies.length};
}"""

# 造器件 → 开面板 → 把该行「默认」按钮的**元素引用**存到 window.__BTN，并返回初始矩形
PLACE = r"""(arg)=>{
  function wipe(){
    for(var i=bodies.length-1;i>=0;i--){var B=bodies[i];
      if(typeof removeMatterBody==='function')removeMatterBody(B);bodies.splice(i,1);}
    paramBody=null;paramLetter=null;
    if(typeof renderParamPanel==='function')renderParamPanel();
  }
  var out={dev:arg.dev,err:null,key:arg.key,nrow:0,found:false};
  try{
    wipe();
    window.__BTN=null;
    var B=null;
    if(arg.dev==='W-circle'){var o=shapeOutline('circle',600,(arg.cy||300),740,(arg.cy||300)+140);
      B=mkBoundary(o.pts,{shape:o.shape});}
    else{B=placeDevice(arg.dev,700,380);}
    if(!B){out.err='造不出 '+arg.dev;return out;}
    window.__B=B;
    openParams(B);
    var ids=paramDef(B),rs=prows.children,pr=[];
    for(var i=0;i<rs.length;i++)if((' '+rs[i].className+' ').indexOf(' prow ')>-1)pr.push(rs[i]);
    out.nrow=pr.length;
    for(var j=0;j<pr.length;j++){
      if(ids[j]!==arg.key)continue;
      var bs=pr[j].getElementsByTagName('button');
      for(var b=0;b<bs.length;b++)if(bs[b].textContent==='默认'){
        window.__BTN=bs[b];out.found=true;}
    }
    if(!out.found){out.err='该行没有「默认」按钮';return out;}
    window.__BTN0=window.__BTN;      // ★另存一份引用：用来判「这个元素后来有没有被重建掉」
  }catch(e){out.err=String(e)+' @ '+(e&&e.stack?String(e.stack).split('\n')[1]:'');}
  return out;
}"""

# ★读的是**同一个元素引用**（`window.__BTN`）的当前矩形 + 面板位置
RECT = r"""()=>{
  var b=window.__BTN;
  if(!b||!b.isConnected)return {err:'按钮元素已不在文档里（面板被重建过）'};
  var bb=b.getBoundingClientRect(), pr=prows.getBoundingClientRect();
  return {x:bb.x+bb.width/2, y:bb.y+bb.height/2,
          px:pr.x, py:pr.y, ph:pr.height, rows:prows.children.length,
          connected:true};
}"""

TARGETS = [("W-circle", "wbounc"), ("spring", "slen"), ("rope", "rlen"),
           ("rod", "rodlen"), ("ground", "gndlen"), ("belt", "convspeed")]


def main():
    print("被测基线: %s" % os.path.basename(HTML))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": VW, "height": VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(900)
        pg.evaluate(SETUP)
        pg.wait_for_timeout(120)

        print("\n== 同一个「默认」按钮元素在 400ms（≈24 帧）内的位移 ==")
        moved = []
        for dev, key in TARGETS:
            tag = "%s/%s" % (dev, key)
            info = pg.evaluate(PLACE, {"dev": dev, "key": key})
            if info.get("err"):
                print("  %-20s SKIP：%s" % (tag, info["err"]))
                continue
            r1 = pg.evaluate(RECT)
            pg.wait_for_timeout(400)
            r2 = pg.evaluate(RECT)
            if r1.get("err") or r2.get("err"):
                print("  %-20s SKIP：%s" % (tag, r1.get("err") or r2.get("err")))
                continue
            d = ((r2["x"] - r1["x"]) ** 2 + (r2["y"] - r1["y"]) ** 2) ** 0.5
            flag = "★挪位" if d > 0.5 else "不动"
            print("  %-20s 按钮(%7.2f,%7.2f) → (%7.2f,%7.2f)  位移 %6.2f px  %s"
                  "   ｜面板 y %.1f→%.1f 高 %.1f→%.1f 子节点 %d→%d"
                  % (tag, r1["x"], r1["y"], r2["x"], r2["y"], d, flag,
                     r1["py"], r2["py"], r1["ph"], r2["ph"], r1["rows"], r2["rows"]))
            if d > 0.5:
                moved.append((tag, d))

        # ---- 第二轮：把圆**放在高处**，让它在下落/落地窗口内被采样 ----
        #   假设：`updateParamContacts`（逐帧）→ `clampParamPanel`（7075）在**接触行数变化**时
        #   把面板整体重夹 ⇒ 按钮在帧间挪位。放低处（已落地、接触稳定）当然量不到。
        print("\n== 下落中的圆：同一按钮在 1.6s 内逐 200ms 采样（8 点）==")
        info = pg.evaluate(PLACE, {"dev": "W-circle", "key": "wbounc", "cy": 60})
        if info.get("err"):
            print("  SKIP：%s" % info["err"])
        else:
            base = pg.evaluate(RECT)
            print("  t=   0ms  按钮(%7.2f,%7.2f)  面板 y %.1f 高 %.1f 子节点 %d"
                  % (base["x"], base["y"], base["py"], base["ph"], base["rows"]))
            mx = 0.0
            for i in range(1, 9):
                pg.wait_for_timeout(200)
                s = pg.evaluate(RECT)
                if s.get("err"):
                    print("  t=%4dms  SKIP：%s" % (i * 200, s["err"]))
                    break
                dm = ((s["x"] - base["x"]) ** 2 + (s["y"] - base["y"]) ** 2) ** 0.5
                mx = max(mx, dm)
                print("  t=%4dms  按钮(%7.2f,%7.2f)  相对 t0 位移 %6.2f px  面板 y %.1f 高 %.1f 子节点 %d%s"
                      % (i * 200, s["x"], s["y"], dm, s["py"], s["ph"], s["rows"],
                         "   ★挪位" if dm > 0.5 else ""))
            print("  ⇒ 1.6s 内最大位移 %.2f px（>0.5px 即证明「坐标缓存会在帧间失效」）" % mx)
            if mx > 0.5:
                moved.append(("W-circle/wbounc(下落中)", mx))

        # ---- 第三轮（★决定性）：**元素身份**会不会在帧间被换掉 ----
        #   位置不变 ≠ 元素还在。`refreshPairUI()` 会 `renderParamPanel()` **整面板重建**
        #   （`index.html:6998-7001`）—— 重建后行位置、尺寸可以**逐像素相同**，
        #   但**原来那个按钮元素已经从文档里掉出去**（`isConnected=false`）。
        #   若 mousedown 与 mouseup 之间发生了重建，浏览器就不会在该按钮上派发 `click`
        #   ⇒ 点击「点了没反应」且**不留任何页面异常** —— 与实测到的时红时绿完全吻合。
        #   故这一轮量的是 `isConnected`（引用身份），不是坐标。
        print("\n== 决定性：同一按钮元素在 1.6s 内会不会被重建掉（isConnected / 引用身份）==")
        for cy in (60, 300):
            info = pg.evaluate(PLACE, {"dev": "W-circle", "key": "wbounc", "cy": cy})
            if info.get("err"):
                print("  cy=%-4s SKIP：%s" % (cy, info["err"]))
                continue
            lost = 0
            line = []
            for i in range(9):
                st = pg.evaluate(
                    """()=>({conn:!!(window.__BTN0&&window.__BTN0.isConnected),
                             sameRef:(window.__BTN===window.__BTN0),
                             rows:prows.children.length})""")
                line.append("%d%s" % (i, "" if st["conn"] else "✗"))
                if not st["conn"]:
                    lost += 1
                if i < 8:
                    pg.wait_for_timeout(200)
            print("  cy=%-4s 200ms×8 采样 isConnected：%s   ⇒ 掉出文档 %d 次 %s"
                  % (cy, " ".join(line), lost,
                     "★面板在帧间被重建了（点击会「没反应」）" if lost else "（本轮未被重建）"))
            if lost:
                moved.append(("W-circle/wbounc 重建×%d(cy=%s)" % (lost, cy), 0.0))

        # ---- 第四轮：验证「冻结世界」的手段能不能用（给 DOM 交互类量测一个可靠前置）----
        #   实测结论（本项目的坑）：产品是**直接** `Matter.Engine.update(MW.engine,1000/240)`
        #   （`index.html:10230`）⇒ **`timing.timeScale` 对它无效**（那只在 Matter 自带 Runner 里生效）。
        #   所以这里**量化** `MW.engine.enabled=false` 是否真的让物体停住（不动 ≠ 假设，要量）。
        print("\n== 第四轮：`MW.engine.enabled=false` 能否冻结世界（量位移） ==")
        info = pg.evaluate(PLACE, {"dev": "W-circle", "key": "wbounc", "cy": 60})
        if info.get("err"):
            print("  SKIP：%s" % info["err"])
        else:
            pg.wait_for_timeout(200)
            p0 = pg.evaluate("()=>({x:window.__B.mb.position.x,y:window.__B.mb.position.y})")
            pg.wait_for_timeout(300)
            p1 = pg.evaluate("()=>({x:window.__B.mb.position.x,y:window.__B.mb.position.y})")
            print("  冻结前（300ms 自由下落）位移 %.2f px"
                  % (((p1["x"] - p0["x"]) ** 2 + (p1["y"] - p0["y"]) ** 2) ** 0.5))
            en0 = pg.evaluate("()=>{var e=MW.engine.enabled;MW.engine.enabled=false;return e;}")
            q0 = pg.evaluate("()=>({x:window.__B.mb.position.x,y:window.__B.mb.position.y})")
            pg.wait_for_timeout(400)
            q1 = pg.evaluate("()=>({x:window.__B.mb.position.x,y:window.__B.mb.position.y})")
            pg.evaluate("(v)=>{MW.engine.enabled=v;}", en0)
            print("  冻结后（400ms，engine.enabled=false）位移 %.2f px   ⇒ %s"
                  % (((q1["x"] - q0["x"]) ** 2 + (q1["y"] - q0["y"]) ** 2) ** 0.5,
                     "★可用（世界停住）" if (((q1["x"] - q0["x"]) ** 2
                                              + (q1["y"] - q0["y"]) ** 2) ** 0.5) < 0.01
                     else "✗ 无效（物体照旧动）"))
        print("\n  ⇒ 位移 > 0.5px 的：%s"
              % ("；".join("%s %.2fpx" % t for t in moved) if moved else "无"))
        print("\n== 页面异常 ==\n" + ("\n".join(errs) if errs else "无"))
        br.close()
    print("\nR126B_DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
