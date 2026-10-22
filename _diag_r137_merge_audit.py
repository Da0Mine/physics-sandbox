# -*- coding: utf-8 -*-
"""R137 诊断：**字母串路径普查** —— 用产品自己的 canMerge / attach 枚举所有「可达字母串」，
与「合法表达式集合」（唯一真源 = WHOLE_PRESETS 的字母**多重集**）对照，列出所有**非法可达串**。

背景（用户 2026-10-08 原话）：
    「雀食我发现能拼成 Mmv 这个整体，拼成 Mm 后，应该不能再加入 v 了，因为表达式中没有这个，
      你同步检查一下其他的表达式是否有这种串路径的错误路径」

方法（**先量后改**，本脚本只读产品、不写回）：
  1. 在真 index.html 里读出 WHOLE_PRESETS ⇒ 10 个表达式的字母多重集（合法集合）。
  2. 「可达」定义 = 从底座字母（m / M / G，与 pointerup 的 `isMass(L)||L.type==='G'` 同口径）
     出发，每次并入一个字母都必须过产品自己的 `canMerge`，并入走产品自己的 `attach`。
     ★只测 canMerge 是否放行，不做几何（findMergeTarget 的靠近判定与本 bug 无关）。
  3. 对每个可达串，判断其字母多重集是否 ⊆ 某个合法表达式：
        ⊆  ⇒ 合法（是某个表达式的「未拼完前缀」，设计上本来就允许自由拼装顺序）
        ⊄  ⇒ **非法串路径**（产品里根本不存在这个表达式）
  4. 逐条打印：非法的「拼装顺序 + 多重集 + 末次并入的字母（罪魁）+ 该步 canMerge 为何放行」。

★探针不许抛异常（整段 try/catch，异常也返回 JSON）。
★只报 DONE，不入册、不删。
末行：MERGE_AUDIT_DONE: True
"""
import io
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
# ★可选：argv[1] = 要量的页面（默认当前 index.html；传备份即可当**负对照**同一把尺子复量）
PAGE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "_diag_r137_merge_audit_after.json"
URL = "file:///" + os.path.join(HERE, PAGE).replace("\\", "/")

JS = r"""
() => {
  const out = {};
  try {
    const LEGLIST = WHOLE_PRESETS.map(p => {
      const m = {};
      m[p.mass] = (m[p.mass] || 0) + 1;
      (p.mem || []).forEach(c => { m[c] = (m[c] || 0) + 1; });
      return { name: p.name, tex: p.tex, ms: m };
    });
    const subset = (a, b) => Object.keys(a).every(k => (b[k] || 0) >= a[k]);
    const isLegal = ms => LEGLIST.some(e => subset(ms, e.ms));
    const msOf = seq => { const m = {}; seq.forEach(c => { m[c] = (m[c] || 0) + 1; }); return m; };
    const key = m => Object.keys(m).sort().map(k => k + ':' + m[k]).join('|');

    const ALL = BH_CHARS.slice();
    const usedSet = new Set();
    LEGLIST.forEach(e => Object.keys(e.ms).forEach(k => usedSet.add(k)));

    // 底座 = m / M / G（与 pointerup 的 `else if(isMass(L)||L.type==='G')` 同口径）
    const BASES = ['m', 'M', 'G'];

    function build(seq) {
      if (typeof clearAll === 'function') clearAll();
      let B = null;
      for (let i = 0; i < seq.length; i++) {
        const L = GD(seq[i]); if (!L) return null; L.pop = 0;
        if (i === 0) {
          B = BODY(W / 2, H / 2);
          L.body = B; L.inBody = true;
          B.mem = [L]; B.glyphs = [L];
          if (isMass(L)) B.massG = L;
          refresh(B);
        } else {
          if (!canMerge(B, L)) return null;
          attach(B, L);
          // 被黑洞/引力场吃掉，或压根没并进去 ⇒ 这条链到此为止
          if (!B || B.dead || bodies.indexOf(B) < 0) return null;
          if (!B.mem || B.mem.indexOf(L) < 0) return null;
        }
      }
      return B;
    }

    const vis = {}, visMs = {}, illegal = [], edges = [];
    let builds = 0;
    const LIMIT = 5000;
    const MAXN = 6;
    const queue = BASES.map(c => [c]);
    const seenQ = {};
    BASES.forEach(c => { seenQ[c] = 1; });

    while (queue.length && builds < LIMIT) {
      const seq = queue.shift();
      const k = seq.join('');
      if (vis[k]) continue;
      vis[k] = 1;
      builds++;
      const ms = msOf(seq);
      visMs[key(ms)] = 1;
      const legal = isLegal(ms);
      if (!legal) illegal.push({ seq: seq.slice(), ms: key(ms), n: seq.length });

      if (seq.length >= MAXN) continue;
      const B = build(seq);
      if (!B) continue;              // 建不出来（说明前面某步其实不通）⇒ 不展开
      const ok = [];
      ALL.forEach(c => {
        const L = GD(c); if (!L) return; L.pop = 0;
        let r = false;
        try { r = canMerge(B, L); } catch (e) { r = false; }
        if (r === true) ok.push(c);
      });
      edges.push({ seq: seq.slice(), legal: legal, allow: ok });
      ok.forEach(c => {
        const nseq = seq.concat([c]);
        const nk = nseq.join('');
        if (!seenQ[nk] && !vis[nk]) { seenQ[nk] = 1; queue.push(nseq); }
      });
    }

    out.LIMIT_HIT = builds >= LIMIT;
    out.legal = LEGLIST.map(e => ({ name: e.name, tex: e.tex, ms: e.ms }));
    out.lettersUsedByPresets = Array.from(usedSet);
    out.allLetters = ALL;
    out.bases = BASES;
    out.builds = builds;
    out.visitedN = Object.keys(vis).length;
    out.illegalN = illegal.length;
    out.illegal = illegal;
    /* ★只统计**表达式词汇表内**的非法态 —— 闸门的作用域就在这里（B/E/I/q/t/k/x 不管）。 */
    const illegalVocab = illegal.filter(it => it.seq.every(c => usedSet.has(c)));
    out.illegalVocabN = illegalVocab.length;
    out.illegalVocab = illegalVocab;
    out.vocabStatesN = Object.keys(visMs).length;
    /* ★★正向前提：每个合法表达式都必须仍然**拼得出来**（闸门只减不增，不许掐断合法路径）。 */
    out.presetReach = LEGLIST.map(e => ({ name: e.name, reach: !!visMs[key(e.ms)] }));
    out.presetReachAll = out.presetReach.every(r => r.reach);
    /* 用户原话里点名的那一条：Mmv */
    out.mmv = {
      target: 'M:1|m:1|v:1',
      reachable: !!visMs['M:1|m:1|v:1'],
      paths: illegal.filter(it => it.ms === 'M:1|m:1|v:1').map(it => it.seq.join('+'))
    };
    out.edges = edges;
  } catch (e) {
    out.err = String((e && e.stack) || e);
  }
  return out;
}
"""


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        ERR = []
        pg.on("pageerror", lambda e: ERR.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof canMerge === 'function' && typeof WHOLE_PRESETS !== 'undefined'",
                             timeout=30000)
        pg.wait_for_timeout(500)
        res = pg.evaluate(JS)
        b.close()

    print("pageerror:", ERR[:3] if ERR else "无")
    if "err" in res:
        print("探针异常:", res["err"])
        print("MERGE_AUDIT_DONE: False")
        return
    print("合法表达式（真源 = WHOLE_PRESETS）：")
    for e in res["legal"]:
        print("   %-9s %s" % (e["name"], json.dumps(e["ms"], ensure_ascii=False)))
    print("底座字母:", res["bases"], " 全部字母:", res["allLetters"])
    print("可达串 %d 个（builds=%d, LIMIT_HIT=%s）"
          % (res["visitedN"], res["builds"], res["LIMIT_HIT"]))
    print("")
    print("★★ 词汇表内可达态 %d 个；其中**非法** %d 个" % (res["vocabStatesN"], res["illegalVocabN"]))
    for it in res["illegalVocab"]:
        print("   非法: %-14s %s" % ("+".join(it["seq"]), it["ms"]))
    print("")
    print("★★ 10 个合法表达式是否仍可手工拼出（闸门只减不增）：%s" % res["presetReachAll"])
    for r in res["presetReach"]:
        print("   %-9s %s" % (r["name"], "可达" if r["reach"] else "★不可达"))
    print("")
    print("★用户所报 Mmv: 可达=%s  路径=%s"
          % (res["mmv"]["reachable"], res["mmv"]["paths"]))
    print("")
    print("★★ 全部非法可达串 %d 个（含词汇表外字母）:" % res["illegalN"])
    for it in res["illegal"][:40]:
        print("   %-12s %s" % ("+".join(it["seq"]), it["ms"]))
    if res["illegalN"] > 40:
        print("   … 余 %d 条见 JSON" % (res["illegalN"] - 40))
    with io.open(os.path.join(HERE, OUT), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("MERGE_AUDIT_DONE: True")


main()
