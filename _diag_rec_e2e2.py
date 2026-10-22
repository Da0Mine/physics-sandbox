"""_diag_rec_e2e2.py —— 只读：录屏通道**对「杆 + 弹簧」记全了没有**。

上一轮（_diag_rec_e2e.py）验的是通道骨架（init/env/30s 收尾/导出），但画布是空的、
一个器件都没录到 ⇒ 没有回答「杆/弹簧到底被记成什么样」。

本轮：用产品自己的器件构造函数 placeDevice() 造出「弹簧 + 杆」，再用**真实鼠标**把杆拖走
一段明显距离，然后直接取 recPayload() 逐帧比对：
  · 杆（T）/弹簧（S）在 `bs` 里有没有条目、带哪些字段；
  · ★关键：物体位移几百 px 时，它的 vx/vy 是不是仍然恒 0
    （若是 ⇒ 录屏无法区分「被物理推飞」与「被直接写位置」，正是 1791086366554 的卡点）。
"""
import io
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file:///' + os.path.join(HERE, 'index.html').replace('\\', '/')
OUT = []


def say(s):
    print(s)
    OUT.append(s)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 1600, 'height': 1000}, accept_downloads=True)
    pg = ctx.new_page()
    pg.goto(PAGE, wait_until='load', timeout=180000)
    pg.wait_for_function('() => typeof placeDevice === "function"', timeout=60000)
    pg.wait_for_timeout(1500)

    say('=== ① 造器件：弹簧 + 杆 ===')
    made = pg.evaluate("""() => {
        const r1 = placeDevice('spring', 420, 260);
        const r2 = placeDevice('rod', 420, 420);
        return {n: bodies.length,
                list: bodies.map((x,i) => ({i:i, k:x.kind||'?', mb:!!x.mb,
                         hinge:!!x.hinge, rope:!!x.rope, x:Math.round(x.x), y:Math.round(x.y),
                         len:x.len})),
                r1: r1 ? {k:r1.kind, len:r1.len, i:bodies.indexOf(r1)} : null,
                r2: r2 ? {k:r2.kind, len:r2.len, i:bodies.indexOf(r2)} : null,
                rect: (() => {const r = cv.getBoundingClientRect();
                              return {x:r.x, y:r.y, w:r.width, h:r.height};})(),
                cvsz: [cv.width, cv.height]};
    }""")
    say('  bodies=%s' % made['n'])
    for o in made['list']:
        say('   #%s kind=%s mb=%s hinge=%s rope=%s (%s,%s) len=%s' % (
            o['i'], o['k'], o['mb'], o['hinge'], o['rope'], o['x'], o['y'], o['len']))
    say('  画布 backing=%s  CSS rect=%s' % (made['cvsz'], made['rect']))

    sc = made['rect']['w'] / made['cvsz'][0] if made['cvsz'][0] else 1.0

    def scr(cx, cy):
        return (made['rect']['x'] + cx * sc, made['rect']['y'] + cy * sc)

    rod = next((o for o in made['list'] if o['k'] == 'T'), None)
    spg = next((o for o in made['list'] if o['k'] == 'S'), None)
    say('  杆=%s  弹簧=%s' % (rod, spg))
    say('=== ② recStart() + 真实鼠标把杆拖走 ===')
    pg.evaluate('() => { recStart(); }')
    pg.wait_for_timeout(300)
    p0 = scr(rod['x'] if rod else 420, rod['y'] if rod else 420)
    pg.mouse.move(*p0)
    pg.mouse.down()
    for i in range(20):
        pg.mouse.move(p0[0] + 8 * (i + 1), p0[1] - 6 * (i + 1))
        pg.wait_for_timeout(50)
    pg.mouse.up()
    pg.wait_for_timeout(600)

    say('=== ③ 直接取 recPayload() 逐帧核对 ===')
    pl = pg.evaluate("""() => { recStop(); return recPayload(); }""")
    init = pl.get('init') or {}
    say('  v=%s env.ver=%s initT=%s dropped=%s' % (
        pl.get('v'), (pl.get('env') or {}).get('ver'), pl.get('initT'), pl.get('dropped')))
    say('  init.bs=%s' % len(init.get('bs', [])))
    for o in init.get('bs', []):
        say('   init #%s kind=%s keys=%s' % (o.get('i'), o.get('k'), sorted(o.keys())))
    say('  init.sp=%s' % [(o.get('i'), o.get('len'), o.get('ks')) for o in init.get('sp', [])])
    say('  init.fl=%s' % len(init.get('fl', [])))

    fr = pl.get('frames', [])
    say('  frames=%s events=%s' % (len(fr), len(pl.get('events', []))))
    if not fr:
        say('  **没有帧**')
    else:
        say('  逐帧键=%s' % sorted(fr[0].keys()))
        ids = sorted(set(o.get('i') for f in fr for o in f.get('bs', [])))
        say('  帧里出现过的体索引=%s' % ids)
        # 每个体的位移与最大速度
        for i in ids:
            xs, ys, vs = [], [], []
            for f in fr:
                for o in f.get('bs', []):
                    if o.get('i') != i:
                        continue
                    xs.append(o.get('x'))
                    ys.append(o.get('y'))
                    vs.append(max(abs(o.get('vx') or 0), abs(o.get('vy') or 0)))
            if not xs:
                continue
            dx = max(xs) - min(xs)
            dy = max(ys) - min(ys)
            say('   #%s kind=%s  位移 |Δx|=%.1f |Δy|=%.1f px   ★全段 max|v|=%.3f px/s' % (
                i, next((o.get('k') for f in fr for o in f.get('bs', []) if o.get('i') == i), '?'),
                dx, dy, max(vs) if vs else -1))
        # 弹簧（sp 通道）
        sps = sorted(set(o.get('i') for f in fr for o in f.get('sp', [])))
        for i in sps:
            e0s, e1s = [], []
            for f in fr:
                for o in f.get('sp', []):
                    if o.get('i') == i:
                        e0s.append(o.get('e0'))
                        e1s.append(o.get('e1'))
            if e0s:
                say('   sp#%s  e0 位移 |Δx|=%.1f |Δy|=%.1f · e1 位移 |Δx|=%.1f |Δy|=%.1f' % (
                    i,
                    max(p[0] for p in e0s) - min(p[0] for p in e0s),
                    max(p[1] for p in e0s) - min(p[1] for p in e0s),
                    max(p[0] for p in e1s) - min(p[0] for p in e1s),
                    max(p[1] for p in e1s) - min(p[1] for p in e1s)))

    b.close()

with io.open(os.path.join(HERE, '_diag_rec_e2e2.log'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(OUT) + '\n')
print('\nDIAG_REC_E2E2_DONE')
