"""_diag_rec_e2e.py —— 只读：验证「现在的 bug 记录是否可以正确记录了」。

做法：拿**产品本体** index.html 真跑一遍完整录屏通道，不看代码猜：
  ① 初始 bodies / 常量（REC_APP_VER / REC_MS / REC_MAX）实读；
  ② recStart() 后用**真实鼠标**在画布上拖 1.2 秒（合成事件不算数）；
  ③ 中途实读 REC.on / REC.init / frames / events（证明起点快照与逐帧都在攒）；
  ④ 静置到 31s，实读 REC.on（应为 false = 30 秒自动收尾）与 dropped；
  ⑤ 走**真实导出通道** recDump()（Blob + a[download]），捕获下载文件并解析。

★ 只读产品：不改 index.html、不写产品状态；下载文件落在本目录 _rec_e2e_*.json。
"""
import io
import json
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
    pg.wait_for_function('() => typeof recStart === "function" && typeof recPayload === "function"',
                         timeout=60000)
    pg.wait_for_timeout(1500)

    say('=== ① 初始状态（产品自报）===')
    ini = pg.evaluate("""() => ({
        appVer: (typeof REC_APP_VER !== 'undefined') ? REC_APP_VER : null,
        recMs: (typeof REC_MS !== 'undefined') ? REC_MS : null,
        recMax: (typeof REC_MAX !== 'undefined') ? REC_MAX : null,
        nBodies: (window.bodies || []).length,
        kinds: (window.bodies || []).map(x => (x.kind || '?') + (x.mb ? '(mb)' : '(-)')),
        nFree: (window.freeL || []).length,
        cv: window.cv ? [cv.width, cv.height] : null
    })""")
    say('  REC_APP_VER=%s  REC_MS=%s  REC_MAX=%s' % (ini['appVer'], ini['recMs'], ini['recMax']))
    say('  画布=%s  bodies=%s  kinds=%s  自由字符=%s' % (
        ini['cv'], ini['nBodies'], ini['kinds'], ini['nFree']))

    say('=== ② recStart() + 真实鼠标拖拽 ===')
    pg.evaluate('() => { recStart(); }')
    pg.wait_for_timeout(300)
    st = pg.evaluate("""() => ({on: REC.on, init: !!REC.init,
        initBs: (REC.init && REC.init.bs) ? REC.init.bs.length : -1,
        initSp: (REC.init && REC.init.sp) ? REC.init.sp.length : -1,
        initPtsF: (REC.init && REC.init.bs) ? REC.init.bs.filter(o => o.ptsF).length : -1,
        initMem: (REC.init && REC.init.bs) ? REC.init.bs.filter(o => o.mem).length : -1,
        frames: REC.frames.length, events: REC.events.length})""")
    say('  录制中 on=%s · REC.init=' % st['on'] + ('有（bs=%s / sp=%s / 带ptsF=%s / 带mem=%s）'
        % (st['initBs'], st['initSp'], st['initPtsF'], st['initMem']) if st['init'] else '**无**'))

    box = pg.evaluate("""() => { const r = document.getElementById('cv').getBoundingClientRect();
        return {x: r.x, y: r.y, w: r.width, h: r.height}; }""")
    x0 = box['x'] + box['w'] * 0.55
    y0 = box['y'] + box['h'] * 0.45
    pg.mouse.move(x0, y0)
    pg.mouse.down()
    for i in range(24):
        pg.mouse.move(x0 - 6 * i, y0 - 3 * i)
        pg.wait_for_timeout(50)
    pg.mouse.up()
    say('  真实拖拽：24 步 × 50ms（(%d,%d) 起）' % (x0, y0))

    pg.wait_for_timeout(2000)
    st2 = pg.evaluate("""() => ({on: REC.on, frames: REC.frames.length,
        events: REC.events.length, evTy: REC.events.map(e => e.ty),
        f0keys: REC.frames.length ? Object.keys(REC.frames[0]) : []})""")
    say('  +2s：on=%s frames=%s events=%s' % (st2['on'], st2['frames'], st2['events']))
    say('  事件类型=%s' % (sorted(set(st2['evTy']))))
    say('  逐帧键=%s' % st2['f0keys'])

    say('=== ③ 等到 31s（验 30 秒自动收尾）===')
    pg.wait_for_timeout(30000)
    st3 = pg.evaluate("""() => ({on: REC.on, frames: REC.frames.length,
        events: REC.events.length, drop: REC.drop,
        note: (document.getElementById('recnote') || {}).textContent})""")
    say('  +31s：on=%s frames=%s（REC_MAX=%s）dropped=%s' % (
        st3['on'], st3['frames'], ini['recMax'], st3['drop']))
    say('  提示文案=%s' % (st3['note'] or '')[:90])

    say('=== ④ 走真实导出通道 recDump() ===')
    fn = None
    try:
        with pg.expect_download(timeout=30000) as di:
            pg.evaluate('() => { recDump(); }')
        dl = di.value
        fn = os.path.join(HERE, '_rec_e2e_%s' % dl.suggested_filename)
        dl.save_as(fn)
        say('  下载成功：%s' % os.path.basename(fn))
    except Exception as e:
        say('  **下载失败**：%s' % e)

    if fn and os.path.exists(fn):
        d = json.load(io.open(fn, encoding='utf-8'))
        rec = d.get('rec', d)
        env = rec.get('env') or {}
        say('=== ⑤ 解析导出文件 ===')
        say('  顶层键=%s' % sorted(d.keys()))
        say('  v=%s kind=%s savedAt=%s' % (d.get('v'), d.get('kind'), d.get('savedAt')))
        say('  env.ver=%s env.ms=%s env.dpr=%s env.ui=%s env.tool=%s env.nb=%s env.wb=%s' % (
            env.get('ver'), env.get('ms'), env.get('dpr'), env.get('ui'),
            env.get('tool'), env.get('nb'), env.get('wb')))
        init = rec.get('init')
        say('  init=%s  (bs=%s / sp=%s / fl=%s)' % (
            '有' if init else '**无**',
            len(init.get('bs', [])) if init else -1,
            len(init.get('sp', [])) if init else -1,
            len(init.get('fl', [])) if init else -1))
        if init:
            say('  init.bs 逐体：' + ' | '.join(
                'i%s/%s%s%s%s%s' % (o.get('i'), o.get('k'),
                                    '/ptsF' if o.get('ptsF') else '',
                                    '/mem=' + str(o.get('mem')) if o.get('mem') else '',
                                    '/mMul' if o.get('mMul') is not None else '',
                                    '/rad' if o.get('rad') is not None else '')
                for o in init['bs']))
        say('  frames=%s events=%s dropped=%s initT=%s' % (
            len(rec.get('frames', [])), len(rec.get('events', [])),
            rec.get('dropped'), rec.get('initT')))
        fr = rec.get('frames', [])
        if fr:
            say('  末帧键=%s' % sorted(fr[-1].keys()))
            ts = [f.get('t') for f in fr if isinstance(f.get('t'), (int, float))]
            if len(ts) > 1:
                gaps = [ts[i + 1] - ts[i] for i in range(len(ts) - 1)]
                gaps_s = sorted(gaps)
                say('  时间跨度=%.1fms  中位帧间隔=%.2fms  最大=%.2fms  >60ms的断档=%d' % (
                    ts[-1] - ts[0], gaps_s[len(gaps_s) // 2], gaps_s[-1],
                    sum(1 for g in gaps if g > 60)))
            kinds = sorted(set(o.get('k') for f in fr for o in f.get('bs', [])))
            say('  全帧出现过的体 kind=%s' % kinds)
            # ★杆/弹簧速度字段是否被记录到非零
            mx = {}
            for f in fr:
                for o in f.get('bs', []):
                    k = o.get('k')
                    v = max(abs(o.get('vx') or 0), abs(o.get('vy') or 0))
                    if v > mx.get(k, -1):
                        mx[k] = v
            say('  各 kind 全段 max|v| = %s' % mx)

    b.close()

with io.open(os.path.join(HERE, '_diag_rec_e2e.log'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(OUT) + '\n')
print('\nDIAG_REC_E2E_DONE')
