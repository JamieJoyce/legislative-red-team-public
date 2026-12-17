import re,sys,json
src,out_txt,out_json=sys.argv[1:4]
lines=open(src,encoding='utf-8').read().split('\n')
# start at "A BILL"
i=next(k for k,l in enumerate(lines) if l.strip()=='A BILL')
end=next(k for k,l in enumerate(lines) if l.strip()=='<all>') if any(l.strip()=='<all>' for l in lines) else len(lines)
lines=lines[i:end]
HEAD=re.compile(r"^(``)?(DIVISION [A-Z]+--|TITLE [IVXLC]+--|Subtitle [A-Z]+--|(SEC\.|SECTION) \d+[A-Za-z-]*\.|CHAPTER \d+--|PART [IVXLC]+--)")
paras=[]  # [indent_spaces, kind, text, blank_before]
blank=True
for l in lines:
    if not l.strip():
        blank=True;continue
    ind=len(l)-len(l.lstrip(' '));s=l.strip()
    is_head=bool(HEAD.match(s)) and (blank or ind%8!=0)
    new = blank or is_head or ind%8==4 or (s.startswith('Sec. ') and re.match(r'Sec\. \d+\.',s))
    if paras and ind>=24 and paras[-1][2].startswith('Sec. '): new=False
    if paras and not new:
        paras[-1][2]+=' '+s
    else:
        paras.append([ind,'heading' if is_head else 'text',s])
    blank=False
blocks=[]
for n,(ind,kind,t) in enumerate(paras,1):
    t=re.sub(r'\s+',' ',t).replace('``','"').replace("''",'"')
    if kind=='heading': depth=0 if not t.startswith('"') else 1
    elif ind%8==4: depth=(ind-4)//8+1
    else: depth=0
    blocks.append({'id':'b%d'%n,'indent':depth,'kind':kind,'text':t})
# merge the opening "A BILL" with the long title like granite
if blocks[0]['text']=='A BILL':
    blocks[1]['text']='A BILL '+blocks[1]['text'];blocks.pop(0)
    for n,b in enumerate(blocks,1): b['id']='b%d'%n
with open(out_txt,'w',encoding='utf-8') as f:
    for b in blocks: f.write('%d|%s|%s\n'%(b['indent'],b['kind'][0],b['text']))
json.dump({'blocks':blocks},open(out_json,'w',encoding='utf-8'),ensure_ascii=False)
print(len(blocks),sum(len(b['text']) for b in blocks))
