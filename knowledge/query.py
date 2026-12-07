"""Usage: python3 knowledge/query.py exercises 'пайк' --limit 3"""
import argparse
import json
import pathlib
import sqlite3

parser = argparse.ArgumentParser(description='Поиск в локальной базе. Английские продукты искать по английским названиям.')
parser.add_argument('module', choices=['exercises','foods','rules'])
parser.add_argument('text')
parser.add_argument('--limit',type=int,default=5)
parser.add_argument('--ready-only',action='store_true',help='Только продукты с полными КБЖУ и без выявленных проблем')
args = parser.parse_args()
with sqlite3.connect(pathlib.Path(__file__).with_name('fitness.sqlite')) as db:
    # table name is constrained by argparse; user text is always a bound parameter.
    rows = db.execute(f'SELECT data FROM {args.module} WHERE instr(search_text, ?) > 0 ORDER BY id', (args.text.casefold(),))
    selected = []
    for (data,) in rows:
        value = json.loads(data)
        if args.ready_only and (args.module != 'foods' or not value.get('calculation_ready')):
            continue
        selected.append(value)
        if len(selected) >= max(1,min(args.limit,100)):
            break
print(json.dumps(selected, ensure_ascii=False, indent=2))
