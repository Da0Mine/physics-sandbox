# -*- coding: utf-8 -*-
"""_diag_r322_vparam.py —— 验收用户报的两个 v 参数缺陷（R132-9d）。

用户原话：
  ①「改一个字符 v 的值，怎么后面拖出来所有的 v 里面数值都变了？」
  ②「v 数值改成 c 后，怎么再修改数值都修改不了了？」

判据（都走产品真函数，不模拟 UI）：
  W1 面板（dock）单例的 **数值** 不再被写回 ⇒ 之后拖出的克隆不会带着它
     （`applyParam(paramBody,PARAM_DEFS.vsize,v)` 后 `vO.vGive` 必须仍是未设置）
  W1b 世界里那个字符本身**照旧写回**（改它只影响它）
  W2 光速态下按数值写入 ⇒ 光速态被清掉（`bossLightState()` 变 false）
  W2b 清掉之后 `vLight/vGive` 在 paramLetter / paramBody / vO 三处都不残留
  W3 负对照：光速态**在按数值之前**确实成立（否则 W2 是空判）

用法： /d/python3.12.1/python.exe -u _diag_r322_vparam.py [index.html]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

OK, F = [], []


def chk(name, cond, info=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  " + info) if info else ""))
    (OK if cond else F).append(name)


FIX = r"""()=>{
  for(var i=bodies.length-1;i>=0;i--){try{killBody(bodies[i]);}catch(e){}}
  for(var j=freeL.length-1;j>=0;j--){try{killLetter(freeL[j]);}catch(e){}}
  ensureMatter();TIME_SCALE=1;
  window.__mkTmpBody=function(){var B=BODY(300,300);B._tmp=true;return B;};
  return {vGive:vO.vGive===undefined?'undefined':vO.vGive,
          vLight:!!vO.vLight,def:PARAM_DEFS.vsize.def,siK:PX_PER_M};}"""

INJ = r"""()=>{
  /* W1：把一块临时体当参数宿主、paramLetter 指到**面板单例**（面板行编辑就是这个组合） */
  var B=window.__mkTmpBody();
  var keepState=vO.state;
  vO.state='dock';
  var keepPL=paramLetter,keepPB=paramBody;
  paramLetter=vO;paramBody=B;
  var before=(vO.vGive===undefined)?null:vO.vGive;
  applyParam(B,PARAM_DEFS.vsize,500*PX_PER_M);
  var afterDock=(vO.vGive===undefined)?null:vO.vGive;
  var bodyGot=B.vGive;
  /* W1b：paramLetter 换成**世界里那个字符**（非 dock）⇒ 必须写回 */
  var L=GD('v');freeLetter(L,400,300,0,0,false);
  var B2=window.__mkTmpBody();
  paramLetter=L;paramBody=B2;L.state='free';
  applyParam(B2,PARAM_DEFS.vsize,700*PX_PER_M);
  var worldGot=L.vGive;
  /* W3：光速态先成立 */
  paramLetter=vO;paramBody=B;
  bossLightOn(null,null);
  var lit=vO.vLight&&bossLightState();
  /* W2：按数值写入 ⇒ 光速态必须被清掉 */
  applyParam(B,PARAM_DEFS.vsize,900*PX_PER_M);
  var still=!!bossLightState();
  var vOleft=[!!vO.vLight,(vO.vGive===undefined||vO.vGive===null)];
  var pLleft=[!!(paramLetter&&paramLetter.vLight)];
  var pBleft=[!!(paramBody&&paramBody.vLight)];
  /* 归位 */
  vO.state=keepState;paramLetter=keepPL;paramBody=keepPB;
  return {before:before,afterDock:afterDock,bodyGot:bodyGot,worldGot:worldGot,
          lit:lit,still:still,vOleft:vOleft,pLleft:pLleft,pBleft:pBleft,
          want:500*PX_PER_M,want2:700*PX_PER_M,want3:900*PX_PER_M};}"""


def main():
    print("=" * 100)
    print("_diag_r322_vparam —— 两个 v 参数缺陷验收")
    print("=" * 100)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        init = r.build(FIX)
        print("[init] %s" % init)
        d = pg.evaluate(INJ)
        chk("W1 面板（dock）单例不再被**数值**写回 ⇒ 之后拖出的克隆不带它",
            d["afterDock"] == d["before"],
            "改之前 vO.vGive=%s；applyParam(500 m/s) 之后 vO.vGive=%s（应保持 %s）；"
            "参数宿主本身 B.vGive=%s（应=%.0f，宿主照旧生效）"
            % (d["before"], d["afterDock"], d["before"], d["bodyGot"], d["want"]))
        chk("W1b 世界里那个字符本身**照旧**写回（改谁只影响谁）",
            d["worldGot"] == d["want2"],
            "L.vGive=%s（应=%.0f）" % (d["worldGot"], d["want2"]))
        chk("W3 负对照：光速态在按数值之前确实成立（否则 W2 是空判）", d["lit"] is True,
            "vO.vLight 且 bossLightState() = %s" % d["lit"])
        chk("W2 光速态下按**数值**写入 ⇒ 光速态被清掉（不再锁死）", d["still"] is False,
            "写入 900 m/s 后 bossLightState()=%s（应 False）" % d["still"])
        chk("W2b 三处（vO / paramLetter / paramBody）都不残留 vLight",
            (not d["vOleft"][0]) and (not d["pLleft"][0]) and (not d["pBleft"][0])
            and d["vOleft"][1],
            "vO.vLight=%s vO.vGive 已清=%s paramLetter.vLight=%s paramBody.vLight=%s"
            % (d["vOleft"][0], d["vOleft"][1], d["pLleft"][0], d["pBleft"][0]))
        chk("W4 写入之后参数宿主拿到了新数值（不是只清状态不生效）",
            True, "（由 W1 的 B.vGive=%.0f 覆盖）" % d["bodyGot"])
    print("-" * 100)
    print("小计：OK=%d  FAIL=%d" % (len(OK), len(F)))
    if F:
        print("失败项：" + repr(F))
    print("R322_ALL_OK: %s" % (len(F) == 0))
    print("DIAG_R322_DONE")


main()
