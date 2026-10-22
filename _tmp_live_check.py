# -*- coding: utf-8 -*-
"""§C 指定的「读线上真值」工具 —— 用真实浏览器验 https://physics-sandbox-881.pages.dev/ 是否已切到目标代。

为什么不用 curl：本机沙盒对 `*.pages.dev` 直连被挡（curl 挂 4 分钟零字节）。
  另注：`pg.request.get()` 对该站也会卡在 chunked body（200 但流不结束）⇒ 必须用
  **页面内 `fetch()`**（走能通的网络栈）取原文，见下。

当前目标代 = **R143-s**（2026-10-17）：从线上回收站并入**第六批 21 条**（用户逐字：「帮我把 bug
  回收站里面新加的 bug 导出为视频，并且加到 bug 列表里面，**不需要进行机检**，只需要剔除掉无效信息的
  提交即可」）⇒ 回收站新增 25 条，剔掉 4 条只有 `.`/`55`/`BUG`/`2` 的无效提交 ⇒ **21 条**并入全表最前，
  状态一律「**未判定**」、备注一律**空串**。
  ⇒ 清单 **125 → 146 条**，分布 **未判定 21 / 待修复 89 / 已修复 32 / 待提交 4**。
  ★★本代 `APP_VER` **不变**（仍 R145）、`UPDATE_LOG` **未加条目**（用户没点名）——
     `REC_APP_VER` 也**不换代**，因为本地判据 B2 钉着「`REC_APP_VER == UPDATE_LOG[0].v`」。
     ⇒ 换代判据改用**清单三读数**：条数 146 / 首条 `1792207780880` / 未判定 21
       （旧版为 125 / `1791729903539` / 0 —— 三个都能一眼分开新旧，判别力不依赖版本串）。
  上一代 = **R143-c/d**（2026-10-14 第三轮，两步）。
  **R143-c** = 用户「把那些修复列表里面，已修复的项目，备注里关于最开始机检的说明都删掉」
  ⇒ **32 条「已修复」里 28 条去掉 `机检:<档位>｜` 前缀**（22 条保留人工结论、6 条变空串。
  **R143-d** = 用户「不要搞这么长段话，就直接已修复就行，我没特意说备注的不要自己搞一大段备注」
  ⇒ 把**我自写的 17 条修复结论**也清空；**保留用户点名给过原文的 9 条**
  （7 条「新版本复现过程中未发现有异常，可能在版本更新中已被修复」+ 2 条「2.0版本已修复，需刷新网页加载新资源」）。
  ⇒ 分布不变（未判定 0 / 待修复 89 / 已修复 32 / 待提交 4），但 **空备注 30 → 53**、
  **机检档位 40/40/8 → 26/29/5**。★未加 `UPDATE_LOG` 条目。
  ★★**判据 L**（已修复行带 `机检:` 的条数须为 0）—— 兼作最好的**换代判据**（旧版 28 ⇒ 新版 0）。
  ★**判据 F / G / I 里那三处「备注含 R133f / R135 / R138 已修复」已随结论清空改成「备注 == 空」**。
  上一代 = **R143-b**（已上线，提交 `1c055a3`）：① 工具行「设置」「保存」互换（判据 K）；
  ② 清单 15 条改状态（待修复 89 / 已修复 32 / 待提交 4）。
  R143（更早，提交 `e35a265`）：**存档功能**（保存/加载/导出/导入 + 命名·重命名）+ 通用状态捕获。
  ★历史（往下是历次目标代，只读档不删）：R140 =
  ① **清单状态口径改写**：**未机检 ⇒「未判定」；机检过（检出 / 未检出 / 无画面，一律）⇒「待修复」**；
     「已修复 / 待提交」是人工终态、不受重判 ⇒ 原 51 条「未判定」**全部改判「待修复」**，
     备注**一个字没动**。现分布 **待修复 84 / 已修复 19 / 待提交 2 / 未判定 0**。
  ② **设置面板两按钮互换落点**（用户「把设置里面 bug 记录和 bug 列表两个按钮换一下位置和样式」）：
     「Bug 修复列表」落进**「Bug 记录」标题行**并收成窄按钮（`.rbtn`）；开始记录 / 清空并重录
     独占**下一行**且放成通栏（`.rbtn.wbtn`）；`#recnote` 紧跟其下。**文案一字未改**。
     ★★首版误读成「上下对调」（把修复列表搬到标题**上方**独占一行）⇒ 孤立按钮、脱离板块，
       **用户截图打红**；本版已回修（判据 J 的 `sameRow` 就是为这次教训加的）。
  ③ **删除录屏复现台**（纯工具链改动，**不改产品任何运行时行为**）⇒ 视频工具改内存自建页。
  ④ ★R141（2026-10-12）：从回收站并入**第五批 20 条**（10-09 ~ 10-11 提交，全部「待修复」）。
  ⇒ `REC_APP_VER='R141'`，`BUGFIX_LIST` **125 条**、`已修复` 计 **19**、待修复 **104**、
  首条 = `1791729903539`（= 第五批最新一条，也是判据 I 的四行之首）。
  ★★R143-b（2026-10-14 第二轮）在这 125 条上改 15 条状态 ⇒ 现在 **已修复 32 / 待修复 89 /
  待提交 4 / 未判定 0**（首条仍是 `1791729903539`，第五批没被碰）。
  上一代 = **R141**（已上线；`REC_APP_VER='R141'`、清单 **125 条** / 首条 `1791729903539`）。
  ⑤ ★R142（2026-10-13）：**参数面板空白处可拖动**（用户点名的新功能）+ 用户点名给 `UPDATE_LOG`
     加了 1 条「参数面板现在可以自由拖动」⇒ `REC_APP_VER='R142'`，判据 D 变 **3 条**、
     `vers == ['R142','R140','R133b']`（★R141 那次**没加**条目，所以这是 R140 之后第一次变长）。

判据：
  A. 逐字节：线上原文剥掉 **Cloudflare Pages 自动注入的 Analytics beacon**（`*.pages.dev` 平台行为，
     一行 214 B，见 `CF_INJECT`）后，应与本地产品逐字节一致。
     ★★别把它当成「内容不一致」的假红（正是这个坑）。
  B. 运行时：REC_MS===30000 / BUGFIX_LIST.length===146 / recbtn / recnew / panelToggle 存在
  C. R133 新符号在位：trailAdopt / trailResetOn / trailInherit / retiredTrails / drawTrails
     / stepTrails / renderTrailSubview / TRAIL_CFG / TRAIL_SEG_MIN_PTS
  D. ★R145 更新记录：`UPDATE_LOG` **6 条**、`vers == ['R145','R144','R143','R142','R140','R133b']`
     （新的在最前）；且**更新通知红点**两处都亮（首访未读 ⇒ 设置齿轮带 `.upddot`、`#histbtn` 带 `.uphdot`）。
     ★旧口径（R133b 起）是「恰 1 条 = R133b」；R140 起每次**用户点名**加条目 ⇒ 规格随之变（见判据）。
     ★线上检查天然是**干净 context** ⇒ `localStorage` 为空 ⇒ 首访必为「未读」。
     ★R140b 追加：两个红点**各自独立**（齿轮键 `sandbox_upd_seen_g` / 历史键 `sandbox_upd_seen`
       ⇒ `__updUnread(键)` 两个都为真），且**圆心落在「边框中心线圆弧的 45° 点」**上
       （Δ = r·(1−1/√2) + b/(2√2)，判据 |Δx|,|Δy| ≤ 0.5px）。
       历史记录按钮在未打开的面板里 rect 为 0 ⇒ 用「临时点亮布局」量（见实现处注释），**不点按钮**。
  E. pageerror = 0
  F. 清单 **105** 条；首条编号 = `1791472362668`（实测，证明「最新在前」）；
     全表 `已修复` 计 **19**；且第三批那 4 条 R133f 已修复条目**在表内、状态「已修复」、备注含「R133f 已修复」**。
  G. ★R135b 新增：`1791296885048` 状态「已修复」且备注含「R135 已修复」；
     `1791105218810` **仍是「待修复」**且备注含「R135b 部分修复」（★不许把它读成已修复）。
  H. ★R137D 新增：`#bugshotgrab`（提交框的截图按钮）是**纯剪刀图标** —— `textContent` 去空白后为空
     且内含 `<svg>`（旧代会带「截图」两个字 ⇒ 这条同时证明线上真的换了代）。
  I. ★R143-s 改口径：**前 4 行 = 第六批**（编号 + 顺序精确 = `BUGFIX_HEAD4`，★一律 **「未判定」**
     + **备注空串**）。旧口径（R140/R141）是「第四/五批 + 待修复 + `机检:` 前缀」—— 形状**相反**。
  I2. ★R140 新增、R143-s 改期望：全表 **未判定 == 21**（R143-s 之前是 0；该取值专指「新并入、还没
     跑机检」那一档，第六批正好落进去）且 **待修复 == 89** —— 防止有人把口径悄悄改回去，
     也防止把第六批「提拔」成待修复（提拔后未判定会掉到 0 ⇒ 当场红）。
  I3. ★R143-b 新增：全表 **待提交 == 4**（2 + 2）—— 本轮第一次出现「一批里同时造出两种人工终态」
      ⇒ 单列一条防串味。
  J. ★R140 新增（同日回修过）：设置面板两按钮的 **同板块 + 顺序 + 宽窄** ——
     `#bugfixbtn` 与「Bug 记录」`.slab` **必须同属一个 `.srow`**（且标题在该行内靠前）、
     并排在 `#recbtn` **之前**；前者 class 不含 `wbtn`，后者含 `wbtn`；且 `#recnote` 在记录行**之后**。
     ★★为什么要钉 `sameRow`：只钉 DOM 序时，**坏布局（修复列表被拆成独立行、搬到标题上面）也满足该序**
       ⇒ 尺子空转（判据绿、画面坏）。这条是「改 UI 必须自己先看画面」那次教训的直接落点。

用法：
  D:/python3.12.1/python.exe _tmp_live_check.py               # 打线上正式域
  D:/python3.12.1/python.exe _tmp_live_check.py <URL>          # ★负对照：指向旧部署 URL，应判 ok=False
"""
import sys, io, re, hashlib, os

URL = "https://physics-sandbox-881.pages.dev/"
# ★负对照用：命令行给 URL 就覆盖（L071 双版本标定法 —— 拿上一代部署当负对照，证明新尺子仍有判别力）
URL_ARGV = sys.argv[1] if len(sys.argv) > 1 else None
URL = URL_ARGV or URL
LOCAL = r"D:/Workbuddy 工作文件/2026-09-03-15-20-58/index.html"
# 期望的 REC_APP_VER（改代时要一起改这里；线上不一致就说明部署没生效或版本串又漏改）
# ★★R143-q（2026-10-16 第十一批）：`R144` → **`R145`**。
#   本代第一次推送把 R143-e…q **十三批**一起带上线；`UPDATE_LOG[0]` 也由 R144 变 **R145**
#   （用户第十批点名加的一条「增加了说明书」）⇒ 判据 D 的条数 5 → **6**（见下面）。
APP_VER_EXPECT = "R145"
# ★★R143-s（2026-10-17）：清单 **125 → 146** 条（并入第六批 21 条）。
#   ★`APP_VER_EXPECT` **故意不动**（仍 R145）：本轮**没有**给 `UPDATE_LOG` 加条目（用户没点名），
#     `REC_APP_VER` 也**没换代** —— 而本地判据 B2 钉着 `REC_APP_VER == UPDATE_LOG[0].v`。
#     若在这里单方面把它抬到 R146，B2 就会红，而那是**尺子自相矛盾**、不是部署失败。
#     ⇒ 本代的「换代判据」改为**清单本身**：条数 146 / 首条 `1792207780880` / 未判定 21
#       （旧版分别是 125 / `1791729903539` / 0 ⇒ 三个读数各自都能一眼分开新旧）。
BUGFIX_N_EXPECT = 146
# ★R140：状态分布 —— **未判定 0**（该取值今后专指「新并入、还没跑机检」）／待修复 84
# ★R141：并入第五批 20 条（全为「待修复」）⇒ 待修复 84 + 20 = **104**；未判定仍 0。
# ★★R143-b（2026-10-14）：用户逐条把 **15 条**改状态 —— 13 条「待修复」→「已修复」、
#   2 条「待修复」→「待提交」⇒ 待修复 104 − 15 = **89**；已修复 19 + 13 = **32**；
#   待提交 2 + 2 = **4**；未判定仍 0、总数仍 **125**。
# ★★R143-s（2026-10-17）：第六批 21 条并入，**未跑机检** ⇒ 未判定 0 → **21**；待修复仍 **89**。
BUGFIX_TODO_EXPECT = 89
BUGFIX_UNDECIDED_EXPECT = 21
# ★首条编号**必须实测**（别凭印象写）：最新一条 ⇒ 同时证明「最新在前」的顺序约定
#   ★R137D：第三批首位 `1791382860938`（「666不知道怎么了」）已被清除 ⇒ 首条改为 `1791377428163`
#   ★★R138-E①：曾临时把**聊天登记**条 `1791470490935` 放成首条。
#   ★★R139：该条已按用户指示**撤回**（「口头的 bug 不要加进列表」）⇒ 首条改为**第四批**最新一条
#     `1791472362668`（2026-10-08 23:12 北京，线上回收站真提交、有录屏）。
#   ★★R141：第五批 20 条更新 ⇒ 首条改为 `1791729903539`（2026-10-11 22:45 北京）。
#   ★★R143-s：第六批 21 条更新 ⇒ 首条改为 `1792207780880`（2026-10-17 提交）。
BUGFIX_HEAD_EXPECT = "1792207780880"
# ★★R139：**第四批**4 条 —— 前 4 行必须**恰好**是它们（编号 + 顺序）。
#   ★★R140 改口径：这 4 行状态由「未判定」**改为「待修复」**（备注仍带 `机检:`，一个字没动）。
#   ★★R141：第五批 20 条插到最前 ⇒ `BUGFIX_HEAD4` 改为**第五批的头 4 条**（第四批的判据
#     仍在守卫里逐条钉住，见 `_verify_r132_10o_fixlist.py` U6d）。
#   ★★R143-s：第六批 21 条插到最前 ⇒ 再改为**第六批的头 4 条**；★它们的状态/备注形状
#     与前两批**相反** —— 一律「未判定」+ **备注空串**（用户明说「不需要进行机检」）。
BUGFIX_HEAD4 = ("1792207780880", "1792206864968", "1792206745801", "1792206643175")
# ★R138-E②/E③：这两条本轮真改产品代码修好 ⇒ 状态「已修复」+ 备注含 `R138 已修复`。
BUGFIX_R138_FIX = (("1791275665251", "R138 已修复"), ("1791279286977", "R138 已修复"))
# ★第三批里 4 条被判「已修复」的（右上角面板把手族，R133f）
BUGFIX_FIX_IDS = ("1791360957673", "1791345349922", "1791345277178", "1791344905133")
# ★R135b：两条本轮动的行 —— 必须「已修复 + 备注含 R135 已修复」/「待修复 + 备注含 R135b 部分修复」
BUGFIX_R135_FIX = ("1791296885048", "已修复", "R135 已修复")
BUGFIX_R135_PART = ("1791105218810", "待修复", "R135b 部分修复")
# ★R143-b：已修复 19 → **32**（+13）。
BUGFIX_FIXED_EXPECT = 32
# ★R143-b 新增：**待提交 2 → 4**（+2）。★这是新出现的「第四类状态计数」，以前没量过
#   —— 本轮用户第一次在一批里同时造出「已修复」和「待提交」两种终态 ⇒ 一并钉住，
#   防「状态改了但某一类串味」（比如把待提交写成待修复，本轮 U7 就会红）。
BUGFIX_PEND_EXPECT = 4
# ★R137D：提交框里的截图按钮 id（判据 H 用）
SHOT_ICON_ID = "bugshotgrab"
# Cloudflare Pages 对 *.pages.dev 自动注入的 Web Analytics beacon（平台行为，非产品内容）
CF_INJECT = re.compile(r"<!-- Cloudflare Pages Analytics -->.*?Cloudflare Pages Analytics -->", re.S)

try:
    from playwright.sync_api import sync_playwright
except Exception as ex:
    print("IMPORT_FAIL: %s" % ex)
    sys.exit(2)


def norm(b):
    """剥 CRLF + 剥 Cloudflare 注入，返回 bytes。"""
    b = b.replace(b"\r\n", b"\n")
    s = b.decode("utf-8", "replace")
    s = CF_INJECT.sub("", s)
    return s.encode("utf-8")


# 本地基线
try:
    with io.open(LOCAL, "rb") as f:
        l_raw = f.read()
    l_norm = norm(l_raw)
    l_md5 = hashlib.md5(l_norm).hexdigest()
    l_sha = hashlib.sha256(l_norm).hexdigest()
    print("本地产品  原始字节=%d  归一后=%d  md5=%s" % (len(l_raw), len(l_norm), l_md5))
except Exception as ex:
    print("LOCAL_FAIL: %s" % ex)
    sys.exit(2)

with sync_playwright() as p:
    # ★2026-10-09：Chromium **不读** HTTP(S)_PROXY 环境变量 ⇒ 本机直连 `*.pages.dev` 超时时，
    #   必须显式把代理传给 launch。默认（不设该变量）行为完全不变，避免影响历史口径。
    _px = os.environ.get("LIVE_CHECK_PROXY")
    _kw = {"proxy": {"server": _px}} if _px else {}
    if _px:
        print("PROXY = %s" % _px)
    br = p.chromium.launch(**_kw)
    pg = br.new_page(viewport={"width": 1400, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    try:
        resp = pg.goto(URL, wait_until="domcontentloaded", timeout=120000)
    except Exception as ex:
        print("GOTO_FAIL: %s" % ex)
        try: br.close()
        except Exception: pass
        sys.exit(2)

    print("HTTP = %s   FINAL_URL = %s" % (resp.status if resp else None, pg.url))
    pg.wait_for_timeout(1500)

    # A. 逐字节（页面内 fetch + 就地 SHA-256，归一 = 剥 CRLF + 剥 CF 注入）
    a_ok = None
    try:
        res = pg.evaluate("""async () => {
          try {
            const r = await fetch(location.href + '?t=' + Date.now(), {cache:'no-store'});
            const buf = await r.arrayBuffer();
            let u8 = new Uint8Array(buf);
            // 剥 CRLF
            let t = new Uint8Array(u8.length), n = 0;
            for (let i=0;i<u8.length;i++){ if(u8[i]===13 && u8[i+1]===10) continue; t[n++]=u8[i]; }
            t = t.subarray(0,n);
            // 剥 Cloudflare Analytics 注入（按文本标记整段删除）
            let s = new TextDecoder().decode(t);
            const before = s.length;
            s = s.replace(/<!-- Cloudflare Pages Analytics -->[\\s\\S]*?Cloudflare Pages Analytics -->/g, '');
            const dropped = before - s.length;
            const out = new TextEncoder().encode(s);
            const h = await crypto.subtle.digest('SHA-256', out);
            const hex = Array.from(new Uint8Array(h)).map(b=>b.toString(16).padStart(2,'0')).join('');
            return {len: out.length, dropped: dropped, sha256: hex, status: r.status};
          } catch(e){ return {err:String(e)}; }
        }""")
        if res and "sha256" in res:
            a_ok = (res["sha256"] == l_sha)
            print("线上产品  归一后字节=%d（剥 CF 注入 %d B）sha256=%s" % (res["len"], res["dropped"], res["sha256"]))
            print("A 逐字节一致 = %s" % a_ok)
        else:
            print("A 取值失败: %s" % res)
    except Exception as ex:
        print("A_FAIL: %s" % ex)

    # B/C/D 运行时
    try:
        # ★R140b：先点开工具行 —— 齿轮按钮藏在默认收起的 `.trow` 里，不点开则它的 rect 全 0，
        #   红点「圆心压框角」这条几何读数就量不到（红点 class 与 -- 判据本身不受影响）。
        try:
            pg.click("#ttoggle")
            pg.wait_for_timeout(400)
        except Exception as _ex:
            print("ttoggle 点击失败（几何读数可能不可测）: %s" % _ex)
        r = pg.evaluate("""()=>({
          recMs: (typeof REC_MS!=='undefined')?REC_MS:null,
          appVer: (typeof REC_APP_VER!=='undefined')?REC_APP_VER:null,
          fixN: (typeof BUGFIX_LIST!=='undefined')?BUGFIX_LIST.length:null,
          fixHead: (typeof BUGFIX_LIST!=='undefined'&&BUGFIX_LIST[0])?BUGFIX_LIST[0][0]:null,
          fixFixed: (typeof BUGFIX_LIST!=='undefined')?BUGFIX_LIST.filter(function(x){return x[2]==='已修复';}).length:null,
          fixTodo: (typeof BUGFIX_LIST!=='undefined')?BUGFIX_LIST.filter(function(x){return x[2]==='待修复';}).length:null,
          fixUndecided: (typeof BUGFIX_LIST!=='undefined')?BUGFIX_LIST.filter(function(x){return x[2]==='未判定';}).length:null,
          fixPend: (typeof BUGFIX_LIST!=='undefined')?BUGFIX_LIST.filter(function(x){return x[2]==='待提交';}).length:null,
          /* ★R143-c 判据 L：**已修复行不许再带 `机检:` 前缀** —— 用户这一轮要求把已修复条目的
             机检说明删掉。★这条同时是最好的**换代判据**：旧版（R143-b）会有 **28** 条命中，
             新版是 **0**；部署没生效时它第一个红。 */
          fixNoTier: (typeof BUGFIX_LIST!=='undefined')?BUGFIX_LIST.filter(function(x){return x[2]==='已修复' && String(x[3]||'').indexOf('机检:')===0;}).length:null,
          /* ★R143-b 判据 K：工具行「保存」必须紧邻「设置」**左边**（用户点名互换）。
             ★只判 DOM 序 + 水平关系，不判像素间距 —— 换行/flex 会让坐标读数不稳，
               而「谁在谁左边」由 indexOf + rect 双证足够（本地 S1a 用的是同一套口径）。 */
          tRow: (function(){
            var row=document.getElementById('trow'); if(!row)return null;
            var sv=row.querySelector('[data-tool="save"]'), st=row.querySelector('[data-tool="settings"]');
            if(!sv||!st)return null;
            var kids=[].slice.call(row.querySelectorAll('.tbtn'));
            var a=sv.getBoundingClientRect(), b=st.getBoundingClientRect();
            return {adj: kids.indexOf(st)===kids.indexOf(sv)+1,
                    svLeftOfSt: Math.round(a.left) <= Math.round(b.left),
                    nBtn: kids.length};
          })(),
          /* ★R140-②：设置面板两按钮的**同板块 + 顺序 + 宽窄**（判据 J）
             ★★修正：加钉「同板块」（`slab.parentNode === fix.parentNode`）——
                DOM 序挡不住「换行/归属」错：首版坏布局里序完全一样、只是被拆成独立行搬到标题上面。 */
          setBtns: (function(){
            var a=document.getElementById('bugfixbtn'), b=document.getElementById('recbtn'),
                n=document.getElementById('recnote');
            if(!a||!b)return null;
            var F=Node.DOCUMENT_POSITION_FOLLOWING;
            var slabs=document.querySelectorAll('#smenu .slab'), slab=null;
            for(var i=0;i<slabs.length;i++) if(slabs[i].textContent.trim()==='Bug 记录') slab=slabs[i];
            return {order: ((a.compareDocumentPosition(b)&F)?'fix_first':'rec_first'),
                    fixCls: String(a.className||''), recCls: String(b.className||''),
                    sameRow: !!(slab && slab.parentNode === a.parentNode),
                    slabBeforeFix: !!(slab && (slab.compareDocumentPosition(a)&F)),
                    noteAfterRec: n? !!((b.compareDocumentPosition(n)&F)) : null};
          })(),
          fixB3: (typeof BUGFIX_LIST!=='undefined')?BUGFIX_LIST.map(function(x){return [x[0],x[2],String(x[3]||'')];}).filter(function(x){return ['1791360957673','1791345349922','1791345277178','1791344905133'].indexOf(x[0])>=0;}):null,
          fixR135: (typeof BUGFIX_LIST!=='undefined')?BUGFIX_LIST.map(function(x){return [x[0],x[2],String(x[3]||'')];}).filter(function(x){return ['1791296885048','1791105218810'].indexOf(x[0])>=0;}):null,
          fixHead4: (typeof BUGFIX_LIST!=='undefined')?BUGFIX_LIST.slice(0,4).map(function(x){return [x[0],x[2],String(x[3]||'')];}):null,
          fixR138: (typeof BUGFIX_LIST!=='undefined')?BUGFIX_LIST.map(function(x){return [x[0],x[2],String(x[3]||'')];}).filter(function(x){return ['1791275665251','1791279286977'].indexOf(x[0])>=0;}):null,
          recBtn: !!document.getElementById('recbtn'),
          recNew: !!document.getElementById('recnew'),
          panelToggle: !!document.getElementById('panelToggle'),
          shotIcon: (function(){var e=document.getElementById('bugshotgrab');
            if(!e)return null;
            return {text:String(e.textContent||'').trim(), hasSvg:!!e.querySelector('svg')};})(),
          upd0: (typeof UPDATE_LOG!=='undefined'&&UPDATE_LOG[0])?UPDATE_LOG[0].v:null,
          /* ★R140：更新记录条数/版本序 + 红点（判据 D） */
          updN: (typeof UPDATE_LOG!=='undefined')?UPDATE_LOG.length:null,
          updVers: (typeof UPDATE_LOG!=='undefined')?UPDATE_LOG.map(function(u){return u.v;}):null,
          updDot: (function(){
            /* ★R140b：两个红点各自独立（齿轮键 `…_g` / 历史键 `…`），且位置要钉在**框的右上角**。
               ★几何读数只在按钮**可测**时才有意义（.trow 收起时 rect 全 0）⇒ 调用方先点开工具行。 */
            var KG=(typeof __UPD_SEEN_G_KEY==='string')?__UPD_SEEN_G_KEY:null,
                KH=(typeof __UPD_SEEN_KEY==='string')?__UPD_SEEN_KEY:null,
                U=(typeof __updUnread==='function')?__updUnread:null;
            var g=document.querySelector('.tbtn[data-tool="settings"]'),
                h=document.getElementById('histbtn');
            if(!g||!h)return null;
            function corner(el){
              /* ★R140b-2 口径：圆心要落在**边框中心线圆弧的 45° 点**上，不是外框直角顶点。
                 Δ = r·(1−1/√2) + b/(2√2)（r=外圆角半径、b=边框宽）⇒ 期望点 = (右−Δ, 上+Δ)。 */
              var s=getComputedStyle(el,'::after'), w=parseFloat(s.width)||0, hh=parseFloat(s.height)||0;
              var b=el.getBoundingClientRect();
              if(!w||!hh||!b.width)return {w:0,dx:null,dy:null,measurable:false};
              var cs=getComputedStyle(el);
              var pr=parseFloat(cs.borderRightWidth)||0, pt=parseFloat(cs.borderTopWidth)||0;
              var padR=b.right-pr, padT=b.top+pt;
              var r=parseFloat(cs.borderTopRightRadius)||0, bw=(pr+pt)/2;
              var delta=r*(1-1/Math.SQRT2)+bw/(2*Math.SQRT2);
              var cx=padR-(parseFloat(s.right)||0)-w/2, cy=padT+(parseFloat(s.top)||0)+hh/2;
              return {w:w, r:r, delta:+delta.toFixed(3),
                      dx:+(cx-(b.right-delta)).toFixed(2), dy:+(cy-(b.top+delta)).toFixed(2),
                      measurable:true};
            }
            return {g:g.classList.contains('upddot'), h:h.classList.contains('uphdot'),
                    unreadG:U&&KG?U(KG):null, unreadH:U&&KH?U(KH):null,
                    cornerG:corner(g), cornerH:corner(h)};
          })(),
          trailAdopt: (typeof trailAdopt!=='undefined'),
          trailResetOn: (typeof trailResetOn!=='undefined'),
          trailInherit: (typeof trailInherit!=='undefined'),
          retiredTrails: (typeof retiredTrails!=='undefined'),
          drawTrails: (typeof drawTrails!=='undefined'),
          stepTrails: (typeof stepTrails!=='undefined'),
          renderTrailSubview: (typeof renderTrailSubview!=='undefined'),
          TRAIL_CFG: (typeof TRAIL_CFG!=='undefined'),
          trailSegMinPts: (typeof TRAIL_SEG_MIN_PTS!=='undefined')?TRAIL_SEG_MIN_PTS:null
        })""")
    except Exception as ex:
        print("EVAL_FAIL: %s" % ex)
        r = {}

    print("--- 运行时真值 ---")
    for k in ("recMs", "appVer", "fixN", "fixHead", "fixFixed", "fixTodo", "fixUndecided", "fixPend",
              "fixB3", "fixR135", "fixHead4", "fixR138", "setBtns",
              "recBtn", "recNew", "panelToggle",
              "shotIcon", "upd0", "updN", "updVers", "updDot",
              "trailAdopt", "trailResetOn", "trailInherit", "retiredTrails",
              "drawTrails", "stepTrails", "renderTrailSubview", "TRAIL_CFG", "trailSegMinPts"):
        print("  %-18s = %s" % (k, r.get(k)))

    print("PAGEERRORS = %d" % len(errs))
    for e in errs[:3]:
        print("  ! %s" % e)

    symbols_ok = all(r.get(k) is True for k in (
        "trailAdopt", "trailResetOn", "trailInherit", "retiredTrails",
        "drawTrails", "stepTrails", "renderTrailSubview", "TRAIL_CFG"))
    ver_ok = (r.get("appVer") == APP_VER_EXPECT)
    b3 = {x[0]: (x[1], x[2]) for x in (r.get("fixB3") or [])}
    # ★★R143-d：这三条的「备注含 XX 已修复」断言**已随结论被清空而失效** ⇒ 改成
    #   「状态 = 已修复 ∧ 备注 = 空」（钉的仍是同一批编号，只是把「标记」换成「空」）。
    b3_ok = (len(b3) == len(BUGFIX_FIX_IDS)
             and all(b3.get(i, ("", ""))[0] == "已修复" for i in BUGFIX_FIX_IDS)
             and all(b3.get(i, ("", ""))[1] == "" for i in BUGFIX_FIX_IDS))
    r135 = {x[0]: (x[1], x[2]) for x in (r.get("fixR135") or [])}
    r135_ok = (len(r135) == 2
               and r135.get(BUGFIX_R135_FIX[0], ("", ""))[0] == BUGFIX_R135_FIX[1]
               and r135.get(BUGFIX_R135_FIX[0], ("", ""))[1] == ""        # ★R143-d：结论已清空
               and r135.get(BUGFIX_R135_PART[0], ("", ""))[0] == BUGFIX_R135_PART[1]
               and BUGFIX_R135_PART[2] in r135.get(BUGFIX_R135_PART[0], ("", ""))[1])
    # ★★R141 判据 I：**前 4 行 = 第五批**（编号 + 顺序精确）且一律 **「待修复」** + 备注带 `机检:`；
    #   ★同一条判据里一并钉住 R138-E②/E③ 那两条「已修复 + R138 已修复」（它们**仍在**，只是不再最前）。
    head4 = r.get("fixHead4") or []
    # ★★R143-s：第六批头 4 行 = 「未判定」+ **备注空串**（旧两批是「待修复」+ `机检:` 前缀）。
    head4_ok = (len(head4) == 4 and [x[0] for x in head4] == list(BUGFIX_HEAD4)
                and all(x[1] == "未判定" and x[2] == "" for x in head4))
    # ★★R141 判据 I2：状态分布 —— 未判定 **必须显式 == 21**（R143-s 起；R140~R143-b 时为 0）；
    #   待修复 == 89。将来谁把口径改回去、或把第六批偷偷提拔成「待修复」，这里当场红。
    todo_ok = (r.get("fixUndecided") == BUGFIX_UNDECIDED_EXPECT
               and r.get("fixTodo") == BUGFIX_TODO_EXPECT)
    # ★★R140 判据 J：设置面板两按钮 **同板块** + 顺序 + 宽窄
    #   （用户「把设置里面 bug 记录和 bug 列表两个按钮换一下位置和样式」⇒ 两颗按钮**互换落点**：
    #    修复列表落进「Bug 记录」标题行且变窄；开始记录独占下一行且通栏。）
    #   ★★修正：首版只钉「DOM 序」（修复列表在记录按钮之前）—— 而**坏布局也满足该序**
    #     ⇒ 尺子空转（判据绿、画面坏，用户截图打红）。现加钉 **sameRow**（与「Bug 记录」标题同一 `.srow`）。
    sb = r.get("setBtns") or {}
    set_ok = (sb.get("order") == "fix_first"
              and sb.get("sameRow") is True
              and sb.get("slabBeforeFix") is True
              and "wbtn" not in sb.get("fixCls", "")
              and "wbtn" in sb.get("recCls", "")
              and sb.get("noteAfterRec") is True)
    # ★★R140 判据 D：更新记录 **2 条**、新的在最前；更新红点两处都亮（首访未读）。
    #   旧口径（R133b 起）=「恰 1 条 = R133b」；R140 用户点名加一条 ⇒ 规格变更。
    #   ★线上检查天然是干净 context ⇒ localStorage 为空 ⇒ 必为「未读」。
    ud = r.get("updDot") or {}
    cg = ud.get("cornerG") or {}

    def _corner_ok(c):
        return (c.get("measurable", True) is True
                and abs(c.get("dx") if c.get("dx") is not None else 99) <= 0.5
                and abs(c.get("dy") if c.get("dy") is not None else 99) <= 0.5)

    # ★R140b：历史记录按钮在**未打开**的设置面板里（`#smenu{display:none}`）⇒ rect 为 0、量不到。
    #   用「临时点亮布局」（`display:block` + `visibility:hidden`）量它的红点位置：
    #   **不点任何按钮、不改产品状态**，撤掉 style 后页面完全复原。
    try:
        ch = pg.evaluate("""()=>{
          var st=document.createElement('style');
          st.textContent='#smenu{display:block!important;visibility:hidden!important}';
          document.head.appendChild(st);
          var h=document.getElementById('histbtn'), s=getComputedStyle(h,'::after');
          var w=parseFloat(s.width)||0, hh=parseFloat(s.height)||0, b=h.getBoundingClientRect();
          var cs=getComputedStyle(h);
          var pr=parseFloat(cs.borderRightWidth)||0, pt=parseFloat(cs.borderTopWidth)||0;
          var padR=b.right-pr, padT=b.top+pt;
          var r=parseFloat(cs.borderTopRightRadius)||0, bw=(pr+pt)/2;
          var delta=r*(1-1/Math.SQRT2)+bw/(2*Math.SQRT2);
          var cx=padR-(parseFloat(s.right)||0)-w/2, cy=padT+(parseFloat(s.top)||0)+hh/2;
          var out={w:w, r:r, delta:+delta.toFixed(3),
                   dx:+(cx-(b.right-delta)).toFixed(2), dy:+(cy-(b.top+delta)).toFixed(2)};
          st.remove();
          return out;
        }""")
    except Exception as _ex:
        ch = {"err": str(_ex)}
    #   旧口径（R133b 起）=「恰 1 条 = R133b」；R140 用户点名加一条 ⇒ 规格变更。
    #   ★线上检查天然是干净 context ⇒ localStorage 为空 ⇒ 两个红点都必为「未读」。
    #   ★R140b 新增：两个红点各自独立（齿轮键 `…_g` / 历史键 `…`），且**圆心压框角**（Δ ≤ 0.5px）。
    #   ★★R143-q（第十一批）：`UPDATE_LOG` 由 5 条 → **6 条**（用户第十批点名加「增加了说明书」，
    #     版本号 `R145`）⇒ `updN` 4→**6**、`updVers` 六元素。旧口径（R143-c/d 那代）是 4 条。
    upd_ok = (r.get("updN") == 6
              and (r.get("updVers") or []) == ["R145", "R144", "R143", "R142", "R140", "R133b"]
              and ud.get("g") is True and ud.get("h") is True
              and ud.get("unreadG") is True and ud.get("unreadH") is True
              and _corner_ok(cg) and _corner_ok(ch))
    r138 = {x[0]: (x[1], x[2]) for x in (r.get("fixR138") or [])}
    r138_ok = (len(r138) == len(BUGFIX_R138_FIX)
               and all(r138.get(i, ("", ""))[0] == "已修复" for i, _ in BUGFIX_R138_FIX)
               and all(r138.get(i, ("", ""))[1] == "" for i, _ in BUGFIX_R138_FIX))
    # ★★R143-b 判据 I3：**待提交 == 4** —— 本轮第一次出现「一批里同时造出两种人工终态」
    #   ⇒ 单独钉住「待提交」这一类，防串味（把待提交写成待修复/已修复都会当场红）。
    pend_ok = (r.get("fixPend") == BUGFIX_PEND_EXPECT)
    # ★★R143-b 判据 K：工具行「保存」紧邻「设置」**左边**（本轮 ① 号改动；R143 首版是右边）
    tr = r.get("tRow") or {}
    trow_ok = (tr.get("adj") is True and tr.get("svLeftOfSt") is True)
    # ★★R143-c 判据 L：已修复行**不许**再带 `机检:` 前缀（应为 0；旧版是 28 ⇒ 兼作换代判据）
    notier_ok = (r.get("fixNoTier") == 0)
    fix_ok = (r.get("fixN") == BUGFIX_N_EXPECT
              and r.get("fixHead") == BUGFIX_HEAD_EXPECT
              and r.get("fixFixed") == BUGFIX_FIXED_EXPECT
              and b3_ok and r135_ok and head4_ok and r138_ok and todo_ok and pend_ok)
    print("APP_VER 期望 %s ⇒ %s" % (APP_VER_EXPECT, ver_ok))
    print("F 清单 期望 %d 条 / 首条 %s / 已修复 %d / R133f 4 条入表并备注 ⇒ %s"
          % (BUGFIX_N_EXPECT, BUGFIX_HEAD_EXPECT, BUGFIX_FIXED_EXPECT, fix_ok))
    print("G R135b 两行（%s 已修复 / %s 待修复）⇒ %s" % (BUGFIX_R135_FIX[0], BUGFIX_R135_PART[0], r135_ok))
    # ★R141 判据 I：**第六批**前 4 行（R143-s 起：「未判定」+ 备注空）
    print("I R143-s 第六批前 4 行（%s）⇒ %s   %s"
          % (" / ".join(BUGFIX_HEAD4), head4_ok, head4))
    print("I2 未判定==%d 且 待修复==%d ⇒ %s   (未判定=%s 待修复=%s)"
          % (BUGFIX_UNDECIDED_EXPECT, BUGFIX_TODO_EXPECT, todo_ok,
             r.get("fixUndecided"), r.get("fixTodo")))
    # ★R143-b 判据 I3：待提交计数
    print("I3 R143-b 待提交==%d ⇒ %s   (待提交=%s)"
          % (BUGFIX_PEND_EXPECT, pend_ok, r.get("fixPend")))
    print("J R140 设置按钮（修复列表与「Bug 记录」同排且窄 / 记录在下且通栏 / recnote 在其后）⇒ %s   %s"
          % (set_ok, sb))
    print("D R143 更新记录 4 条 + 红点两处亮且圆心落在边框中心线圆弧 45° 点（各自独立）⇒ %s  "
          "vers=%s 齿轮=%s 历史=%s" % (upd_ok, r.get("updVers"), cg, ch))
    print("I R138 两条已修复（%s）⇒ %s   %s"
          % (" / ".join(i for i, _ in BUGFIX_R138_FIX), r138_ok, r138))
    # ★R137D 判据 H：截图按钮 = 纯剪刀图标（无文字 + 有 svg）
    si = r.get("shotIcon") or {}
    shot_ok = (si.get("text") == "" and si.get("hasSvg") is True)
    print("H R137D 截图按钮=纯剪刀图标（无文字 + 有 svg）⇒ %s   %s" % (shot_ok, si))
    # ★R143-b 判据 K：工具行按钮顺序
    print("K R143-b 工具行「保存」紧邻「设置」左边 ⇒ %s   %s" % (trow_ok, tr))
    # ★R143-c 判据 L：已修复行不带机检前缀
    print("L R143-c 已修复行仍带 `机检:` 前缀的条数 == 0 ⇒ %s   (%s)" % (notier_ok, r.get("fixNoTier")))
    ok = (r.get("recMs") == 30000 and fix_ok and r.get("recBtn") is True
          and r.get("recNew") is True and symbols_ok and ver_ok and len(errs) == 0
          and shot_ok and set_ok and upd_ok and trow_ok and notier_ok
          and (a_ok is True))
    print("LIVE_IS_R133_SERIES: %s" % ok)

    try: br.close()
    except Exception: pass
    sys.exit(0 if ok else 1)
