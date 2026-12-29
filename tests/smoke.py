"""仅使用虚构数据。无需联网。"""
from pathlib import Path
import sys, tempfile, subprocess, json
from openpyxl import load_workbook

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    number = '0' * 19 + '1'
    for i in range(2):
        (folder / f'{i}.xml').write_text(
            f'<Invoice><InvoiceNumber>{number}</InvoiceNumber>'
            '<IssueTime>2025-01-01</IssueTime>'
            '<TotalTax-includedAmount>1.00</TotalTax-includedAmount></Invoice>')
    book = folder / 'test.xlsx'
    def run(script, *args):
        return subprocess.check_output([sys.executable,root/'scripts'/script,*args],text=True)
    run('check.py',folder,book)
    tickets = json.loads(run('ledger.py',book,folder))
    assert tickets == [dict(no=number,date='20250101',amount='1.00')]
    (folder / (number+'.json')).write_text(json.dumps(dict(
        ticket=tickets[0],status='其他／待复核',time='模拟',image=None)))
    run('ledger.py',book,folder)
    rows = list(load_workbook(folder/'查验记录.xlsx').active.values)[1:]
    assert len(rows)==2 and all(r[8:10]==('疑似重复','其他／待复核') for r in rows)
    print('OK · 本地提取、前导零、去重和回填')
