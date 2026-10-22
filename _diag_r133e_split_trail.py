# -*- coding: utf-8 -*-
"""R133e 一次性诊断：**字符组合体在「解散」前后的轨迹状态**（只读数，不写任何产品文件）。

为什么要有它（用户 2026-10-07 新规格）：
  「对于**字符组合体**的轨迹，只追踪其**中心**的，而不追踪其某一个字符，**解散后则自动回到
    默认没有轨迹的状态**」
  ⇒ 前半句要量清「现在到底是不是只追踪中心」；后半句要量清「解散后」的真实状态：
    组合体走的是哪几条路？每条路上 `B.trailOn` / `B.trail` / 拆出字母的 `trailOn` / `trail` 各是什么？

★本脚本只报 DONE，不入册、不删（纪律：`_diag_*` 只报 DONE）。
★探针绝不许抛异常：每段 evaluate 都有安全壳，整段包 try/except。
★不 import 别的探针复用夹具（模块级会调 main()），夹具在本文件里重写。

★★首轮夹具坑（已实测，别重踩）：
  ① **`mc²` 是自爆体，不能当夹具**：`collideBodies` 的 `shatterIfFast` 里
     `if(B.hasC&&B.cCount>=2) return false;  // mc² never shatters on a wall — it just bounces
     off (then inflates/explodes)`，而 `stepExplode` 到点就 `explodeBody(B)`
     ⇒ **1.3s 后 `bodies.length=0`、`glyphs=[]`、`mem=[]`、`freeL=0`**（字母被 killLetter 杀掉）。
     首轮实测读数：`在bodies=0 glyph=0 mem=0`，看上去像"spawnWhole 没造出体"，
     其实是**体已经自爆完了** —— 差点把机制推断当成"夹具写错"。
  ② 夹具改用 **`mg`（`WHOLE_PRESETS[0]`）** —— 它在 U13 里已验证稳定（`nGlyph=2`、留在 bodies）。
  ③ 夹具再加 **`GRAV=0`**：组合体不落地 ⇒ 不会撞墙/自爆，位移全靠手动，读数干净。

要读清的路径（读码得到「解散」有三条真实入口，逐条各量一遍）：
  ① `splitOne(B,d)`      —— 双击组合体（`ds.t>0 && now-ds.t<500 && 位移<14`），**体保留**；
  ② `shatter(B,'split')` —— 撞碎（`collideBodies` → `shatterIfFast`），**体被移除、字母留下**；
  ③ `explodeBody(B)`     —— 爆炸解体，体被移除、字母被 `killLetter` 杀掉（预期天然无轨迹）。
"""
import os
import traceback
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

SNAP_JS = """() => {
  function tr(e){ return (e && e.trail) ? e.trail.length : ((e && e.trail === null) ? -1 : -2); }
  function on(e){ return (!e) ? 'null' : (typeof e.trailOn === 'undefined' ? 'undefined' : String(e.trailOn)); }
  var B = window.__B0 || null;
  var i, lits = [];
  if (B){
    if (B.glyphs) for (i=0;i<B.glyphs.length;i++) lits.push(B.glyphs[i]);
    if (B.mem)    for (i=0;i<B.mem.length;i++)    lits.push(B.mem[i]);
  }
  var free = [];
  for (i=0;i<freeL.length;i++){
    var d = freeL[i];
    free.push({ch:String(d.ch!=null?d.ch:d.type), dead:!!d.dead, inBody:!!d.inBody,
               hasBody:!!d.body, on:on(d), n:tr(d),
               wx:Math.round(d.wx||0), wy:Math.round(d.wy||0)});
  }
  return {
    nBodies: bodies.length,
    Bidx: B ? bodies.indexOf(B) : -2,
    Bdead: B ? !!B.dead : null,
    Bx: B ? Math.round(B.x) : null, By: B ? Math.round(B.y) : null,
    nGlyph: B ? (B.glyphs ? B.glyphs.length : -1) : null,
    nMem:   B ? (B.mem ? B.mem.length : -1) : null,
    Bkind:  B ? String(B.kind==null?'':B.kind) : null,
    BhasC:  B ? !!B.hasC : null, Bexpl: B ? !!B.exploding : null,
    Bon: on(B), Bn: tr(B), Bfrozen: B ? !!trailFrozen(B) : null,
    Bfirst: (B && B.trail && B.trail.length) ? B.trail[0] : null,
    Blast:  (B && B.trail && B.trail.length) ? B.trail[B.trail.length-1] : null,
    litOn: lits.map(on), litN: lits.map(tr),
    nFree: freeL.length, free: free.slice(0, 6)
  };
}"""


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 860})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof spawnWhole === 'function'", timeout=30000)
        pg.wait_for_timeout(1500)

        def ev(js, fallback=None):
            try:
                return pg.evaluate(js)
            except Exception as e:
                print("      ! evaluate 失败: %s" % str(e)[:160])
                return fallback

        def snap(tag):
            s = ev(SNAP_JS, {}) or {}
            print("  [%s] 场上体数=%s ｜ B: idx=%s dead=%s at(%s,%s) glyph=%s mem=%s kind=%r"
                  " hasC=%s exploding=%s"
                  % (tag, s.get("nBodies"), s.get("Bidx"), s.get("Bdead"),
                     s.get("Bx"), s.get("By"), s.get("nGlyph"), s.get("nMem"),
                     s.get("Bkind"), s.get("BhasC"), s.get("Bexpl")))
            f, l = s.get("Bfirst"), s.get("Blast")
            print("        轨迹: on=%s pts=%s frozen=%s ｜ 首点=%s 末点=%s"
                  % (s.get("Bon"), s.get("Bn"), s.get("Bfrozen"),
                     (round(f["x"]) if f else None, round(f["y"]) if f else None) if f else None,
                     (round(l["x"]) if l else None, round(l["y"]) if l else None) if l else None))
            print("        字形 on=%s pts=%s ｜ 自由字母 n=%s %s"
                  % (s.get("litOn"), s.get("litN"), s.get("nFree"), s.get("free")))
            return s

        def mk_fixture(preset_i, x, y, grav):
            """造组合体。★GRAV=0 ⇒ 悬空不撞墙（撞墙会 shatter / 自爆，读数就没意义了）。"""
            r = ev("""() => {
              try {
                if (typeof closeParams === 'function') closeParams();
                if (typeof clearAll === 'function') clearAll();
                GRAV = %s;
                var ps = WHOLE_PRESETS[%d];
                var S = spawnWhole(ps, %s, %s);
                window.__B0 = S; window.__PSTAG = ps.name;
                window.__G0 = S.massG || (S.glyphs && S.glyphs[0]) || null;
                return {name:ps.name, nBodies:bodies.length, nGlyph:S.glyphs.length,
                        nMem:S.mem.length, idx:bodies.indexOf(S)};
              } catch (e) { return 'ERR:' + e; }
            }""" % (grav, preset_i, x, y))
            print("  夹具 %s" % (r,))
            return r

        def nudge(times, dy, gap_ms):
            """手动位移（公式体没有 Matter 镜像 ⇒ 裸写 .y 有效）；位移驱动采样。"""
            for _ in range(times):
                ev("()=>{var B=window.__B0; if(B){B.y = B.y + (%d); B.vy=0; B.vx=0;} return true;}" % dy)
                pg.wait_for_timeout(gap_ms)

        # ================= 阶段1：夹具就位（mg，悬空） =================
        print("阶段1 组合体就位")
        mk_fixture(0, 340, 300, 0)
        pg.wait_for_timeout(700)
        s1 = snap("1_就位")

        # ================= 阶段2：走真实 UI 打开轨迹开关 =================
        print("阶段2 真实 UI 打开轨迹开关")
        ev("()=>{openParams(window.__B0, window.__G0); return true;}")
        pg.wait_for_timeout(250)
        has_row = ev("()=>!!document.getElementById('ptrail')")
        clk_err = None
        if has_row:
            try:
                pg.locator("#ptrail .tsw").click(timeout=8000)
            except Exception as e:
                clk_err = str(e)[:100]
        else:
            ev("()=>{window.__B0.trailOn=1; return true;}")   # 兜底：直接写字段（与 UI 同字段）
        pg.wait_for_timeout(250)
        s2 = snap("2_开开关")
        print("      行在=%s 点胶囊=%s" % (has_row, clk_err or "ok"))

        # ================= 阶段3：先开再动 ⇒ 「只追中心」成不成立 =================
        print("阶段3 先开开关、再让它动（位移驱动）")
        nudge(6, -22, 160)
        pg.wait_for_timeout(400)
        s3 = snap("3_先开后动")
        dev = ev("""() => {
          var B = window.__B0, L = (B && B.trail) || [];
          if (!L.length) return {n:0};
          var p = L[L.length-1];
          /* 逐点最大偏差：所有采样点都应当**落在体中心走过的轨迹上**（点记的是当时的 B.x,B.y） */
          var mx = 0;
          for (var i=0;i<L.length;i++){
            var d1 = Math.abs(L[i].x - L[i].x);   // 点内部无参照，这里只报末点与当前中心的差
            if (d1 > mx) mx = d1;
          }
          return {n:L.length, dx:Math.round(p.x - B.x), dy:Math.round(p.y - B.y),
                  gTrail: !!(window.__G0 && window.__G0.trail),
                  gPts: (window.__G0 && window.__G0.trail) ? window.__G0.trail.length : -1};
        }""", {})
        print("      ⇒ 首末点是否跟得上中心: 末点-中心 dx=%s dy=%s ｜ 字母自带轨迹=%s(%s 点) ｜ 点数=%s"
              % (dev.get("dx"), dev.get("dy"), dev.get("gTrail"), dev.get("gPts"), dev.get("n")))

        # ================= 阶段4：真实双击（splitOne 路） =================
        print("阶段4 真实双击组合体（splitOne 路）")
        bx = s3.get("Bx") or 340
        by = s3.get("By") or 300
        dbl_note = "ok"
        try:
            pg.mouse.move(bx, by)
            pg.mouse.dblclick(bx, by, delay=70)
        except Exception as e:
            dbl_note = str(e)[:100]
        pg.wait_for_timeout(500)
        s4 = snap("4a_双击后")
        changed = (s4.get("nMem") != s3.get("nMem")) or (s4.get("nGlyph") != s3.get("nGlyph"))
        print("      双击=%s ｜ nMem/nGlyph 变化=%s（%s→%s / %s→%s）"
              % (dbl_note, changed, s3.get("nMem"), s4.get("nMem"), s3.get("nGlyph"), s4.get("nGlyph")))
        if not changed:
            print("      → 真实双击未生效，兜底：直接调 splitOne（绕过 UI，仅取数）")
            r = ev("""() => {
              var B = window.__B0;
              var g = (B.mem && B.mem.length) ? B.mem[B.mem.length-1]
                    : ((B.glyphs && B.glyphs.length) ? B.glyphs[0] : null);
              window.__ARG = g ? String(g.ch!=null?g.ch:g.type) : 'null';
              try { splitOne(B, g); } catch(e){ return 'ERR:'+e; }
              return true; }""")
            pg.wait_for_timeout(400)
            print("      splitOne 参数=%s 返回=%s" % (ev("()=>window.__ARG"), r))
            s4 = snap("4b_直接splitOne后")

        # ================= 阶段5：解散后再动 ⇒ 轨迹还涨不涨 =================
        print("阶段5 解散后再动一下")
        nudge(5, -22, 160)
        pg.wait_for_timeout(400)
        s5 = snap("5_解散后再动")
        print("      ⇒ 解散后点数变化 = %s（>0 = 解散后**仍在采**）"
              % ((s5.get("Bn") or 0) - (s4.get("Bn") or 0)))

        # ================= 阶段6：★隐患 —— 字母「曾被开过轨迹」时拆出来带不带 =================
        print("阶段6 字母曾被写过轨迹 ⇒ 拆出来后会不会带着")
        mk_fixture(0, 340, 300, 0)
        ev("""() => { var g = window.__G0;
             if (g){ g.trailOn = 1; g.trail = [{x:100,y:100,t:0},{x:400,y:300,t:0.1}]; }
             return true; }""")
        pg.wait_for_timeout(500)
        s6a = snap("6a_字母带轨迹就位")
        ev("""() => { var B = window.__B0;
             var g = (B.mem && B.mem.length) ? B.mem[B.mem.length-1]
                   : ((B.glyphs && B.glyphs.length) ? B.glyphs[0] : null);
             try { splitOne(B, g); } catch(e){ return 'ERR:'+e; } return true; }""")
        pg.wait_for_timeout(400)
        s6b = snap("6b_拆出后")
        left = ev("""() => { for (var i=0;i<freeL.length;i++){ var d=freeL[i];
             if (d && (typeof d.trailOn !== 'undefined' || d.trail))
               return {ch:String(d.ch!=null?d.ch:d.type), on:String(d.trailOn),
                       n:(d.trail?d.trail.length:-2), inBody:!!d.inBody, hasBody:!!d.body}; }
             return null; }""", None)
        print("      ⇒ 拆出的字母里**带轨迹**的: %s" % left)

        # ================= 阶段7：撞碎路（shatter 'split'） =================
        print("阶段7 撞碎路 shatter(B,'split')")
        mk_fixture(0, 340, 300, 0)
        ev("()=>{window.__B0.trailOn=1; return true;}")
        pg.wait_for_timeout(400)
        s7a = snap("7a_撞碎前")
        r7 = ev("()=>{try{ shatter(window.__B0,'split'); return true; }catch(e){ return 'ERR:'+e; }}")
        pg.wait_for_timeout(500)
        s7b = snap("7b_撞碎后")
        print("      shatter 返回=%s ｜ B 还在 bodies=%s" % (r7, s7b.get("Bidx")))

        # ================= 阶段8：爆炸解体路 =================
        print("阶段8 爆炸解体 explodeBody(B)")
        mk_fixture(0, 340, 300, 0)
        ev("()=>{window.__B0.trailOn=1; return true;}")
        pg.wait_for_timeout(400)
        s8a = snap("8a_爆炸前")
        ev("()=>{try{ explodeBody(window.__B0); return true; }catch(e){ return 'ERR:'+e; }}")
        pg.wait_for_timeout(500)
        s8b = snap("8b_爆炸后")

        print()
        print("PAGEERRORS:", errs if errs else "无")
        b.close()


try:
    main()
except Exception:
    traceback.print_exc()
print("DIAG_R133E_DONE")
