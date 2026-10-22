# -*- coding: utf-8 -*-
"""生成 R143-g「存档改朝向 / 弹簧变弱」的**负对照变异体**（判据的牙）。

四个变异体，各对应一条真 bug 的原始写法：
  A `_tmp_mut_scn_wrot.html`   —— `scnMkW` 把 `a` 预旋转进 pts（朝向被转两遍）→ 期望 S28 红
  B `_tmp_mut_scn_field.html`  —— `scnMkField` 不还原 `n.a`（场方向丢了）→ 期望 S29 红
  C `_tmp_mut_scn_kbook.html`  —— `springKBook` 用 `_kS` 真假当「见过」标记 → 期望 S30 红
  D `_tmp_mut_scn_usave.html`  —— `scnState` 不跳过下划线键（`_kS` 进存档）→ 期望 S30 红
  E `_tmp_mut_scn_th.html`     —— `scnAlignTo` 不写 `B.th`（暂停读档时朝向错）→ 期望 S28 红
"""
import io

SRC = "index.html"

# --- A：scnMkW 预旋转 ---
A_OLD = """  var wp=[],pts=n.ptsF||n.pts||[];
  for(var i=0;i<pts.length;i++) wp.push([n.x+pts[i][0], n.y+pts[i][1]]);"""
A_NEW = """  var wp=[],pts=n.ptsF||n.pts||[],_a=n.a||0,_c=Math.cos(_a),_s=Math.sin(_a);
  for(var i=0;i<pts.length;i++) wp.push([n.x+pts[i][0]*_c-pts[i][1]*_s, n.y+pts[i][0]*_s+pts[i][1]*_c]);"""

# --- B：scnMkField 不还原 th ---
B_OLD = """  if(n.a!=null){
    B.th=n.a;
    if(B.mb){try{Matter.Body.setAngle(B.mb,n.a);}catch(e){}}
  }
  if(n.q!=null)B.charge=n.q;"""
B_NEW = """  if(n.q!=null)B.charge=n.q;"""

# --- C：springKBook 用 _kS 真假当标记 ---
C_OLD = """      if(SPR_KHOST.indexOf(a.B)<0){a.B._kS=0;SPR_KHOST.push(a.B);}
      a.B._kS+=ke;"""
C_NEW = """      if(!a.B._kS){a.B._kS=0;SPR_KHOST.push(a.B);}
      a.B._kS+=ke;"""

# --- D：scnState 不跳过下划线键 ---
D_OLD = """    if(k.charAt(0)==='_'&&!SCN_KEEP[k])continue;
    if(SCN_BLK[k])continue;"""
D_NEW = """    if(SCN_BLK[k])continue;"""

# --- E：scnAlignTo 不写 B.th ---
E_OLD = """    if(n.a!=null)B.th=n.a;
  }else if(B.kind==='T'){B.th=n.a||0;}"""
E_NEW = """  }else if(B.kind==='T'){B.th=n.a||0;}"""


def mutate(out, pairs):
    txt = io.open(SRC, encoding="utf-8").read()
    for a, b in pairs:
        n = txt.count(a)
        if n != 1:
            raise SystemExit("锚点命中 %d 次（应为 1）：%r" % (n, a[:70]))
        txt = txt.replace(a, b)
    io.open(out, "w", encoding="utf-8", newline="").write(txt)
    print("写出 %s（%d 字符）" % (out, len(txt)))


mutate("_tmp_mut_scn_wrot.html", [(A_OLD, A_NEW)])
mutate("_tmp_mut_scn_field.html", [(B_OLD, B_NEW)])
mutate("_tmp_mut_scn_kbook.html", [(C_OLD, C_NEW)])
mutate("_tmp_mut_scn_usave.html", [(D_OLD, D_NEW)])
mutate("_tmp_mut_scn_th.html", [(E_OLD, E_NEW)])
