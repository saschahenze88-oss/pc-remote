LS=1.2
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml.ns import qn
import sys
src,dst=sys.argv[1],sys.argv[2]
d=Document(src)
s=d.sections[0]
s.page_width=Cm(14.8); s.page_height=Cm(21)
s.left_margin=s.right_margin=Cm(2.0); s.top_margin=Cm(2.0); s.bottom_margin=Cm(2.0)
for st in d.styles:
    try:
        if st.name in ('Normal','Body Text','First Paragraph','Compact'):
            st.font.name='Georgia'; st.font.size=Pt(11)
            st.element.rPr.rFonts.set(qn('w:eastAsia'),'Georgia')
            pf=st.paragraph_format; pf.line_spacing=LS; pf.space_after=Pt(6); pf.space_before=Pt(0)
            pf.first_line_indent=Cm(0.6) if st.name in ('Body Text','First Paragraph') else None
            if st.name in ('Body Text','First Paragraph'): pf.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
        if st.name=='Heading 1':
            st.font.name='Georgia'; st.font.size=Pt(40); st.font.bold=False
            st.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER
            st.paragraph_format.space_before=Pt(90); st.paragraph_format.page_break_before=True; st.paragraph_format.space_after=Pt(6)
        if st.name=='Heading 2':
            st.font.name='Georgia'; st.font.size=Pt(20); st.font.bold=False; st.font.italic=True
            st.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER
            st.paragraph_format.space_after=Pt(36)
    except Exception as e: pass
d.save(dst)
