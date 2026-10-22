# -*- coding: utf-8 -*-
"""给 `_reg_all.sh` 补 R132-10v 收尾注释（两条假红的定性 + 处理口径 + 新增变异体）。

★★`_reg_all.sh` 含 `\\` 续行且必须 **LF-only** ⇒ 一律字节级读写（`newline='\n'`），
  前后都断言「文件里没有 CR」。护栏只有 `bash -n`，跑完必须跑。
"""
import io

P = "_reg_all.sh"
ANCHOR = "# ★★2026-10-02 **R132-9o**（用户：「跷跷板…"

NEW = """# ★★2026-10-06 **R132-10v 收尾：两条假红（都是尺子过期，不是产品回归）** ——
#   ① `_verify_r130_rec.py` 的 **R6 判据过期**：用户⑤把时长上限从 90s 收到 **30s**（`REC_MS=30000`），
#      `REC_MAX` 由 5400 降级成**帧数硬兜底 3600**（=120fps×30s），而这条尺子还停在 5400 ⇒ 实测
#      `长度=3600 首帧t=2401` 判红 ⇒ **不是产品回归**。
#      ⇒ 判据拆两条：**R6a** 帧数兜底（写 6000 条再推 1 帧 ⇒ 只留 3600、首帧 ≥2400）；
#        **R6b** 时长上限（夹具只把 `REC.t0` 往回挪来模拟时间流逝 = 假时钟，**不碰被测语义**：
#        29.5s 仍在录、30.5s ⇒ 自动停止 + 提示「已录满 30 秒」，判的还是 `recTick` 那句时长门）。
#      ★泄漏面核查：`_verify_r132_10u_rec.py` 的 V1/V6 早已按 30s 口径改过 ⇒ 本次只有 R130 这条漏改。
#      ★顺带修 R2c 的**空帧保护**：原来直接读 `f.sp`，记录没起来时抛
#        `Cannot read properties of undefined` **把整支探针打断**（R4/R6/R7 一条都不跑）——
#        **探针绝不许抛异常**，缺帧 ⇒ 判红，不是崩。
#   ② `_diag_r108.py` 的 **S4 是夹具伪影**（连红 2 次，非偶发）：R132-10v 给产品加了
#      「**捕获阶段按本次事件坐标刷新 `pointer`**」的全局兜底 ⇒ 夹具那种「鼠标不动、
#      往 `#handle` 合成派发 pointerdown」的写法，事件的 clientX/Y 与真实鼠标位置**脱钩**，
#      产品照实读到合成坐标（a0 由 0 变 −1.6815），而期望值是按「鼠标停在哪」推的。
#      ★★★定性靠 A/B（`_tmp_rot_ab.py`：改前/改后 × 夹具/真实 四条同量）：
#        真实鼠标路径 **改前=改后逐位一致**（a0=−1.5708、lx,ly=(700,544)、末态 th=2.3562）
#        ⇒ **产品无回归**；回滚二分：10u_pre / 10v_pre / 10v-pre-touchptr 全 OK，
#        含全局捕获的 10v-pre-remark 起 FAIL ⇒ 红只在合成派发那条路径上。
#      ⇒ 重建夹具（**不是改产品、不是放宽阈值**）：改走**真实鼠标按下**（`mouse.move(手柄中心)`
#        + `mouse.down()`），基准角改读产品报出的 `grab.a0` 反推目标点；S4a 顺带加一条自检
#        「按下点 == 产品读到的 pointer」。★牙（`_tmp_teeth_r108_s4.py`，摘掉 `snapAngleDeg(raw,45)`）：
#        S4b 红（th=0.7036）而 S4a/S4c 不受影响 ⇒ 换了夹具没把牙换掉。
#   ★新增在册变异体 `_mut_r130_rec.py`（4 条；一条命令 ⇒ `MUT_R130_REC_ALL_OK: True`）：
#     M-A 摘掉 recbtn 的 click 监听 ⇒ 主红 {R1b,R3,R5}（+级联 {R2,R2b,R2c,R7}）；
#     M-B `recSnap` 的 `o.mu/o.e` 换源成 `mb.friction/mb.restitution` ⇒ 红 {R2b}；
#     M-C `REC_MAX`→1e9 ⇒ 红 {R6a}；M-D `REC_MS`→1e9 ⇒ 红 {R6b}。
#     真产品 13/13 绿；四个变异体各自**只**打中自己的红线（R4 / R6a / R6b 互不污染）。
#     ★补这条牙的原因：本守卫 docstring 一直写着 M-A/M-B/M-C，但**从来没有对应的变异体文件**
#       （`grep -rln _verify_r130_rec` 只命中守卫自己 + 本文件）⇒ 文档与事实不符，一并补齐。
"""

b = io.open(P, "rb").read()
assert b.count(b"\r") == 0, "改前 `_reg_all.sh` 里出现 CR —— 不动它，先查是谁写坏了"
t = b.decode("utf-8")
assert t.count(ANCHOR) == 1, "锚点命中 %d 处（期望 1）" % t.count(ANCHOR)
out = t.replace(ANCHOR, NEW + ANCHOR)
assert out != t and out.count(NEW) == 1
io.open(P, "w", encoding="utf-8", newline="\n").write(out)

b2 = io.open(P, "rb").read()
assert b2.count(b"\r") == 0, "写回后出现 CR —— 换行被翻译了"
print("字符 %d -> %d；CR=%d LF=%d" % (len(t), len(out), b2.count(b"\r"), b2.count(b"\n")))
