import json,sys,os,re
from openpyxl import load_workbook
from pathlib import Path
src,folder=map(Path,sys.argv[1:])
w=load_workbook(src);s=w.active
items={}
for row in list(s.values)[1:]:
    n,d,a=map(str,row[2:5])
    if not re.fullmatch(r'\d{20}',n) or not re.fullmatch(r'\d{8}',d) or not re.fullmatch(r'-?\d+(\.\d{1,2})?',a):sys.exit('票号、日期或金额待补录，请先复核清单')
    v=dict(no=n,date=d,amount=a)
    if items.setdefault(n,v)!=v:sys.exit('同号票的日期或金额冲突')
for i in range(2,s.max_row+1):
    f=folder/(s.cell(i,3).value+'.json')
    if f.exists():
        result=json.loads(f.read_text())
        if result['ticket']!=items[s.cell(i,3).value]:sys.exit('历史记录不匹配')
        s.cell(i,10).value=result['status']
        s.cell(i,11).value='人工记录 '+result['time']
        if result['image']: s.cell(i,11).hyperlink=result['image']
tmp=folder/'写入中.xlsx'
w.save(tmp);os.replace(tmp,folder/'查验记录.xlsx')
print(json.dumps(list(items.values())))
