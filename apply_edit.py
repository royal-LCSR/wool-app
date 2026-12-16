#!/usr/bin/env python3
"""把 frontend/index.html 的 style/body/script 注入平台编辑副本，保留平台骨架标签。"""
import re, sys, os

work_dir = sys.argv[1]
src_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frontend', 'index.html')
work_file = os.path.join(work_dir, '零花羊毛筛选台.html')

orig = open(work_file, encoding='utf-8').read()
src = open(src_path, encoding='utf-8').read()

sa = src.index('>', src.index('<style')) + 1
sb_ = src.index('</style>', sa)
new_style = src[sa:sb_]

ba = src.index('>', src.index('<body')) + 1
sc = src.index('<script>', ba)
new_body = src[ba:sc].strip('\n')
js_start = sc + len('<script>')
je = src.index('</script>', js_start)
new_js = src[js_start:je].strip('\n')

oa = orig.index('>', orig.index('<style data-page-node-id')) + 1
ob = orig.index('</style>', oa)
step1 = orig[:oa] + '\n' + new_style.strip('\n') + '\n' + orig[ob:]

bc = step1.index('>', step1.index('<body')) + 1
be = step1.index('</body>', bc)
body_region = step1[bc:be]
sm = body_region.index('<script data-page-node-id')
script_open_end = body_region.index('>', sm) + 1
script_open_tag = body_region[sm:script_open_end]

final = step1[:bc] + '\n' + new_body + '\n\n' + script_open_tag + '\n' + new_js + '\n</script>\n</body>\n</html>\n'
open(work_file, 'w', encoding='utf-8').write(final)
print('written', len(final), 'bytes | script tag:', script_open_tag[:60])
print('img:', len(re.findall(r'<img\b', final)), 'url(:', final.count('url('), 'base64:', final.count('base64'), 'data:image:', final.count('data:image'))
print('html pnid:', 'dLRpf6RSVJMqSlzulAU0Vt' in final, '| inject:', '/page/page_comm/inject.js' in final)
