# -*- coding: utf-8 -*-
"""_diag_r143t_recval.py —— R143-t 探针：录屏的 `input` 事件到底**记不记**用户输入的值。

为什么要有它（用户 2026-10-17）：
    「有个老限制：录屏存的是画布上的物体，不存面板 DOM 状态。所以『长度设置里输入负数』
      这类条目，视频里只看得到画布那条线，看不到面板本身。（那这个老限制怎么解决）」
  实测旧录屏（`1792159017422`）：15 个 `input` 事件全是 `{"ty":"input","el":"INPUT"}` ——
  **一个字符都没记**。⇒ 只能看到「按了 9 次 Backspace」，不知道用户输的是 -1 还是 -100。
  本轮给 `recEv` 补了 `val`（当前值）+ `rl`（所在 `.prow` 的标签）。

判据：
  R1 录制中往参数面板的数字框里填 `-1` ⇒ 最新一条 `input` 事件必须带 `val == "-1"`
  R2 同一条必须带 `rl`，且 `rl` 含「杆」或「length」（证明认得出是"哪一行"，不是别的输入框）
  R3 **反向自检**：没在录制时（`REC.on === false`）派发同样的事件 ⇒ 事件数不增加
     （防「无条件写日志」这种看起来有数据的假绿）

运行：`python _diag_r143t_recval.py`    末行：`R143T_RECVAL_OK: True`
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "file:///" + os.path.join(HERE, "index.html").replace("\\", "/")

FAIL = []


def chk(name, ok, detail=""):
    print("%-6s %s   %s" % ("PASS" if ok else "FAIL", name, detail))
    if not ok:
        FAIL.append(name)


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_function("typeof recStart === 'function'", timeout=30000)
        pg.wait_for_timeout(300)

        # 造一根杆 → 打开它的参数面板
        ok = pg.evaluate("""()=>{
          var B=makeRod(W/2, H/2);
          if(!B) return {ok:false};
          openParams(B,null);
          var inp=document.querySelector('#prows input[type=number]');
          return {ok:!!inp, n:document.querySelectorAll('#prows input[type=number]').length,
                  first:inp?inp.value:null};
        }""")
        chk("P0 造出杆并打开参数面板（找到数字框）", ok.get("ok"), str(ok))

        # 录制中填 -1
        pg.evaluate("()=>{recStart();}")
        pg.wait_for_timeout(300)
        n0 = pg.evaluate("()=>REC.events.length")
        inp = pg.query_selector("#prows input[type=number]")
        inp.fill("-1")
        pg.wait_for_timeout(200)
        got = pg.evaluate("""()=>{
          var ev=REC.events.slice().reverse();
          for(var i=0;i<ev.length;i++){
            if(ev[i].ty==='input'||ev[i].ty==='change')return ev[i];
          }
          return null;
        }""")
        chk("R1 录制中填 -1 ⇒ input 事件带 val == '-1'",
            bool(got) and got.get("val") == "-1", str(got))
        chk("R2 同一条带 rl（行标签，认得出是杆长那一行）",
            bool(got) and bool(got.get("rl")) and ("杆" in (got.get("rl") or "") or
                                                  "length" in (got.get("rl") or "")),
            str((got or {}).get("rl")))

        # 反向自检：停止录制后再填，事件不该增加
        pg.evaluate("()=>{try{recStop&&recStop();}catch(e){} REC.on=false;}")
        n1 = pg.evaluate("()=>REC.events.length")
        inp2 = pg.query_selector("#prows input[type=number]")
        inp2.fill("-2")
        pg.wait_for_timeout(200)
        n2 = pg.evaluate("()=>REC.events.length")
        chk("R3 反向自检：未录制时不写事件（%d → %d）" % (n1, n2), n2 == n1, "")
        chk("Z 全程无 JS 异常", not errs, str(errs[:2]))
        b.close()

    ok = not FAIL
    print("R143T_RECVAL_OK: %s" % ok)
    sys.exit(0 if ok else 1)


main()
