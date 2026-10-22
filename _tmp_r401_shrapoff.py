# -*- coding: utf-8 -*-
"""_tmp_r401_shrapoff.py —— 验证 R132-10k 碎片落点是否在屏幕内。

测量：
1. 碎片飞行过程中 off-screen 的样本比例（x<0 / x>W / y<0）
2. x 范围、最高点 y（确认不超出屏幕顶部）
3. 当前 BOSS 相位
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rig import Rig  # noqa: E402

HTML = sys.argv[1] if len(sys.argv) > 1 else "boss_tune.html"


def main():
    print("=" * 80)
    print("_tmp_r401_shrapoff — 验证碎片落点是否在屏幕内")
    print("=" * 80)
    with Rig(html=HTML, viewport=(1400, 900)) as r:
        pg = r.page
        # boot 用 setTimeout（真实墙钟），等 2s
        pg.wait_for_timeout(2500)
        bo = pg.evaluate(
            "(()=>{return {ph:(typeof BOSS!=='undefined'&&BOSS)?BOSS.ph:null,"
            "err:window.__btuneErr||null, chars:(BOSS&&BOSS.chars)?BOSS.chars.length:0};})()"
        )
        print("[boot] BOSS.ph=%s err=%s chars=%d" % (bo["ph"], bo["err"], bo["chars"]))
        if not bo["ph"]:
            print("FAIL: BOSS 未启动")
            return

        # 推进 repel→rise→shake→shrapnel
        for batch in range(40):
            r.tick(20)
            st = pg.evaluate(
                "(()=>{return {ph:BOSS?BOSS.ph:null, "
                "frags:document.querySelectorAll('.bossfrag').length};})()"
            )
            print("  batch %2d: ph=%-10s frags=%d" % (batch, st["ph"], st["frags"]))
            if st["ph"] in ("shrapnel", "assemble", "platform", "fade"):
                break

        W = pg.evaluate("(()=>window.innerWidth)()")
        H = pg.evaluate("(()=>window.innerHeight)()")
        print("\n[sample] viewport=%dx%d, 采样 220 帧碎片位置" % (W, H))

        off_total = 0
        sample_total = 0
        min_x = 99999.0
        max_x = -1.0
        min_y = 99999.0  # 最高点（y 最小）
        off_left = 0
        off_right = 0
        off_top = 0
        max_frags = 0

        for i in range(220):
            r.tick(1)
            pts = pg.evaluate(
                "(()=>{var fr=document.querySelectorAll('.bossfrag');"
                "var out=[];for(var i=0;i<fr.length;i++){"
                "var r=fr[i].getBoundingClientRect();"
                "if(r.width>0)out.push([r.left+r.width/2,r.top+r.height/2]);}"
                "return out;})()"
            )
            if len(pts) > max_frags:
                max_frags = len(pts)
            for p in pts:
                sample_total += 1
                x, y = float(p[0]), float(p[1])
                if x < 0 or x > W or y < 0:
                    off_total += 1
                    if x < 0:
                        off_left += 1
                    if x > W:
                        off_right += 1
                    if y < 0:
                        off_top += 1
                if x < min_x:
                    min_x = x
                if x > max_x:
                    max_x = x
                if y < min_y:
                    min_y = y

        ph = pg.evaluate("(()=>BOSS?BOSS.ph:null)()")
        print("\n[result]")
        print("  phase after sampling: %s" % ph)
        print("  max concurrent frags: %d" % max_frags)
        print("  total position samples: %d" % sample_total)
        if sample_total:
            pct = 100.0 * off_total / sample_total
            print("  off-screen samples: %d (%.2f%%)" % (off_total, pct))
            print("    off-left(x<0):   %d" % off_left)
            print("    off-right(x>W):  %d" % off_right)
            print("    off-top(y<0):    %d" % off_top)
        print("  x range: [%.1f, %.1f]  screen [0, %d]" % (min_x, max_x, W))
        print("  min y (highest point): %.1f  screen top=0" % min_y)
        # 判定
        ok = (off_total == 0) or (sample_total and 100.0 * off_total / sample_total < 5.0)
        print("\n  %s: 碎片基本在屏幕内" % ("PASS" if ok else "CHECK"))


main()
