# -*- coding: utf-8 -*-
"""_tmp_setlayout_probe.py —— 只看不改：把设置面板的几种候选排布各拍一张，人眼比对。

背景：R140-② 用户要「对调上下 + 宽窄对调」，我把「Bug 修复列表」搬到了「Bug 记录」标题
**上方**，成了一个没归属的孤立按钮（用户截图当场指出）。本探针在**浏览器里临时改 DOM**，
不动 `index.html` 一个字节，只为把候选排布画出来看。

候选（★全部保证「Bug 修复列表」与「Bug 记录」同板块）：
  V0 = 现行（坏）：修复列表窄按钮独占一行，在「Bug 记录」标题**上方**
  V1 = 标题行内：`Bug 记录 [Bug 修复列表]`（窄）同一行，`[开始记录]`（通栏）下一行
  V2 = 分行：`Bug 记录` / `[Bug 修复列表]`（窄）/ `[开始记录]`（通栏）
  V3 = 纯宽窄对调：`Bug 记录 [开始记录]`（通栏，标题独占首行）/ `[Bug 修复列表]`（窄）行末
  V4 = R139 原样对照：`Bug 记录 [开始记录]`（窄）同一行 / `（recnote）` / `[Bug 修复列表]`（通栏）

输出：`_tmp_setlayout/V0.png` … `V4.png`（每张只有 #smenu 本体）
"""
import os
import pathlib

ROOT = os.path.dirname(os.path.abspath(__file__))
IDX = pathlib.Path(os.path.join(ROOT, "index.html")).as_uri()
OUT = os.path.join(ROOT, "_tmp_setlayout")

from playwright.sync_api import sync_playwright  # noqa: E402

# 取出四块我们关心的节点，存到 window.__R14（后续每次重排都从这些原节点重建）
# ★定位修正：`#smenu` 里**第一个** `.slab` 是「交互模式」（898 行），必须从 `#recbtn`
#   所在行取 slab，才是「Bug 记录」标题。
JS_CAPTURE = r"""
() => {
  var sm = document.getElementById('smenu');
  var fix  = document.getElementById('bugfixbtn');
  var rec  = document.getElementById('recbtn');
  var rn   = document.getElementById('recnew');
  var note = document.getElementById('recnote');
  var recRow = rec.parentNode;
  // ★按文本找「Bug 记录」标题 —— 不能靠 parentNode 关系：V1 后 rec 与 slab 已不同行。
  var slabs = Array.prototype.slice.call(sm.querySelectorAll('.slab'));
  var slab = slabs.filter(function (s) { return s.textContent.trim() === 'Bug 记录'; })[0];
  var fixRow = fix.parentNode;
  var sdiv = sm.querySelector('.sdiv');           // = 「更新记录」分隔（唯一）
  window.__R14 = {sm:sm, slab:slab, fix:fix, rec:rec, rn:rn, note:note, sdiv:sdiv,
                  recRow:recRow, fixRow:fixRow};
  return {ok:true, slab:String(slab && slab.textContent), fixRowCls:String(fixRow.className),
          sdiv:String(sdiv && sdiv.textContent)};
}
"""

# 按候选重排：先清干净上一轮的残留，再按给定顺序摆回去（都插在「更新记录」之前）
JS_LAYOUT = r"""
(v) => {
  var R = window.__R14, sm = R.sm;
  // ① 清掉上一轮建的所有临时行（打 data-tmp 标记）
  Array.prototype.slice.call(sm.querySelectorAll('.srow[data-tmp]'))
       .forEach(function (n) { n.remove(); });
  // ② 摘掉两块原始行 + note（appendChild 会自动搬运节点，这里只需保证容器不再挡路）
  if (R.recRow.parentNode) R.recRow.remove();
  if (R.fixRow.parentNode) R.fixRow.remove();
  if (R.note.parentNode)   R.note.remove();
  var mkRow = function () {
    var d = document.createElement('div');
    d.className = 'srow'; d.setAttribute('data-tmp', '1'); return d;
  };
  var frag = document.createDocumentFragment();
  var row;
  // ★宽窄也要画出来：V4 = R139 原样（修复列表通栏 / 开始记录窄），其余 = R140 已对调（反之）。
  //   只改运行时 className，不动产品文件；下一轮开头会重设，不会累积。
  var WB = 'rbtn wbtn', NB = 'rbtn';
  if (v === 4) { R.fix.className = WB; R.rec.className = NB; R.rn.className = NB; }
  else         { R.fix.className = NB; R.rec.className = WB; R.rn.className = WB; }
  if (v === 0) {                       // 现行：修复列表窄按钮独占一行（在标题上方）
    row = mkRow(); row.appendChild(R.fix); frag.appendChild(row);
    row = mkRow(); row.appendChild(R.slab); row.appendChild(R.rec); row.appendChild(R.rn); frag.appendChild(row);
    frag.appendChild(R.note);
  } else if (v === 1) {                // 标题行内：标题 + 修复列表同行，开始记录（通栏）在下
    row = mkRow(); row.appendChild(R.slab); row.appendChild(R.fix); frag.appendChild(row);
    row = mkRow(); row.appendChild(R.rec); row.appendChild(R.rn); frag.appendChild(row);
    frag.appendChild(R.note);
  } else if (v === 2) {                // 分行：标题 / 修复列表 / 开始记录
    row = mkRow(); row.appendChild(R.slab); frag.appendChild(row);
    row = mkRow(); row.appendChild(R.fix); frag.appendChild(row);
    row = mkRow(); row.appendChild(R.rec); row.appendChild(R.rn); frag.appendChild(row);
    frag.appendChild(R.note);
  } else if (v === 3) {                // 纯宽窄对调：记录行在上，修复列表窄、在最后
    row = mkRow(); row.appendChild(R.slab); row.appendChild(R.rec); row.appendChild(R.rn); frag.appendChild(row);
    frag.appendChild(R.note);
    row = mkRow(); row.appendChild(R.fix); frag.appendChild(row);
  } else {                             // V4 = R139 原样对照：标题行内窄按钮 + 修复列表通栏在最后
    row = mkRow(); row.appendChild(R.slab); row.appendChild(R.rec); row.appendChild(R.rn); frag.appendChild(row);
    frag.appendChild(R.note);
    row = mkRow(); row.appendChild(R.fix); frag.appendChild(row);
  }
  sm.insertBefore(frag, R.sdiv);
  return true;
}
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 900, "height": 1100}, device_scale_factor=2)
        pg.on("pageerror", lambda e: None)
        pg.goto(IDX, wait_until="domcontentloaded", timeout=120000)
        pg.wait_for_timeout(800)
        pg.evaluate("() => { if (typeof openSettings === 'function') openSettings(); else "
                    "document.getElementById('smenu').classList.add('on'); }")
        pg.wait_for_timeout(400)
        print("capture =", pg.evaluate(JS_CAPTURE))
        for v in (0, 1, 2, 3, 4):
            pg.evaluate(JS_LAYOUT, v)
            pg.wait_for_timeout(150)
            # 顺带把关键几何量出来（不只看图）：标题/两颗按钮各自的纵向位置与宽度
            geo = pg.evaluate("""() => {
              var r = function (el) { var b = el.getBoundingClientRect();
                return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height)}; };
              // ★「Bug 记录」标题：按文本找（V1 里 rec 与 slab 已不同行，不能靠 parentNode 取）
              var slabs = Array.prototype.slice.call(document.querySelectorAll('#smenu .slab'));
              var slab = slabs.filter(function (s) { return s.textContent.trim() === 'Bug 记录'; })[0];
              return {slab: slab ? r(slab) : null,
                      fix:  r(document.getElementById('bugfixbtn')),
                      rec:  r(document.getElementById('recbtn'))};
            }""")
            slab_y = geo["slab"]["y"] if geo["slab"] else -1
            print("V%d  y(标题)=%d  y(修复列表)=%d  y(开始记录)=%d ｜ w(修复列表)=%d w(开始记录)=%d"
                  % (v, slab_y, geo["fix"]["y"], geo["rec"]["y"],
                     geo["fix"]["w"], geo["rec"]["w"]))
            pg.locator("#smenu").screenshot(path=os.path.join(OUT, "V%d.png" % v))
        # ---- V5 = 产品真身（不做任何重排）：验证 index.html 改后的实际画面 + 新判据原型 ----
        pg.reload(wait_until="domcontentloaded", timeout=120000)
        pg.wait_for_timeout(800)
        pg.evaluate("() => { if (typeof openSettings === 'function') openSettings(); }")
        pg.wait_for_timeout(400)
        prod = pg.evaluate("""() => {
          var fix = document.getElementById('bugfixbtn'),
              rec = document.getElementById('recbtn'),
              note = document.getElementById('recnote');
          var slabs = Array.prototype.slice.call(document.querySelectorAll('#smenu .slab'));
          var slab = slabs.filter(function (s) { return s.textContent.trim() === 'Bug 记录'; })[0];
          var A = 4; /* DOCUMENT_POSITION_FOLLOWING */
          return {sameRow: !!(slab && fix && slab.parentNode === fix.parentNode),
                  slabRowCls: String(slab && slab.parentNode && slab.parentNode.className),
                  fixCls: String(fix && fix.className), recCls: String(rec && rec.className),
                  slabBeforeFix: !!(slab && fix && (slab.compareDocumentPosition(fix) & A)),
                  recBeforeNote: !!(rec && note && (rec.compareDocumentPosition(note) & A))};
        }""")
        print("V5(产品真身) =", prod)
        pg.locator("#smenu").screenshot(path=os.path.join(OUT, "V5_prod.png"))
        br.close()
    print("SHOT_DIR = %s" % OUT)
    print("SETLAYOUT_DONE: True")


main()
