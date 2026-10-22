# -*- coding: utf-8 -*-
"""_probe_r101.py —— R101 轮（杆贴地抖动 / 传送带箭头·角度·中间横线 / 器件图标 / 光滑铰链 + 轻绳）
的**整轮探针**。

一轮一个整轮探针、**只启动一次浏览器**：以前是「一条需求一个文件」，光启动浏览器就要 9 次，
这是用户抱怨「每次搞一次都得几十分钟」的主因之一（见 `_reg_all.sh` 头部的说明）。

组体**不在这里复制第二份** —— 全部 import 自本轮的 diag 尺子（与
`_probe_r100.py` 的 `from _diag_r100d_rodlink import rodlink_group` 同款做法）。
那些 diag 文件仍可独立运行（自己的 `main()` 会开 Suite 再调组体），变异测试照旧打它们。

  组 A  R101①  轻质杆平放在地面**不再**高频抖动 / 蹦床       <- _diag_r101a_rodflat.py  rodflat_group
  组 B  R101②  带面抓力 τ ⇒ 被带走的物件速度与带速对齐        <- _diag_r101e_grip.py     grip_group
  组 C  R101④  传送带绘制里中间那条横线已删（canvas 子路径）  <- _diag_r101f_beltline.py beltline_group
  组 D  R101③  带子角度：旋转手柄 45° 吸附 + 参数面板角度行   <- _diag_r101g_beltrot.py  beltrot_group
  组 E  R101⑦  光滑铰链（双边、光滑）+ 轻绳（单边、不可伸长） <- _diag_r101h_devices.py devices_group

  组 F  R101⑤⑥ 器件图标（杆两端改小圆 / 传送带上加方块）—— **外观，没有诚实的机器判据**
        （见 INVARIANTS §30.2：不为审美判断伪造判据）。这里只**大声**报告「已按约定交给
        1× 截图 + NEAREST 放大 + 人眼」，计数进 skipped 而**不**假装断言。
        「chip 在不在、尺寸对不对」由 `_probe_r100.py` 组 C 用 DEVICES 表一一对应来卡
        （那是可判的：DOM 产物），与本组的「好不好看」是两件事。

用法：python _probe_r101.py [html]
       （sys.argv[1] = 基线 html；变异测试靠它把尺子跑在被改坏的副本上）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _harness import Suite                                    # noqa: E402
from _diag_r101a_rodflat import rodflat_group                 # noqa: E402
from _diag_r101e_grip import grip_group                       # noqa: E402
from _diag_r101f_beltline import beltline_group               # noqa: E402
from _diag_r101g_beltrot import beltrot_group                 # noqa: E402
from _diag_r101h_devices import devices_group                 # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".html") else "index.html"
print("R101 整轮探针  基线 = %s" % HTML)


def main(viewport=(1400, 900), html=None):
    with Suite(viewport=viewport, html=html or HTML) as s:
        pg = s.page
        pg.goto(s.url)
        pg.wait_for_timeout(900)

        print("\n############ 组 A  R101① 杆平放不抖（地面口径唯一真源 ROD_HH）############")
        rodflat_group(s, pg)

        print("\n############ 组 B  R101② 带面抓力 τ ⇒ 货的速度与带速对齐 ############")
        grip_group(s, pg)

        print("\n############ 组 C  R101④ 传送带中间那条横线已删 ############")
        beltline_group(s, pg)

        print("\n############ 组 D  R101③ 带子角度（手柄 45° 吸附 + 参数行）############")
        beltrot_group(s, pg)

        print("\n############ 组 E  R101⑦ 光滑铰链 + 轻绳 ############")
        devices_group(s, pg)

        print("\n############ 组 F  R101⑤⑥ 器件图标（外观）############")
        s.skip("F  R101⑤⑥ 器件图标的外观（杆=两端小圆 / 带=上面一个方块）",
               "外观没有诚实的机器判据（§30.2），按约定交给 1× 截图 + NEAREST 放大 + 人眼；"
               "chip 的存在性与 30px 尺寸由 _probe_r100.py 组 C 用 DEVICES 表一一对应来卡")
        s.skip_report()

    return not s.failed


if __name__ == "__main__":
    ok = main()
    print("R101_ALL_OK: %s" % ok)
