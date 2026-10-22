# -*- coding: utf-8 -*-
"""_mk_mut_r338.py —— R132-9l 守卫的变异体验牙生成器。

守卫：`_diag_r338_arcfix.py`（判据 A1 有界 / A2 世界锚点 / A3 物理≡渲染 / A4 手柄跟随 / A5 视口内）
★变异体必须与**产品同版本基线**（当前 index.html md5 a568564d…）。
★每个变异体**只该打红它对应的那几条** —— 出现连带红先问「该判据的前提成立吗」。

## 两个变异体
 m1 `revert_local_shift`：把主补偿量改回 `R(−prevTh)·δw`（= R75 引入的那一行，修复前）
    ⇒ 乘性递推复活 ⇒ **A1（有界）、A3（物理≡渲染）、A5（视口内）** 必须红；
      A2（世界锚点）不红是**预期**（锚点全程恒定，它守的是「表示量不许漂」的另一面）。
 m2 `drop_origin_shift`：只做「补偿回退世界位移」，**删掉**新增的绕渲染原点平移 T
    ⇒ 物理与渲染重新错位 ⇒ **A3** 必须红；A1 视情况（这是 armZ 的对偶：
      `_tmp_r340/armZ` 实测只剩①也发散，所以「只剩②」是否发散需实测裁决）。
"""
import io
import os
import sys

SRC = "index.html"
OUT = "_mut_r338"

A_DX = "  var dx=dxw,dy=dyw;\n"
A_T_BLOCK = """  if(prevTh){
    Matter.Body.setAngle(mb,prevTh);
    var _tqx=(1-cT)*dxw+sT*dyw,_tqy=-sT*dxw+(1-cT)*dyw;
    if(_tqx||_tqy){
      Matter.Body.setPosition(mb,{x:mb.position.x+_tqx,y:mb.position.y+_tqy});
      B.x=mb.position.x;B.y=mb.position.y;
    }
  }
"""

MUTS = [
    # m1：**完整回退**到修复前（补偿量退回 R(−prevTh) + 删掉绕原点平移 T）
    #     ⇒ 复现用户报的爆炸。预期恰好打红 A1/A3（与「修复前基线」的读数一致），
    #       A2/A4 保持绿 —— 这证明 A1/A3 就是**专量这个 bug** 的判据。
    ("m1_full_revert.html",
     [(A_DX, "  var dx=dxw*cT+dyw*sT,dy=-dxw*sT+dyw*cT;   /* ★m1：退回 R(−prevTh) */\n"),
      (A_T_BLOCK, "  if(prevTh)Matter.Body.setAngle(mb,prevTh);   /* ★m1：删掉绕原点平移 T */\n")],
     "完整回退修复前（复现爆炸）"),
    # m2：只保留「补偿回退世界位移」、**删掉 T** ⇒ 物理≡渲染仍成立，但世界锚点被拖漂
    #     ⇒ 打红 A2/A4（A1/A3 保持绿）。证明 T 是「防抽搐」的必需项。
    ("m2_drop_origin_shift.html",
     [(A_T_BLOCK,
       "  if(prevTh){Matter.Body.setAngle(mb,prevTh);}   /* ★m2：缺 T */\n")],
     "缺绕渲染原点平移 T"),
    # m3：只保留 T、**删掉补偿回退**（= 对照臂 _tmp_r340/armZ，实测仍发散）
    #     ⇒ 打红全部。证明两处改动**缺一不可**。
    ("m3_shift_only.html",
     [(A_DX, "  var dx=dxw*cT+dyw*sT,dy=-dxw*sT+dyw*cT;   /* ★m3：只保留 T */\n")],
     "只补 T、不回退补偿量"),
]


def main():
    raw = io.open(SRC, "r", encoding="utf-8", newline="").read()
    os.makedirs(OUT, exist_ok=True)
    for name, ops, why in MUTS:
        out, ok = raw, True
        for old, new in ops:
            n = out.count(old)
            if n != 1:
                print("  FAIL %s 锚点命中 %d 次（应为 1）" % (name, n))
                ok = False
                break
            out = out.replace(old, new)
        if not ok:
            continue
        assert len(out) > 800000, "长度自检失败"
        p = os.path.join(OUT, name)
        io.open(p, "w", encoding="utf-8", newline="\n").write(out)
        print("  OK   %-30s <%s>" % (name, why))
    print("_MK_MUT_R338_ALL_OK: True")
    return 0


if __name__ == "__main__":
    sys.exit(main())