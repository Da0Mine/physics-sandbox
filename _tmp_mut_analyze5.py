# -*- coding: utf-8 -*-
"""_tmp_mut_analyze5.py —— 解析 _mut_r280/RESULT5.txt：每个变异体打红了哪些判据。

纪律：变异体必须**只打该打的判据**（0 连带），否则说明尺子有假红或变异不干净。
用法： /d/python3.12.1/python.exe _tmp_mut_analyze5.py
"""
import io
import re

P = "_mut_r280/RESULT5.txt"
raw = io.open(P, "rb").read()
if raw.count(b"\x00"):
    print("!! 文件含 %d 个 NUL 字节 ⇒ 解析不可信（并发写？）" % raw.count(b"\x00"))
    raise SystemExit(1)

txt = raw.decode("utf-8", "replace")
blocks = re.split(r"={20} (m[0-9a-z_]+) ={20}", txt)
# blocks = [前言, name1, body1, name2, body2, ...]
EXPECT = {
    # m1 只改**布局里的 R.ph 用量**（sin(...+R.ph) → +0），产品字段 BOSS.rows[].ph 仍是随机的
    # ⇒ A13（读产品字段）绿、A13b（行为反解）红 —— 这正是两条判断"各司其职"的干净分化。
    "m1_phase": ["A13b"],
    "m2_hold": ["A15"],
    # R132-9d：滚动被取消 ⇒ m3 改成"式子长度不自适应" ⇒ 同时打红长度口径的两条。
    # 长度这条被 A12b（总长口径）与 A25（等间隙铺满口径）与 A31（居中那一条里也含总长）三条
    # 各自独立地量到 —— 不是连带，是同一属性被三条守（各自还守别的东西）。
    "m3_scroll": ["A12b", "A31", "A25"],
    "m4_half": ["A14"],
    "m5_stray": ["A5b", "A20"],
    # R132-9c：Ek 被表达式吸收 ⇒ A23（旧「Ek 与首行不重叠」）已改口径为「平台不出屏」，
    # 这条变异体现在只该打「Ek 没被吸收」这一件事 = A21。
    "m6_ekkill": ["A21"],
    "m7_scale": ["A24"],
    "m8_nofracbar": ["A26"],
    "m9_barnopop": ["A27"],
    "m10_slotnocent": ["A28"],
    "m11_nomenubar": ["A29"],
    # R132-9d：静态布局下"同项出现在两行"不再发生（A30 已随无限条带一起退休）⇒ 只红 A12。
    # 行间相位关系被破坏后，跨行界的那一项不再"两行各半" ⇒ A30 的 pairs>0 也不成立。
    "m12_rowphase": ["A12", "A30"],
    "m13_anchor": ["A31"],
    "m15_barjitter": ["A32"],
    "m16_order": ["A26", "A33"],
}
print("=" * 110)
print("变异体验牙分析（RESULT5.txt）")
print("=" * 110)
allok = True
for i in range(1, len(blocks), 2):
    name = blocks[i]
    body = blocks[i + 1]
    fails = re.findall(r"^  FAIL (.*)$", body, re.M)
    nameonly = [f.split(" ")[0] + " " for f in fails]
    okline = re.search(r"R280_ALL_OK: (\w+)", body)
    ok = okline.group(1) if okline else "?"
    exp = EXPECT.get(name, [])
    # 判据名归一：FAIL 行以 "A12 ★..." 或 "A26 ★..." 开头
    got = [f.split()[0] for f in fails]
    expn = [e.strip() for e in exp]
    hit = (got == expn)
    allok = allok and (ok == "False") and hit
    print("%-16s R280_ALL_OK=%-5s  打红=%s" % (name, ok, got))
    if not hit:
        print("                 ！期望 %s（只打该打的）" % expn)
print("-" * 110)
print("MUT_ANALYZE5_ALL_OK: %s" % allok)
