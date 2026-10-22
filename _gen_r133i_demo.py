# -*- coding: utf-8 -*-
"""_gen_r133i_demo.py —— 把 R133i 的三组回放截图 + 判定数据生成一张自包含的演示页。

输入（全部由回放器产出，本脚本只读不写产品）：
  _shot_r133i_fix/     —— 同一段录屏回放到**修复后**产品的 6 个时刻
  _shot_r133i_prefix/  —— 同一段录屏回放到**修复前**备份的 6 个时刻
  _shot_r133i_demo/    —— 用户原文件（rec_2026-10-07-08-20-38.json）的回放
输出：R133i_回放演示.html（图片按 base64 内嵌，单文件可带走）
"""
import base64
import io
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

STAGES = [
    (3000, "① 开轨迹", "右键 →「参数」；面板里「运动轨迹」开关点亮"),
    (4400, "② 甩向顶墙", "抓住 m 猛甩 529px，撞上顶墙"),
    (4900, "③ 撞碎", "撞碎成自由字母；轨迹**继承**过来（这一步两版都一样）"),
    (5300, "④ 拖动碎块", "按住碎出的字母往下拖"),
    (6200, "⑤ 松手 —— 关键一步", "松手 ⇒ 字母被**原地提升成体**（宿主换了）"),
    (7500, "⑥ 残局", "停手后的最终状态"),
]

USER_SHOTS = [
    (7600, "开轨迹", "面板里点轨迹开关"),
    (12460, "猛甩起手", "第三次猛甩——录屏里就是这一记把字符撞碎的"),
    (13025, "撞碎瞬间", "录屏在这一刻 `fl` 由 1 条变 2 条（碎出新字母）"),
    (15450, "松手提升", "录屏在这一刻碎块的 `bd` 变 1（被提升成体）"),
    (21300, "停录", "收尾"),
]


def b64(path):
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def find(d, t):
    for fn in sorted(os.listdir(d)):
        if fn.startswith("t%07d" % t):
            return os.path.join(d, fn)
    return None


def cards(shot_dir, stages, cls):
    out = []
    for (t, title, cap) in stages:
        p = find(shot_dir, t)
        if not p:
            continue
        out.append(
            '<figure class="shot %s"><div class="frame"><img src="%s" alt="%s"></div>'
            '<figcaption><b>%s</b><span>%s</span></figcaption></figure>'
            % (cls, b64(p), title, title, cap))
    return "\n".join(out)


def main():
    rows = []
    for (t, title, cap) in STAGES:
        pf = find(os.path.join(HERE, "_shot_r133i_fix"), t)
        pp = find(os.path.join(HERE, "_shot_r133i_prefix"), t)
        if not (pf and pp):
            continue
        rows.append(
            '<div class="ab">'
            '<div class="abhead"><span class="stage">%s</span><span class="cap">%s</span></div>'
            '<div class="abpair">'
            '<figure class="shot"><div class="frame"><img src="%s" alt=""></div>'
            '<figcaption class="ok">修复后（R133h）</figcaption></figure>'
            '<figure class="shot"><div class="frame"><img src="%s" alt=""></div>'
            '<figcaption class="bad">修复前（R133g 备份）</figcaption></figure>'
            '</div></div>'
            % (title, cap, b64(pf), b64(pp)))

    user_cards = cards(os.path.join(HERE, "_shot_r133i_demo"), USER_SHOTS, "u")

    html = PAGE.replace("@@AB@@", "\n".join(rows)).replace("@@USER@@", user_cards)
    # caption / 表格里写的 `**加粗**` 要落成真正的 <b>（base64 字母表里没有 `*`，全局替换安全）
    html = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html, flags=re.S)
    out = os.path.join(HERE, "R133i_回放演示.html")
    io.open(out, "w", encoding="utf-8").write(html)
    print("written %s (%d KB)" % (out, os.path.getsize(out) // 1024))


PAGE = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bug 录屏回放演示 · R133i</title>
<style>
  :root{--ink:#241f1b;--dim:#6f665e;--line:#e2dbd2;--bg:#faf6f1;--card:#fff;
        --ok:#1a7f4b;--bad:#b3341f;--accent:#8a5a2b;}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
       font:15px/1.65 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;}
  .wrap{max-width:1120px;margin:0 auto;padding:40px 28px 72px}
  h1{font-size:26px;margin:0 0 6px;letter-spacing:.3px}
  .sub{color:var(--dim);font-size:13.5px;margin-bottom:26px}
  h2{font-size:18px;margin:44px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--line)}
  h3{font-size:15px;margin:26px 0 10px;color:var(--accent)}
  p{margin:10px 0}
  .verdict{background:var(--card);border:1px solid var(--line);border-radius:12px;
           padding:6px 20px 16px;box-shadow:0 1px 2px rgba(0,0,0,.03)}
  .verdict ol{margin:14px 0 4px;padding-left:22px}
  .verdict li{margin:9px 0}
  .kbd{font:12.5px/1.5 ui-monospace,Consolas,monospace;background:#f1ece5;
       border:1px solid var(--line);border-radius:5px;padding:1px 6px}
  .ab{background:var(--card);border:1px solid var(--line);border-radius:12px;
      padding:16px 18px 6px;margin:16px 0}
  .abhead{display:flex;gap:12px;align-items:baseline;flex-wrap:wrap;margin-bottom:12px}
  .stage{font-weight:650}
  .cap{color:var(--dim);font-size:13.5px}
  .abpair{display:grid;grid-template-columns:1fr 1fr;gap:14px}
  figure.shot{margin:0}
  .frame{background:#f4efe8;border:1px solid var(--line);border-radius:9px;overflow:hidden}
  .frame img{display:block;width:100%;height:auto}
  figcaption{font-size:12.5px;color:var(--dim);padding:7px 2px 10px}
  figcaption.ok{color:var(--ok);font-weight:600}
  figcaption.bad{color:var(--bad);font-weight:600}
  .ugrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}
  table{border-collapse:collapse;width:100%;margin:14px 0;font-size:14px;
        background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
  th,td{border-bottom:1px solid var(--line);padding:9px 12px;text-align:left;vertical-align:top}
  th{background:#f5f0e9;font-weight:600;font-size:13px}
  tr:last-child td{border-bottom:none}
  td.ok{color:var(--ok);font-weight:600}
  td.bad{color:var(--bad);font-weight:600}
  code{font:12.5px/1.5 ui-monospace,Consolas,monospace;background:#f1ece5;
       border:1px solid var(--line);border-radius:4px;padding:1px 5px}
  .note{color:var(--dim);font-size:13.5px}
  .tag{display:inline-block;font-size:11.5px;padding:1px 8px;border-radius:99px;
       border:1px solid var(--line);background:#f5f0e9;color:var(--dim)}
</style></head><body><div class="wrap">

<h1>Bug 录屏回放演示</h1>
<div class="sub">产品 <span class="kbd">index.html</span> · R133h ·
录屏 <span class="kbd">rec_2026-10-07-08-20-38.json</span>（173 事件 / 3075 帧 / 21.3 s）</div>

<div class="verdict">
<ol>
  <li><b>「字符撞墙后轨迹自动关闭」已修，并被这次回放逐帧复原。</b>
      修复前：松手那一刻轨迹当场关闭、<b>28 个采样点全丢</b>；修复后：<b>28 个点原样过户</b>，线条不断。</li>
  <li><b>bug 记录 / 回放功能可用。</b>你那份录屏重放后元素命中 <b>24/37</b>，
      「体 ↔ 自由字母」的切换时刻与录屏的 <code>fl</code> / <code>bd</code> 标记一一对上，全程 <b>0 个 JS 异常</b>。</li>
  <li><b>你那份文件"看不见主角"不是回放器的锅。</b>它是修复前的产品录的，
      当时 <code>recSnap</code> 把「无 Matter 镜像的字母体」整类跳过了 —— 3075 帧里 <code>bs</code> 一帧都没非空。
      已修；用修复后的产品把同一段操作重录，<b>475 帧里 307 帧有内容</b>。</li>
</ol>
</div>

<h2>一、回放录像（左右同屏，同一份录屏）</h2>
<p class="note">左边是修复后的产品，右边是修复前的备份，<b>同一份输入、同一套操作</b>。
注意第 10 秒前后：左边那条轨迹线一直在，右边在「松手」那一刻断掉。</p>
<video controls preload="metadata" style="width:100%;border:1px solid var(--line);border-radius:10px;background:#000">
  <source src="_vid_r133i/R133i_回放对照.mp4" type="video/mp4">
  你的浏览器不支持内嵌视频，直接打开 <code>R133i_回放对照.mp4</code>。
</video>
<p class="note">单机位版本：<code>R133i_回放_修复后.mp4</code> / <code>R133i_回放_修复前.mp4</code>。</p>

<h2>二、逐时刻对照（同一段录屏，回放到两个版本上）</h2>
<p class="note">用修复后的产品把用户那套操作重录一份（<code>_diag_r133i_scenario_rec.json</code>），
再把这份录屏分别回放到<b>修复后</b>与<b>修复前</b>两份产品上，逐时刻截图。
左右两边是<b>同一份输入</b>、<b>同一套操作</b>，唯一变量是产品版本。</p>
@@AB@@

<h3>关键差异（回放时间线里读出来的）</h3>
<table>
<tr><th>时刻</th><th>修复后 index.html</th><th>修复前 R133g 备份</th></tr>
<tr><td>撞碎后（自由字母 F0）</td><td class="ok">on=1 en=True pts=1</td><td class="ok">on=1 en=True pts=1</td></tr>
<tr><td>松手提升后（新宿主体 B0）</td>
    <td class="ok">on=1 en=True <b>pts=28</b></td>
    <td class="bad">on=undef en=False <b>pts=-2</b></td></tr>
<tr><td>这一帧真正会被画出来的点数</td><td class="ok">1 → 1（不断）</td><td class="bad">1 → 0（消失）</td></tr>
</table>
<p class="note">为什么第 ③ 格两版一样、第 ⑤ 格分叉：撞碎那一步只是「让字母诞生」，
两版都正常继承；真正关掉轨迹的是<b>紧接着那一次松手</b>——字母被原地提升成体，宿主换了，
轨迹没跟着过户 ⇒ 归一后读到新宿主的 <code>trailOn===undefined</code>，回落默认「关」。</p>

<h2>三、你那份文件的回放</h2>
<p class="note">直接重放 <code>rec_2026-10-07-08-20-38.json</code>。
主流程全部复刻：从调色板拖出字符 → 右键 → 参数面板 → 轨迹开关 → 关面板 → 三次猛甩 → 拖碎块松手。
松手瞬间产品侧读到的速度 <span class="kbd">|v|=2373 px/s</span>（撞碎阈值 1100），与现场一致。</p>
<div class="ugrid">
@@USER@@
</div>
<table>
<tr><th>检查点</th><th>录屏记的</th><th>回放跑出来的</th></tr>
<tr><td>t=2140 拖出字符后</td><td><code>bs=0 fl=1</code></td><td><code>nb=1 nfl=0</code></td></tr>
<tr><td>t=10905 首次猛甩后</td><td><code>bs=0 fl=1</code></td><td><code>nb=0 nfl=1</code>（碎出）</td></tr>
<tr><td>t=15443 松手提升后</td><td><code>bs=0 fl=2</code>（第二条带 <code>bd:1</code>）</td><td><code>nb=1 nfl=0</code></td></tr>
<tr><td>t=21312 收尾</td><td><code>bs=0 fl=2</code></td><td><code>nb=1 nfl=0</code></td></tr>
</table>
<p class="note">读法：录屏那列 <code>bs</code> 恒为 0 —— 主角（从调色板拖出来的那个字符）在文件里
<b>一帧都没被记下</b>，所以「回放出来的画面」和「当时的画面」对不上，只能复原<b>操作</b>、复原不了<b>现场</b>。
另外<b>撞碎发生在第几次甩</b>上两者有差：现场是第三次甩撞碎的，回放里第一次甩就过了阈值
——指针节拍没法做到逐毫秒一致。这两点都是「录屏缺数据 + 回放节拍」，不是产品行为变了。</p>

<h2>四、这次修了什么</h2>
<table>
<tr><th>#</th><th>缺陷</th><th>证据</th><th>修法</th></tr>
<tr><td>1</td><td>自由字母被**原地提升成体**后，轨迹没跟着过户 ⇒ 归一后回落默认「关」</td>
    <td>回放同一份录屏：提升后新宿主 <code>pts=28</code> vs <code>pts=-2</code>；
        <code>_diag_r133i_lettersplit_trail.py</code> 实测 <code>drawn</code> 28 → 0（修复前）/ 28 → 28（修复后）</td>
    <td>新增 <code>trailAdopt(host,src,dropPts)</code>，在 5 处「字母挂宿主」入口过户开关 + 外观 + 已采点；
        并入已有物体时只过户开关不倒点（免得凭空连出假线）</td></tr>
<tr><td>2</td><td>录屏**看不见**无 Matter 镜像的字母体（<code>recSnap</code> 整类 <code>continue</code>）</td>
    <td>用户录屏 3075 帧 <code>bs</code> 全空；修复后同一段操作 475 帧里 307 帧有内容</td>
    <td>判据放开为「场上有字形（质量字母 / glyphs / mem）就记」，不看有没有 Matter 镜像</td></tr>
</table>

<h2>五、口径与复现</h2>
<table>
<tr><th>环节</th><th>命令 / 文件</th></tr>
<tr><td>重录同一段 bug 场景（开录制、真手势）</td><td><code>_rec_r133i_scenario.py</code></td></tr>
<tr><td>回放（含节拍落后 / 松手速度两处仪表、A/B 目标可切换）</td><td><code>_replay_rec_v2.py</code></td></tr>
<tr><td>修复前后产品对照</td><td><code>index.html</code> vs <code>backups/index_20261007_R133h_pre-adopt.html</code></td></tr>
<tr><td>定位台（同一把尺子量两版）</td><td><code>_diag_r133i_lettersplit_trail.py</code></td></tr>
</table>
<p class="note">回放器这次顺手补了两个会让「回放跑不出 bug」的失真：
① <b>松手前不再多补一次零位移的 <code>move</code></b>（真实用户只是抬手，浏览器不插 pointermove；
   多补那一下会让产品把 0 位移样本当速度 ⇒ 甩不出 1100 ⇒ 撞墙不碎）；
② 引擎末尾补上<b>收尾截图</b>。两条都只影响回放器，不碰产品。</p>

</div></body></html>
"""


main()
