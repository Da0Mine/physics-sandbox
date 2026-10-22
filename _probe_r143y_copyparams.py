# -*- coding: utf-8 -*-
"""_probe_r143y_copyparams.py —— R143-y：默认阻尼 6.8 与「复制必须继承参数」。

用户（2026-10-18）：
  ① 「把所有弹簧的默认阻尼参数调成 6.8」
  ② 「怎么复制一个弹簧后，另外一个弹簧没有继承复制的那个弹簧的参数，比如我把前面那个
      调成阻尼为 6.8，后面那个复制出来，参数还是默认参数，检查一下还有没有同类问题 bug」

判据：
  C1 新建弹簧的**面板默认阻尼** = 6.8（`paramDefVal('sdamp')`）
  C2 面板把阻尼调到 12.5 ⇒ 复制 ⇒ 副本 `damp` 也是 12.5（用户报的那条）
  C3 ★同族：**铰链的「固定方向」(param.hfix)** 随副本走
  C4 ★同族：**杆的质量 `rmass`** 随副本走
  C5 ★同族：**杆的「固定角度」`_rodAngleLock`** 随副本走
  C6 既有行为不回退：W 体的质量乘数 / μ / 弹性仍随副本走
  C7 全程无 JS 异常
运行：`python _probe_r143y_copyparams.py [html]`   末行：`R143Y_COPY_ALL_OK: True`
"""
import os
import sys

from _harness import Suite  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = sys.argv[1] if len(sys.argv) > 1 else "index.html"

SETUP = r"""()=>{
  clearAll(); TIME_SCALE=0;
  var X=520, R=26;
  var ceil=mkBoundary([[X-200,20],[X+200,20],[X+200,32],[X-200,32]],{closed:true,shape:'poly'});
  ceil.fixed=true;
  if(ceil.mb){Matter.Body.setStatic(ceil.mb,true);Matter.Sleeping.set(ceil.mb,false);}
  /* 弹簧（两端自由，方便单独复制） */
  var sp=makeSpring(120,300,230,300);
  sp.len=140;sp.ks=300;
  refreshSpringGeom(sp);
  /* 铰链（两端自由，方便单独复制） */
  var hg=makeHinge(700,300);
  /* 杆 */
  var rd=makeRod(1000,300,0,0);
  if(typeof setRodLen==='function')setRodLen(rd,180,true);
  /* W 体 */
  var o=shapeOutline('circle', X-R, 420-R, X+R, 420+R);
  var w=mkBoundary(o.pts,{closed:true,shape:'circle',rad:R});
  w.x=X;w.y=420; if(w.mb)Matter.Body.setPosition(w.mb,{x:X,y:420});
  window.__T={sp:sp,hg:hg,rd:rd,w:w};
  return {n:bodies.length,
          def_damp:(typeof paramDefVal==='function')?paramDefVal(sp,PARAM_DEFS.sdamp):null,
          spr_damp:(sp.damp!=null)?sp.damp:null,
          defConst:(typeof PARAM_DEFS!=='undefined')?PARAM_DEFS.sdamp.def:null};
}"""


def main():
    with Suite(html=HTML, viewport=(1280, 800)) as s:
        pg = s.page
        print("=" * 96)
        print(" R143-y 默认阻尼 6.8 ／ 复制继承参数 ｜ 产品=%s" % HTML)
        print("=" * 96)
        pg.goto(s.url)
        pg.wait_for_function("typeof makeSpring === 'function'", timeout=30000)
        pg.wait_for_timeout(250)
        st = pg.evaluate(SETUP)
        print("  面板默认阻尼 = %s（常量 %s）｜ 新弹簧 B.damp = %s" % (
            st["def_damp"], st["defConst"], st["spr_damp"]))
        s.chk("C1 弹簧默认阻尼 = 6.8（面板读取 与 常量 都要）",
              st["def_damp"] is not None and abs(st["def_damp"] - 6.8) < 1e-9
              and st["defConst"] is not None and abs(st["defConst"] - 6.8) < 1e-9,
              "面板读=%s 常量=%s" % (st["def_damp"], st["defConst"]))

        # ---- C2 弹簧阻尼 ----
        c2 = pg.evaluate(r"""()=>{
          var T=window.__T,S=T.sp;
          applyParam(S,PARAM_DEFS.sdamp,12.5);
          var C=copyBody(S);
          return {src:(S.damp!=null?S.damp:null),cpy:(C&&C.damp!=null?C.damp:null)};
        }""")
        print("  C2 源 damp=%s → 副本 damp=%s" % (c2["src"], c2["cpy"]))
        s.chk("C2 ★弹簧阻尼随副本走（12.5）",
              c2["src"] == 12.5 and c2["cpy"] == 12.5, str(c2))

        # ---- C3 铰链 hfix（走**右键菜单**，顺带验菜单项存在） ----
        pos = pg.evaluate("()=>{var h=window.__T.hg;return {x:h.x,y:h.y};}")
        pg.mouse.click(pos["x"], pos["y"], button="right")
        pg.wait_for_timeout(300)
        vis = pg.evaluate("""()=>{
          var db=document.querySelector('#menu [data-act="dirlock"]');
          return {exists:!!db, hidden:db?db.classList.contains('hide'):null,
                  label:db?db.textContent.trim():null};
        }""")
        print("  铰链右键菜单：固定方向项 %s" % vis)
        if vis["exists"] and not vis["hidden"]:
            pg.locator('#menu [data-act="dirlock"]').click()
            pg.wait_for_timeout(250)
        else:
            pg.evaluate("()=>{try{closeMenu();}catch(e){}}")
        c3 = pg.evaluate(r"""()=>{
          var H=window.__T.hg;
          var on=!!(H.param&&H.param.hfix);
          var C=copyBody(H);
          return {srcHfix:on,cpyHfix:!!(C&&C.param&&C.param.hfix)};
        }""")
        print("  C3 源 hfix=%s → 副本 hfix=%s" % (c3["srcHfix"], c3["cpyHfix"]))
        s.chk("C3 ★铰链「固定方向」随副本走（且右键菜单里有这一项）",
              vis.get("exists") and not vis.get("hidden")
              and c3["srcHfix"] and c3["cpyHfix"], str({"menu": vis, "vals": c3}))

        # ---- C4/C5 杆：质量 + 固定角度 ----
        rg = pg.evaluate("()=>{var r=window.__T.rd;return {x:r.x,y:r.y};}")
        pg.evaluate("(p)=>{applyParam(window.__T.rd,PARAM_DEFS.rodmass,3);}", None)
        c45 = pg.evaluate(r"""()=>{
          var Rd=window.__T.rd;
          var A=copyBody(Rd);                       // 先复制一次（无角度锁）
          Rd._rodAngleLock=true;                    // 模拟右键「固定角度」已开
          var B2=copyBody(Rd);
          return {srcMass:(Rd.rmass!=null?Rd.rmass:null),
                  cpyMass:(A&&A.rmass!=null?A.rmass:null),
                  cpyLock:!!(B2&&B2._rodAngleLock)};
        }""")
        print("  C4 源 rmass=%s → 副本=%s ｜ C5 副本角度锁=%s" % (
            c45["srcMass"], c45["cpyMass"], c45["cpyLock"]))
        s.chk("C4 ★杆质量 rmass 随副本走（3）",
              c45["srcMass"] == 3 and c45["cpyMass"] == 3, str(c45))
        s.chk("C5 ★杆「固定角度」随副本走", c45["cpyLock"] is True, str(c45))

        # ---- C6 W 体既有继承不回退 ----
        c6 = pg.evaluate(r"""()=>{
          var W=window.__T.w;
          applyParam(W,PARAM_DEFS.wmass,2.4);
          applyParam(W,PARAM_DEFS.wfrict,0.35);
          applyParam(W,PARAM_DEFS.wbounc,0.7);
          var C=copyBody(W);
          return {m:C?C.mMul:null,f:C?C.wFrict:null,e:C?C.wBounc:null};
        }""")
        print("  C6 副本 mMul=%s μ=%s e=%s" % (c6["m"], c6["f"], c6["e"]))
        s.chk("C6 既有行为不回退：W 的 质量乘数 / μ / 弹性 仍随副本走",
              abs((c6["m"] or 0) - 2.4) < 1e-6 and abs((c6["f"] or 0) - 0.35) < 1e-6
              and abs((c6["e"] or 0) - 0.7) < 1e-6, str(c6))

        s.chk("C7 全程无 JS 异常", not s.pageerrors, str(s.pageerrors[:3]))
        print("R143Y_COPY_ALL_OK: %s" % (not s.failed))


if __name__ == "__main__":
    main()
