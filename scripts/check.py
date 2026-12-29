import sys,re,io,zipfile,collections
from defusedxml import ElementTree as ET
from pathlib import Path
import pymupdf as pdf,zxingcpp
from PIL import Image
from openpyxl import Workbook
from openpyxl.styles import PatternFill,Font
from openpyxl.utils import get_column_letter
def scan(img):
    return [x.text for x in zxingcpp.read_barcodes(img) if x.text.startswith('01,')]
def read(f,page_input=None):
    typ=f.suffix.lower()
    codes=[]; t=''; data={}
    if typ=='.pdf':
        t,codes=page_input
    elif typ in ('.xml','.ofd'):
        def parse(b):
            root=ET.fromstring(b)
            for e in root.iter():
                if e.text and e.text.strip():
                    data[e.tag.split('}')[-1].lower()]=e.text.strip()
            return ''.join(root.itertext())
        if typ=='.xml': t=parse(f.read_bytes())
        else:
            with zipfile.ZipFile(f) as z:
                if sum(i.file_size for i in z.infolist())>100000000: raise ValueError()
                for n in z.namelist():
                    if n.lower().endswith('.xml'): t+=parse(z.read(n))
                    elif n.lower().endswith(('.png','.jpg','.jpeg','.bmp')):
                        codes.extend(scan(Image.open(io.BytesIO(z.read(n)))))
    else: codes=scan(Image.open(f))
    t=re.sub(r'\s','',t)
    def get(key,pat):
        m=re.search(pat,t)
        return data.get(key,m[1] if m else '')
    num=get('invoicenumber',r'发票号码[:：]?(\d{20}|\d{8})(?!\d)')
    code=get('invoicecode',r'发票代码[:：]?(\d{10,12})(?!\d)')
    date=get('issuetime',r'开票日期[:：]?(\d{4}年\d{1,2}月\d{1,2}日|\d{8})')
    total=get('totaltax-includedamount',r'[（(]小写[）)][:：]?[¥￥]?(-?[\d,]+\.\d{2})')
    val=get('totalamwithouttax',r'合计[¥￥](-?[\d,]+\.\d{2})')
    check=get('checkcode',r'校验码[:：]?(\d{20})')[-6:]
    source='票面或 XML'
    if len(set(codes))>1 or len(set(re.findall(r'发票号码[:：]?(\d{20}|\d{8})',t)))>1:
        raise ValueError('多票')
    for q in set(codes):
        a=q.split(',')
        if len(a)>=6 and re.fullmatch(r'\d{8}|\d{20}',a[3]) and re.fullmatch(r'\d{8}',a[5]):
            if num and num!=a[3]: raise ValueError('冲突')
            code,num,date=a[2],a[3],a[5]
            if len(num)==20: total=total or a[4]
            else: val=val or a[4]
            if len(a)>6 and re.fullmatch(r'\d{20}',a[6]): check=a[6][-6:]
            source='二维码'
    parts=re.findall(r'\d+',date)
    if len(parts)>=3: date=parts[0]+parts[1].zfill(2)+parts[2].zfill(2)
    if not re.fullmatch(r'\d{8}',date): date=''
    if not re.fullmatch(r'\d{8}|\d{20}',num): num=''
    return [code,num,date,total,val,check,source if num and date else '待补录']
src,out=map(Path,sys.argv[1:])
if not src.exists() or out.exists(): sys.exit('输入不存在或输出文件已存在，请检查路径')
rows=[]; missed=[]
print("正在扫描文件夹…",flush=True)
files=[]
for f in sorted(src.rglob('*')) if src.is_dir() else [src]:
    if not f.is_file() or f.name.startswith('.') or f.suffix.lower() not in '.pdf .ofd .xml .jpg .jpeg .png .bmp .tiff .webp'.split(): continue
    files.append(f)
for i,f in enumerate(files,1):
    print(f"[{i}/{len(files)}] 正在读取 {f.name}",flush=True)
    name=str(f.relative_to(src)) if src.is_dir() else f.name
    if f.suffix.lower()=='.pdf':
        try:
            with pdf.open(f) as d:
                if not len(d): raise ValueError()
                for j,page in enumerate(d,1):
                    if j==1 or j%10==0 or j==len(d): print(f"  正在处理第 {j}/{len(d)} 页",flush=True)
                    label=f"{name} · 第{j}页"
                    try:
                        p=page.get_pixmap(matrix=pdf.Matrix(2,2))
                        qs=list(dict.fromkeys(scan(Image.frombytes('RGB',(p.width,p.height),p.samples))))
                        for q in qs or [None]:
                            fields=read(f,(page.get_text() if len(qs)<2 else '',[q] if q else []))
                            if fields[1]: rows.append([label]+fields)
                            else: missed.append([name,j,'未识别票号，可能是附件或需人工复核'])
                    except Exception: missed.append([name,j,'读取异常或票面冲突，请复核'])
        except Exception: missed.append([name,'全文件','无法完整读取'])
        continue
    try: fields=read(f)
    except Exception as e: fields=['']*6+[{'多票':'请拆分多张票','冲突':'号码冲突'}.get(str(e),'读取失败，请补录')]
    rows.append([str(f.relative_to(src)) if src.is_dir() else f.name]+fields)
if not rows and not missed: sys.exit('没有找到支持的发票文件')
def key(r): return r[2] if len(r[2])==20 else (r[1],r[2]) if r[1] and r[2] else None
counts=collections.Counter(map(key,rows))
w=Workbook(); s=w.active; s.title='发票查验'
s.append('原文件 发票代码 发票号码 开票日期 价税合计 不含税金额 校验码后六位 提取来源或提示 本批查重 官网结果 备注及时间 官网入口'.split())
for r in rows:
    k=key(r)
    s.append(r+['无法判断' if not k else '疑似重复' if counts[k]>1 else '未见重复','待查验','','打开官网'])
    s.cell(s.max_row,12).hyperlink='https://inv-veri.chinatax.gov.cn/'
    s.cell(s.max_row,12).style='Hyperlink'
for row in s:
    for c in row:
        c.data_type='s'
        if c.row==1: c.font=Font(color='FFFFFF',bold=True); color='16435B'
        elif c.value=='疑似重复': color='FFC8BD'
        elif c.column==10 or (c.column==8 and c.value not in ('二维码','票面或 XML')): color='FFEAB6'
        else: color='EDF6F6' if c.row%2==0 else 'FFFFFF'
        c.fill=PatternFill('solid',fgColor=color)
for i,n in enumerate([34,18,26,15,16,16,16,23,15,18,32,16],1): s.column_dimensions[get_column_letter(i)].width=n
s.freeze_panes='D2'; s.auto_filter.ref=s.dimensions;s.row_dimensions[1].height=26
u=w.create_sheet('未识别页')
u.append(['原文件','页码','说明'])
for item in missed:
    u.append(item)
    u.cell(u.max_row,1).data_type='s'
u.freeze_panes='A2';u.auto_filter.ref=u.dimensions
for col,width in zip('ABC',[60,12,54]): u.column_dimensions[col].width=width
w.save(out)
print(len(missed),'页或文件需复核，详见未识别页')
print(len(rows),'条记录，均待官网查验',out)
