# -*- coding: utf-8 -*-
"""_verify_r132_10u_vc.py —— R132-10u 在册守卫：手机版 v 的大小输入框必须能输入字母 c。

## 来源（用户 2026-10-06 原话）
「目前还存在一个 bug，就是手机版模式下，那个 v 的输入框输入不了符号 c」

## 真根因（不是那段 keydown 特例的锅）
产品 L10061 那段「vsize 行 keydown 捕获 c ⇒ 进光速态」在**桌面**用物理键盘一直是好的。
手机上打不出 c 的原因在**输入框的元素类型**：`nu.type='number'`（面板里每个数值框都是 number）
⇒ 手机调起的是**数字键盘**，上面**根本没有字母键** ⇒ 用户物理上够不到 `c`，
那句 keydown 永远等不到事件。**同一个 bug 在桌面永远复现不出来**，这也是它一直没被发现的原因。

## 修法（R132-10u）
1. **只给 vsize 这一行**换成 `type='text'` + `inputmode='text'` + 关掉
   `autocapitalize/autocomplete/spellcheck`（iOS 的 text 框会把 `c` 变成 `C` 或弹候选词）。
   敢换的依据：本行读写点全项目只有 `applyParam` 那几处，取值一律走 `+nu.value`
   （`type=text` 下 `+"123"` 与 `type=number` 等价），NaN/空串在 blur 已有兜底。
2. 补一条 **`input` 兜底**：手机软键盘/IME 常常不派发可用的 keydown
   （Android 给 `key='Unidentified'`、iOS 走 IME 给 `'Process'`），但 `input` 一定带上已落进
   value 的字符 ⇒ 只要 value 里出现 c/C 就按「输入 c」处理。

## 判据（末态 + 绝对量；V0 前提门防空转）
  V0  前提：真鼠标拖出 W 体 **且** 参数面板里确实渲染出了 `vsize` 行（否则全是空转）
  V1  元素类型：vsize 行的数字框 `type==='text'` ∧ `inputmode==='text'` ∧ `autocapitalize==='off'`
      （改前 `type==='number'` ⇒ 这条红，它就是「手机上够不到 c」的机械根因）
  V2  兜底通道：往 value 里写 `'c'` + 派发 `input` ⇒ `bossLightState()===true`
      （改前根本没有 input 监听 ⇒ 这条红）
  V3  桌面 keydown 通道不回归：重新渲染后 focus + 真实按 `c` ⇒ `bossLightState()===true`
  V4  反例门：同一面板里 `vang`（角度）那行**仍是 `type='number'`**（不许被连带改掉）
  V5  数字通道不回归：`'1234'` + blur（★产品**没有** change 监听，写回挂在 blur 上）
      ⇒ `paramV(paramBody,'vsize') === 1234×PX_PER_M` 且光速态已退出
  V6  全程无 pageerror
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"
R = []


def chk(name, ok, detail=""):
    R.append((name, bool(ok), detail))
    print("%-6s %s   %s" % ("PASS" if ok else "FAIL", name, detail))


ARM = """()=>{
  toolTap('shape:rect','shape',function(){TOOL.shape='rect';});
  return {mode:TOOL.mode,shape:TOOL.shape};}"""

# 打开「某个物体上的 v 字符」的参数面板。
# ★**必须走产品的真入口 `openParams(B,d)`**（它会 closeMenu + 加 `.on` + render + clampParamPanel）。
#  第一版我自己设 `paramBody/paramLetter` 再调 `renderParamPanel()` ⇒ **`#pbox` 没被打开
#  （仍是 display:none）**，于是 V3 的 `focus()` 与 V5 的 `blur()` 全部落空
#  —— `display:none` 的元素 `focus()` 不生效、也不会派发 blur。**那是夹具缺陷，不是产品缺陷**。
#  `d` 传 `vO`（面板里的 v 单例）只为让 `specIdForLetter` 认出 'v' ⇒ 渲染出 vsize/vang 两行。
OPEN = """()=>{
  var B=null,k=-1;
  for(var i=bodies.length-1;i>=0;i--){var b=bodies[i];if(b&&!b.dead&&b.kind==='W'){B=b;k=i;break;}}
  if(!B)return {none:true};
  openParams(B,vO);
  var nu=null,ang=null;
  for(var j=0;j<paramRows.length;j++){
    if(paramRows[j].spec.key==='vsize')nu=paramRows[j].nu;
    if(paramRows[j].spec.key==='vang')ang=paramRows[j].nu;
  }
  if(nu)nu.setAttribute('id','__vnu');
  return {none:false,k:k,nrows:paramRows.length,hasNu:!!nu,
          visible:pbox.classList.contains('on'),
          w:(nu?Math.round(nu.getBoundingClientRect().width):null),
          type:nu?nu.type:null,
          inputmode:nu?nu.getAttribute('inputmode'):null,
          autocap:nu?nu.getAttribute('autocapitalize'):null,
          spell:nu?nu.getAttribute('spellcheck'):null,
          angType:ang?ang.type:null,
          light:bossLightState()};}"""

# 重新打开面板 + 找到 vsize 行的 nu（**每次操作前重来一遍** —— 整块 prows 会被重建，
# 之前拿到的 nu 引用就成了孤儿）。
RERENDER = """()=>{
  var B=paramBody;
  if(!B)return {ok:false};
  openParams(B,vO);
  var nu=null;
  for(var j=0;j<paramRows.length;j++)if(paramRows[j].spec.key==='vsize')nu=paramRows[j].nu;
  if(nu)nu.setAttribute('id','__vnu');
  return {ok:!!nu,visible:pbox.classList.contains('on')};}"""

RESET = """()=>{bossLightReset(true);return {light:bossLightState()};}"""

FALLBACK = """()=>{
  var nu=document.getElementById('__vnu');
  if(!nu)return {none:true};
  nu.value='c';
  nu.dispatchEvent(new Event('input',{bubbles:true}));
  return {none:false,light:bossLightState(),val:nu.value};}"""

LIGHT = """()=>({light:bossLightState(),bodyLight:!!(paramBody&&paramBody.vLight)})"""

NUMPATH = """()=>{
  var nu=document.getElementById('__vnu');
  if(!nu)return {none:true};
  nu.focus();
  nu.value='1234';
  nu.blur();                      // ★产品**没有** change 监听，数字框的写回挂在 blur 上
  return {none:false,v:paramV(paramBody,'vsize'),
          light:bossLightState(),
          expect:1234*(typeof PX_PER_M!=='undefined'?PX_PER_M:0)};}"""


def main():
    print("== _verify_r132_10u_vc  html=%s ==" % HTML)
    with Rig(HTML, viewport=(1400, 900)) as r:
        arm = r.build(ARM)
        r.tick(2)
        pg = r.page
        pg.mouse.move(760, 250)
        pg.mouse.down()
        for i in range(1, 9):
            pg.mouse.move(760 + 120 * i / 8.0, 250 + 150 * i / 8.0)
            pg.wait_for_timeout(16)
        pg.mouse.up()
        pg.wait_for_timeout(120)
        r.tick(6)

        op = r.probe(OPEN)
        chk("V0 前提：真拖出 W 体 ∧ 面板**真的打开了** ∧ 渲染出 vsize 行且框有宽度",
            arm.get("shape") == "rect" and not op.get("none") and op.get("hasNu")
            and op.get("visible") is True and op.get("nrows", 0) >= 2
            and (op.get("w") or 0) > 0,
            "arm=%s nrows=%s hasNu=%s visible=%s w=%s"
            % (arm, op.get("nrows"), op.get("hasNu"), op.get("visible"), op.get("w")))

        chk("V1 元素类型：vsize 行 type='text' ∧ inputmode='text' ∧ autocapitalize='off'"
            "（改前 type='number' ⇒ 手机数字键盘上够不到 c）",
            op.get("type") == "text" and op.get("inputmode") == "text"
            and op.get("autocap") == "off",
            "type=%s inputmode=%s autocap=%s spell=%s"
            % (op.get("type"), op.get("inputmode"), op.get("autocap"), op.get("spell")))

        r.probe(RESET)
        fb = r.probe(FALLBACK)
        chk("V2 兜底通道：value 里出现 c + input 事件 ⇒ 进光速态"
            "（改前没有 input 监听 ⇒ 这条红）",
            fb.get("none") is False and fb.get("light") is True and fb.get("val") == "",
            "fallback=%s" % (fb,))

        r.probe(RESET)
        r.probe(RERENDER)
        pg.focus("#__vnu")
        pg.keyboard.press("c")
        pg.wait_for_timeout(60)
        kbd = r.probe(LIGHT)
        chk("V3 桌面 keydown 通道不回归：focus + 真按 c ⇒ 进光速态",
            kbd.get("light") is True,
            "keydown=%s" % (kbd,))

        chk("V4 反例门：同一面板的 vang（角度）行仍是 type='number'（不许被连带改掉）",
            op.get("angType") == "number", "vang.type=%s" % op.get("angType"))

        r.probe(RESET)
        r.probe(RERENDER)
        np_ = r.probe(NUMPATH)
        chk("V5 数字通道不回归：'1234' + blur ⇒ vGive === 1234×PX_PER_M 且光速态退出",
            np_.get("none") is False
            and abs((np_.get("v") or 0) - (np_.get("expect") or -1)) < 1e-6
            and np_.get("light") is False,
            "num=%s" % (np_,))

        gerr = r.errors().get("err")
        chk("V6 全程无 pageerror / 无 rig err",
            gerr is None and not r.pageerrors,
            "rig_err=%s pageerr_n=%d" % (gerr, len(r.pageerrors)))

    print("\n=== 汇总 ===")
    nf = [x for x in R if not x[1]]
    for n, ok, d in R:
        print("  %-6s %s" % ("PASS" if ok else "FAIL", n))
    print("\npass=%d fail=%d" % (len(R) - len(nf), len(nf)))
    print("R132_10U_VC_ALL_OK: %s" % (len(nf) == 0))


main()
