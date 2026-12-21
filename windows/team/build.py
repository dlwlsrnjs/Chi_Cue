"""Run with Python and openpyxl to rebuild blank checklists from assignments.csv."""
import csv
import json
from pathlib import Path
from collections import Counter
from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.hyperlink import Hyperlink
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

here = Path(__file__).resolve().parent
root = here.parents[1]
bank = json.loads((root / 'scenarios.json').read_text(encoding='utf8'))
instructions = json.loads((root / 'instructions_ko.json').read_text(encoding='utf8'))
with (here / 'assignments.csv').open() as f:
    rows = list(csv.reader(f))[1:]
assert len(rows) == len(set(r[3] for r in rows)) == 100
assert {r[3] for r in rows} == {f'V{i:03}' for i in range(1,101)}
for a,s,c,v,n in rows:
    assert bank[s]['videos'][c] == v and int(n) == 1 + (c == 'HUMAN')
for s in bank:
    assert Counter(a for a,t,c,v,n in rows if s==t for _ in range(int(n))) == dict.fromkeys('ABC',2)
for c in {r[2] for r in rows}:
    counts = [sum(r[0]==a and r[2]==c for r in rows) for a in 'ABC']
    assert max(counts)-min(counts)<=1

for owner in 'ABC':
    book = Workbook()
    sheet = book.active
    sheet.title = '작업표'
    details = book.create_sheet('과제 안내')
    sheet.append([f'{owner} · 신규 연습','완료 횟수','=COUNTIF(I4:I43,"완료")','남은 횟수','=40-C1','목표 40회'])
    sheet.append(['일반 모드는 한 번 실행해 두 회차를 모두 저장하세요. 파일럿은 조건마다 새로 실행하세요. 완료 후 I열을 변경하세요.'])
    sheet.merge_cells('A2:K2')
    sheet.append(['순번','배치','파일럿 체크','과제','참조 ID','조건','회차','안내','상태','실행 ID','검수 메모'])
    details.append(['과제','녹화기 한국어 안내문'])
    for a,s,c,v,n in rows:
        if a != owner:
            continue
        regular = c == 'HUMAN'
        for take in range(1,int(n)+1):
            sheet.append([sheet.max_row-2,f'team{a}_'+('practice' if regular else 'role'),
                          '해제' if regular else '체크',s,v,c,take,'열기','대기','',''])
            sheet[f'H{sheet.max_row}'].hyperlink = Hyperlink(ref=f"H{sheet.max_row}", location=f"'과제 안내'!A{int(s[1:])+1}")
    assert sheet.max_row == 43
    for s in sorted(bank):
        details.append([s,instructions[s]])
        details.row_dimensions[details.max_row].height = 190
    status = DataValidation(type='list',formula1='"대기,녹화함,재확인,완료"',showErrorMessage=True)
    sheet.add_data_validation(status)
    status.add('I4:I43')
    sheet.auto_filter.ref = 'A3:K43'
    for ws,widths,header in [(sheet,[16,22,16,10,12,12,8,9,13,25,35],3),(details,[11,100],1)]:
        ws.freeze_panes = 'B'+str(header+1)
        for col,width in zip('ABCDEFGHIJK',widths):
            ws.column_dimensions[col].width = width
        for i,row in enumerate(ws.rows,1):
            if ws == sheet or i==1:
                ws.row_dimensions[i].height = 26
            dark = i<=header
            bg = '143852' if dark else ('DEF3EE' if ws==sheet and row[5].value=='HUMAN' else ('EFF4FB' if i%2 else 'FFFFFF'))
            for cell in row:
                cell.fill = PatternFill('solid',fgColor=bg)
                cell.font = Font(name='맑은 고딕',size=11,bold=dark,color='FFFFFF' if dark else ('0066BB' if cell.hyperlink else '173451'))
                cell.alignment = Alignment(vertical='center',wrap_text=True)
    path = here/f'{owner}.xlsx'
    book.save(path)
    assert load_workbook(path).active.max_row == 43
