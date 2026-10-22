# -*- coding: utf-8 -*-
"""_verify_r138_e2.py —— R138-E② 守卫：**普通弹簧只认「物体」做宿主**

## 用户原话（2026-10-08，bug 1791275665251）
「现在开始着手修复1791275665251，修法为，禁止弹簧连接到轻绳，杆，光滑铰链，传送带和弹簧本身上」

## 口径（关键：这是「配对」约束，不是「谁主动」约束）
被禁的五类：**轻绳 / 杆 / 光滑铰链 / 传送带 / 弹簧本身**。
配对与方向无关 —— 「弹簧的自由端吸到轻绳上」与「轻绳的自由端搭到弹簧上」是同一件事
（两者从此连起来），所以三个锚定入口都要**双向**判。
  · 器件族识别（`kind` 单值不可靠）：`S` 族 = kind==='S'（弹簧/轻绳/光滑铰链**三者同 kind**，
    靠 `h.hinge`/`h.rope` 区分）；杆 = kind==='T'；传送带 = **`h.belt`**（它是复用 W 体的
    `kind==='W'` + `B.belt=true`，**不能**用 kind 判）。
  · 「普通弹簧」= `kind==='S' && !hinge && !rope`。

## 三处锚定入口（改一处必改三处，三处各自还有既有的铰链/绳守卫逐字保留）
  ① `springTryAnchor(B)`（5257）—— 拖 S 族松手；★B 可能是**弹簧 / 轻绳 / 光滑铰链**
     （`if(B.kind==='S'){…springTryAnchor(B)…}`，8160）⇒ 必须双向判。
  ② `springTryAnchorByHost(host)`（5367）—— 拖物体松手；S 侧还可能是杆（`S.kind==='T'`）。
  ③ `rodTryAnchor(B)`（3341）—— 拖杆松手；本条**只堵「杆端 → 弹簧」**（= 用户「弹簧不连杆」
     的另一条路径），**不堵**「杆端 → 轻绳 / 传送带」（用户那五条只管弹簧，杆被绳吊着当摆
     是既有可用摆位；首版误写成 `h.kind==='S'||h.belt` 属越界，已收窄）。

## 判据（数据驱动矩阵，一次 evaluate 出一张表）
  E1  拖**弹簧**松手，候选宿主 = {方块的对照 / 弹簧 / 轻绳 / 光滑铰链 / 杆 / 传送带}
      ⇒ 仅「方块」可锚，其余五类**一律 anc 全空**。
  E1R 拖**轻绳** / **光滑铰链**松手（B 非普通弹簧）⇒ 候选宿主 = 弹簧 时**不得**锚
      （反向漏洞：不判这条，拖根绳把端点搭到弹簧上照样连上）；宿主 = 方块 时**必须**能锚
      （证明该入口本身没被改坏）。
  E2  拖**物体**松手（`springTryAnchorByHost`），自由端主人 = 普通弹簧
      ⇒ 宿主是上述五类器件时**不得**锚；宿主是方块时**必须**能锚。
  E2R 同上，但自由端主人 = **轻绳 / 光滑铰链**、宿主 = 普通弹簧 ⇒ **不得**锚（反向）。
  E3  拖**杆**松手，杆端候选宿主 = 弹簧 ⇒ **不得**锚；宿主 = 方块 ⇒ **必须**能锚。
  E3K 拖**杆**松手，杆端候选宿主 = 轻绳 / 传送带 ⇒ **必须仍能锚**（记录本轮的收窄口径，
      防止下次有人「顺手统一」又把它们堵掉 = 越界回归）。
  Z9  全程无 JS 异常。

## 牙（`_mut_r138_e2.py`，各自独立生成一份副本；红集互不重叠）
  M-E1  删 `springTryAnchor` 里那条双向判定 ⇒ 红 {E1,E1R}
  M-E2  删 `springTryAnchorByHost` 里那条双向判定 ⇒ 红 {E2,E2R}
  M-E3  把 `rodTryAnchor` 里那条收窄判定删掉 ⇒ 红 {E3}
  M-E3B 把 `rodTryAnchor` 里那条**写宽**成 `h.kind==='S'||h.belt`（= 越界版）
        ⇒ 红 {E3K}（守住「不得越界」这条口径）

用法：`_verify_r138_e2.py [基线.html]`；末行 `R138E2_ALL_OK: True`（守卫，在册 QUICK）。
"""
import os
import sys

from playwright.sync_api import sync_playwright

import _diag_r118a as A

OK, FAILED = 0, []

HOSTS = ["block", "spring", "rope", "hinge", "rod", "belt"]
FORBIDDEN = ["spring", "rope", "hinge", "rod", "belt"]

# 夹具自证：被锚件端点必须真的够得着宿主（否则 False 是「夹具没摆好」而不是「被守卫拦住」）
D_MAX = 15.0


def _anch(m, k):
    """取某格的锚定结果；夹具没摆好（d 太大）或没人时返回 None。"""
    v = (m or {}).get(k)
    if not isinstance(v, dict):
        return None
    if v.get("d") is None or v["d"] > D_MAX:
        return None
    return bool(v.get("a"))


def _dist(m, k):
    v = (m or {}).get(k)
    return v.get("d") if isinstance(v, dict) else None


def chk(name, cond, msg):
    global OK
    if cond:
        OK += 1; print("  OK   %s | %s" % (name, msg))
    else:
        FAILED.append(name); print("  FAIL %s | %s" % (name, msg))


def make_url(html):
    return "file:///" + os.path.abspath(html).replace("\\", "/")


# ---- 公共前置：器件工厂 + 「宿主表面的锚点」 ----
# ★distToHost 量的是**到墨迹（表面）的距离**：60x60 方块的**中心**距表面 30px > SPR_PAD(15)
#   ⇒ 把端点摆在宿主中心**永远锚不上**（首版夹具就栽在这）。所以夹具一律**先造宿主、
#   再取它的表面锚点 `_ap(host)`、最后把被锚件的端点摆到那儿**。
PRELUDE = r"""
  function _blk(cx,cy){
    var o=shapeOutline('rect',cx-30,cy-30,cx+30,cy+30);
    return mkBoundary(o.pts,{shape:'rect',closed:true});
  }
  function _mkHost(k,cx,cy){
    if(k==='block')return _blk(cx,cy);
    if(k==='spring')return makeSpring(cx-60,cy,cx+60,cy);
    if(k==='rope')return makeRope(cx-60,cy,cx+60,cy);
    if(k==='hinge')return makeHinge(cx,cy);
    if(k==='rod')return makeRod(cx,cy,0,0);
    if(k==='belt')return makeBelt(cx,cy);
    return null;
  }
  function _ap(h){                       // 宿主表面上的一点（锚定判定用的落点）
    if(!h)return null;
    if(h.kind==='W')return {x:h.x,y:h.y-(h.hh||30)-2};            // 方块 / 传送带：上表面
    if(h.kind==='S')return {x:(h.e0.x+h.e1.x)/2,y:(h.e0.y+h.e1.y)/2}; // 弹簧/绳/铰链：中点
    return {x:h.x,y:h.y};                                          // 杆：杆身中点
  }
  function _mkActor(k,ax,ay){            // 被锚件（一端落在宿主表面上）
    if(k==='spring'){ var s=makeSpring(ax,ay,ax,ay+170); s.len=170; s.anc=[null,null]; return s; }
    if(k==='rope'){ return makeRope(ax,ay,ax,ay+170); }
    if(k==='hinge'){ return makeHinge(ax,ay); }
    return null;
  }
  function _minD(h,A,ends){              // 被锚件两端到宿主表面的最小距离（自证用）
    var m=1e9;
    for(var i=0;i<ends.length;i++){var d=distToHost(h,ends[i].x,ends[i].y); if(d<m)m=d;}
    return +m.toFixed(2);
  }
"""

# E1：拖 S 族松手。actor 决定「谁被拖」，host 决定候选宿主。
E1 = r"""(arg)=>{""" + PRELUDE + r"""
  clearAll(); GRAV=0; if(typeof ensureMatter==='function')ensureMatter();
  var out={};
  var ks=arg.hosts;
  for(var i=0;i<ks.length;i++){
    clearAll();
    if(typeof ensureMatter==='function')ensureMatter();
    var host=_mkHost(ks[i],400,300);
    if(!host){ out[ks[i]]='nobody'; continue; }
    var ap=_ap(host);
    var A=_mkActor(arg.actor,ap.x,ap.y);
    if(!A){ out[ks[i]]='nobody'; continue; }
    refreshSpringGeom(A);
    var d=_minD(host,A,[A.e0,A.e1]);
    springTryAnchor(A);
    out[ks[i]] = {a: !!(A.anc&&(A.anc[0]||A.anc[1])), d:d};
  }
  return out;
}"""

# E2：拖「物体」松手。host = 被拖的物体；自由端主人 = owner（普通弹簧 / 轻绳 / 光滑铰链）
E2 = r"""(arg)=>{""" + PRELUDE + r"""
  clearAll(); GRAV=0; if(typeof ensureMatter==='function')ensureMatter();
  var out={};
  var ks=arg.hosts;
  for(var i=0;i<ks.length;i++){
    clearAll();
    if(typeof ensureMatter==='function')ensureMatter();
    var host=_mkHost(ks[i],400,300);
    if(!host){ out[ks[i]]='nobody'; continue; }
    /* 自由端主人 S：把它的一个端点正好摆在 host 的**表面**上 ⇒ distToHost < SPR_PAD(15) */
    var ap=_ap(host);
    var S=_mkActor(arg.owner,ap.x,ap.y);
    if(!S){ out[ks[i]]='nobody'; continue; }
    refreshSpringGeom(S);
    var d=_minD(host,S,[S.e0,S.e1]);
    springTryAnchorByHost(host);
    out[ks[i]] = {a: !!(S.anc&&(S.anc[0]||S.anc[1])), d:d};
  }
  return out;
}"""

# E3：拖「杆」松手。host = 杆端附近的候选宿主
E3 = r"""(arg)=>{""" + PRELUDE + r"""
  clearAll(); GRAV=0; if(typeof ensureMatter==='function')ensureMatter();
  var out={};
  var ks=arg.hosts;
  for(var i=0;i<ks.length;i++){
    clearAll();
    if(typeof ensureMatter==='function')ensureMatter();
    var host=_mkHost(ks[i],400,300);
    if(!host){ out[ks[i]]='nobody'; continue; }
    var ap=_ap(host);
    /* 杆沿水平摆（th=0、长 170 ⇒ 半长 85），中心放在 ap 右 85px ⇒ 端点 0 正好落在 ap */
    var R=makeRod(ap.x+85,ap.y,0,0);
    if(!R){ out[ks[i]]='nobody'; continue; }
    var e0=rodEndWorld(R,0),e1=rodEndWorld(R,1);
    var d=_minD(host,R,[e0,e1]);
    rodTryAnchor(R);
    out[ks[i]] = {a: !!(R.anc&&(R.anc[0]||R.anc[1])), d:d};
  }
  return out;
}"""


def run_all(pg):
    r = {}
    r["E1"] = pg.evaluate(E1, {"actor": "spring", "hosts": HOSTS})
    r["E1R_rope"] = pg.evaluate(E1, {"actor": "rope", "hosts": ["spring", "block"]})
    r["E1R_hinge"] = pg.evaluate(E1, {"actor": "hinge", "hosts": ["spring", "block"]})
    r["E2"] = pg.evaluate(E2, {"owner": "spring", "hosts": HOSTS})
    r["E2R_rope"] = pg.evaluate(E2, {"owner": "rope", "hosts": ["spring", "block"]})
    r["E2R_hinge"] = pg.evaluate(E2, {"owner": "hinge", "hosts": ["spring", "block"]})
    r["E3"] = pg.evaluate(E3, {"hosts": ["block", "spring", "rope", "belt"]})
    return r


def main():
    html = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    print("== R138-E② 守卫（普通弹簧只认「物体」做宿主） —— 基线 %s =="
          % os.path.basename(html))
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": A.VW, "height": A.VH})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(make_url(html))
        pg.wait_for_timeout(900)
        try:
            r = run_all(pg)
        except Exception as ex:               # 探针绝不许抛穿（兜住，然后当红处理）
            r = {}
            print("  !! 夹具异常：%s" % str(ex)[:300])

        def fmt(m):
            return " ".join("%s=%s(d=%s)" % (k, _anch(m, k), _dist(m, k))
                            for k in (m or {}))

        # ---- E1 拖弹簧松手 ----
        e1 = r.get("E1", {})
        bad = {k: _anch(e1, k) for k in FORBIDDEN if _anch(e1, k) is not False}
        chk("E1 拖**弹簧**松手：候选宿主 = 轻绳/杆/光滑铰链/传送带/弹簧 ⇒ 一律**不得**锚",
            bool(e1) and not bad, fmt(e1) + (("  !!漏=%s" % bad) if bad else ""))
        chk("E1c 对照：拖弹簧松手、候选宿主 =**方块** ⇒ 必须能锚（入口没被改坏）",
            _anch(e1, "block") is True, "block=%s(d=%s)" % (_anch(e1, "block"), _dist(e1, "block")))

        # ---- E1R 反向：拖绳/铰链松手，宿主 = 弹簧 ----
        for tag, key in (("轻绳", "E1R_rope"), ("光滑铰链", "E1R_hinge")):
            m = r.get(key, {})
            chk("E1R 拖**%s**松手：自由端搭到**弹簧**上 ⇒ 不得锚（反向漏洞）" % tag,
                _anch(m, "spring") is False, fmt(m))
            chk("E1Rc 对照：拖**%s**松手、宿主 = 方块 ⇒ 仍必须能锚" % tag,
                _anch(m, "block") is True, "block=%s(d=%s)" % (_anch(m, "block"), _dist(m, "block")))

        # ---- E2 拖物体松手，自由端主人 = 普通弹簧 ----
        e2 = r.get("E2", {})
        bad2 = {k: _anch(e2, k) for k in FORBIDDEN if _anch(e2, k) is not False}
        chk("E2 拖**物体**松手（ByHost）：宿主 = 轻绳/杆/光滑铰链/传送带/弹簧 ⇒ 弹簧自由端"
            "一律**不得**锚",
            bool(e2) and not bad2, fmt(e2) + (("  !!漏=%s" % bad2) if bad2 else ""))
        chk("E2c 对照：拖物体松手、宿主 =**方块** ⇒ 必须能锚",
            _anch(e2, "block") is True, "block=%s(d=%s)" % (_anch(e2, "block"), _dist(e2, "block")))

        # ---- E2R 反向：自由端主人 = 绳/铰链，宿主 = 弹簧 ----
        for tag, key in (("轻绳", "E2R_rope"), ("光滑铰链", "E2R_hinge")):
            m = r.get(key, {})
            chk("E2R **%s**的自由端搭到**弹簧**上 ⇒ 不得锚（反向漏洞）" % tag,
                _anch(m, "spring") is False, fmt(m))
            chk("E2Rc 对照：**%s**的自由端搭到**方块**上 ⇒ 仍必须能锚" % tag,
                _anch(m, "block") is True, "block=%s(d=%s)" % (_anch(m, "block"), _dist(m, "block")))

        # ---- E3 拖杆松手 ----
        e3 = r.get("E3", {})
        chk("E3 拖**杆**松手：杆端候选宿主 =**弹簧** ⇒ 不得锚"
            "（= 用户「弹簧不连杆」的另一条路径）",
            _anch(e3, "spring") is False, fmt(e3))
        chk("E3c 对照：杆端候选宿主 =**方块** ⇒ 必须能锚",
            _anch(e3, "block") is True, "block=%s(d=%s)" % (_anch(e3, "block"), _dist(e3, "block")))
        chk("E3K ★口径守卫：杆端候选宿主 =**轻绳 / 传送带** ⇒ 必须**仍能锚**"
            "（用户那五条只管弹簧；杆被绳吊着当摆是既有可用摆位，不得越界堵掉）",
            _anch(e3, "rope") is True and _anch(e3, "belt") is True,
            "rope=%s(d=%s) belt=%s(d=%s)"
            % (_anch(e3, "rope"), _dist(e3, "rope"), _anch(e3, "belt"), _dist(e3, "belt")))

        chk("Z9 全程无 JS 异常", not errs, "%s" % (errs[:3] if errs else "无"))
        br.close()
    print("================================")
    print("R138E2: pass=%d fail=%d" % (OK, len(FAILED)))
    if FAILED:
        print("失败项：", FAILED)
    print("R138E2_ALL_OK: %s" % (not FAILED))
    return 0 if not FAILED else 1


if __name__ == "__main__":
    sys.exit(main())
