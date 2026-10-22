# -*- coding: utf-8 -*-
"""只读核对：42 条「归纳名」 vs 回收站里的用户原话。"""
import io, json, re

src = io.open('_tmp_apply_batch2.py', encoding='utf-8').read()
i0 = src.index('NAMES = [')
i1 = src.index('rows = {')
NAMES = eval(src[i0 + 8:i1].strip())
d = json.load(io.open('bug_reports/recycle_latest.json', encoding='utf-8'))
m = {x['id']: x for x in d}
print('条数', len(NAMES))
for i, (bid, nm) in enumerate(NAMES):
    raw = m[bid]['d'].replace('\n', ' ')
    print('%2d %s | %-44s | 归纳=%s' % (i + 1, bid, raw[:44], nm[:32]))
