_mut_r57 —— _verify_r57.py / 57-4a 的变异体（2026-10-04）

## mut_parasitic.html
改一处：index.html 4531 行

    旧: var f=clamp(keff*(dEff-B.len)+springDamp(B,h0,h1)*vrel,-fmax,fmax);
    新: var f=clamp(...)+1.2;   /* MUT_r57: 寄生净力 +1.2 */

含义：给弹簧**在任何形变量下**都加一个常量 1.2 的净力（原长时本该为 0）。
期望：57-4a「原长无净力」应当变红。

## 实测结果（★ 结论：原判据**抓不到**这个变异体）
    python _verify_r57.py _mut_r57/mut_parasitic.html   → 3 次全绿（宿主 x 极差 0.14~0.89px）

原因：原判据的真原长窗口只有 3~4 帧（≈50ms），而 a = f/m = 1.2px/s²
在 50ms 内只产生 0.0015px 位移 —— **窗口太短，任何力都量不出来**。
⇒ 这就是「改前也绿、改了也绿」= 尺子失效。

## 处置（见 _verify_r57.py 里 57-4a 的长注释）
尺子重造四次全失败（锚偏移/力模长/中位数分离/静止窗口，逐条实测记录在注释里），
最终**恢复原判据 + 加前提门**（`|cur−L₀|≤1` 不满足记 SKIP），
该规格的独立验证改由 `_tmp_r57_energy.py` 承担（已通过）。

## ★ 运行注意
- 本目录的 html 直接跑就行（`_verify_r57.py` **不** import `_rig`，无模块路径问题）。
- 但若把变异体用于**要 import `_rig` 的探针**（如 `_diag_r280.py`），必须复制到**项目根目录**跑，
  否则 `ModuleNotFoundError: No module named '_rig'`。
