import re,subprocess
order=['00','01','02','03','04','n01_odile','e1','05','n02_lehrlinge','n02b_schalter','n03_archiv','n04_schmelz','e2','06','n05_fenn','07','08','09','10','e3','n06_weg','11','n07_verhoer','e4','12','13','n08_heft','14']
out=['---\ntitle: "SCHATTENPFAND"\nsubtitle: "Band 1: Die Stadt, die alles beleiht"\nlang: de\n---\n']
n=0
for o in order:
    s=open(f'neu/{o}.md').read().strip()
    m=re.match(r'#\s*(.*)',s)
    if o!='00':
        n+=1
        t=re.sub(r'^(Kapitel\s*\d+\s*[:.–—-]*\s*)','',m.group(1))
        s=f'# Kapitel {n}: {t}'+s[m.end():]
    out.append(s+'\n')
open('SCHATTENPFAND_Band1.md','w').write('\n\n'.join(out))
for c in ['pandoc SCHATTENPFAND_Band1.md -o /tmp/t.docx --toc --toc-depth=2 -V lang=de','python3 ref_style.py /tmp/t.docx SCHATTENPFAND_Band1.docx','soffice --headless --convert-to pdf SCHATTENPFAND_Band1.docx','pandoc SCHATTENPFAND_Band1.md -o SCHATTENPFAND_Band1.epub']:
    subprocess.run(c,shell=True,capture_output=True)
import pypdf;print(len(pypdf.PdfReader('SCHATTENPFAND_Band1.pdf').pages))
