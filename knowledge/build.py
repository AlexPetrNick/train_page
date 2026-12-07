"""Rebuild the three reference modules and SQLite index without network access."""
import collections
import csv
import hashlib
import json
import math
import pathlib
import sqlite3
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import quote

ROOT = pathlib.Path(__file__).resolve().parent
RAW = ROOT / 'raw'
MODULES = ROOT / 'modules'
MODULES.mkdir(exist_ok=True)
TEXTS = ROOT / 'texts'
TEXTS.mkdir(exist_ok=True)

def read(name):
    return json.loads((RAW / name).read_text())

def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)

def plain(text):
    parser = PlainText()
    parser.feed(text or '')
    return ' '.join(parser.parts).strip()

def number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) and result >= 0 else None
    except (ValueError, TypeError):
        return None

def exercise_records():
    original = {x['id']: x for x in read('exercises_en.json')}
    translated = {x['id']: x for x in read('exercises_ru.json')}
    records = []
    for key in sorted(original.keys() | translated.keys()):
        en, ru = original.get(key), translated.get(key)
        item = en or ru
        flags = []
        if ru and en and ru.get('instructions') != en.get('instructions'):
            flags.append('translation_original_differs_from_current_upstream')
        if not en:
            flags.append('only_in_russian_fork')
        records.append({
            'id': 'free:' + key, 'name_en': item['name'],
            'name_ru': ru.get('name_ru') if ru else None,
            'aliases_ru': ru.get('aliases_ru', []) if ru else [],
            'instructions_en': item.get('instructions', []),
            'instructions_ru': ru.get('instructions_ru', []) if ru else [],
            'translation_status': ru.get('instructions_status') if ru else None,
            'review_status': ru.get('review_status') if ru else None,
            'primary_muscles': item.get('primaryMuscles', []),
            'secondary_muscles': item.get('secondaryMuscles', []),
            'equipment': item.get('equipment'), 'level': item.get('level'),
            'category': item.get('category'),
            'images': ['https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/' + quote(x, safe='/') for x in item.get('images', [])],
            'videos': [], 'animation_verified': False,
            'source': 'exercises_en' if en else 'exercises_ru',
            'translation_source': 'exercises_ru' if ru else None,
            'source_url': 'https://github.com/yuhonas/free-exercise-db' if en else 'https://github.com/leadpioneer/RU-free-exercise-db',
            'license': 'Unlicense', 'flags': flags,
            'equipment_requires_manual_check': True,
        })
    seen = set()
    for file in sorted(RAW.glob('wger_exercises_*.json')):
        for item in json.loads(file.read_text())['results']:
            if item['id'] in seen:
                continue
            seen.add(item['id'])
            ru = next((t for t in item.get('translations', []) if t['language'] == 5), None)
            en = next((t for t in item.get('translations', []) if t['language'] == 2), None)
            if not (ru or en):
                continue
            records.append({
                'id': 'wger:' + str(item['id']),
                'name_ru': ru['name'] if ru else None,
                'name_en': en['name'] if en else None,
                'instructions_ru': plain(ru['description']) if ru else None,
                'instructions_en': plain(en['description']) if en else None,
                'primary_muscles': item.get('muscles', []),
                'secondary_muscles': item.get('muscles_secondary', []),
                'equipment': item.get('equipment', []),
                'images': item.get('images', []), 'videos': item.get('videos', []),
                'source': 'wger', 'source_url': f'https://wger.de/api/v2/exerciseinfo/{item["id"]}/',
                'license': item.get('license'), 'license_author': item.get('license_author'),
                'translation_attribution': [{k:t.get(k) for k in ['id','language','license','license_author','license_object_url','author_history']} for t in [ru,en] if t],
                'review_status': 'community_not_independently_reviewed',
                'equipment_requires_manual_check': True,
            })
    return records

def food_records():
    records = []
    for i, row in enumerate(csv.DictReader((RAW / 'calories.csv').open(newline='')), start=2):
        weight = number(row['Weight (g)'])
        original = {k: number(row[c]) for k,c in [('kcal','kCal'),('protein_g','Protein (g)'),('fat_g','Fat (g)'),('carbs_g','Carbo(g)')]}
        normalized = {k: v * 100 / weight if weight and v is not None else None for k,v in original.items()}
        records.append({'id': f'pythoncharmers:{i}', 'name': row['Food'],
            'source': 'calories', 'source_row': i, 'source_measure': row['Measure'],
            'serving_weight_g': weight, 'source_nutrients_per_serving': original,
            'basis': '100g' if weight else 'unknown', 'nutrients': normalized,
            'state': 'see_name', 'provenance': 'community_table',
            'flags': [] if weight else ['missing_serving_weight'],
            'source_url': 'https://github.com/PythonCharmers/PythonCharmersData/blob/master/calories.csv'})
    for i, row in enumerate(csv.DictReader((RAW / 'nutrients.csv').open(newline='')), start=2):
        # The CSV itself omits its reference mass. Preserve, but quarantine from calculation.
        records.append({'id': 'lp-diet:' + row['ndb_id'], 'name': row['description'],
            'source': 'nutrients', 'source_row': i, 'basis': 'unconfirmed',
            'nutrients': {k:number(row[c]) for k,c in [('kcal','energy (kcal)'),('protein_g','protein (g)'),('fat_g','total fat (g)'),('carbs_g','carbohydrate (g)')]},
            'state': 'see_name', 'flags':['reference_mass_not_documented_in_downloaded_csv'],
            'source_url':'https://github.com/j2kun/lp-diet/blob/main/nutrients.csv'})
    for item in read('open_food_calories.json'):
        flags = []
        basis = '100ml' if item['type'] == 'liquid' else '100g'
        if item['type'] == 'liquid':
            # README treats g/ml together; oils expose inconsistent mass/volume data.
            flags.append('mass_volume_basis_requires_verification')
        if item.get('source') in [None, 'estimated', 'legacy']:
            flags.append('unverified_or_estimated_provenance')
        records.append({'id': 'openfood:' + item['id'], 'name': item['name'],
            'source':'open_food_calories', 'basis':basis, 'type':item['type'],
            'state':item.get('state'), 'serving_weight_g':item.get('weight_per_unit'),
            'nutrients':{k:number(item.get(c)) for k,c in [('kcal','kcal_per_100g'),('protein_g','protein_g'),('fat_g','fat_g'),('carbs_g','carbs_g')]},
            'upstream_provenance_claim':item.get('source'),
            'upstream_confidence_claim':item.get('confidence'),
            'provenance_independently_verified':False,
            'flags':flags, 'license':'MIT',
            'source_url':'https://github.com/chpalitom09-bot/Open-food-calories/blob/main/data/Open-food-calories.json'})
    for item in records:
        n = item['nutrients']
        complete = all(n.get(k) is not None for k in ['kcal','protein_g','fat_g','carbs_g'])
        if not complete:
            item['flags'].append('incomplete_kbju')
        if n.get('kcal') is not None and n['kcal'] > 950:
            item['flags'].append('energy_outlier')
        if any(n.get(k) is not None and n[k] > 100 for k in ['protein_g','fat_g','carbs_g']):
            item['flags'].append('macro_out_of_range')
        if complete:
            estimate = 4*n['protein_g'] + 9*n['fat_g'] + 4*n['carbs_g']
            item['energy_macro_estimate_kcal'] = estimate
            if abs(estimate-n['kcal']) > max(30, 0.3*n['kcal']):
                item['flags'].append('energy_macro_discrepancy_review')
        item['calculation_ready'] = complete and not item['flags'] and item['basis'] == '100g'
        item['precision_note'] = 'Справочная оценка; сверять вид продукта, приготовление и этикетку. Чужой показатель confidence не подтверждает точность.'
    return records

def scientific_sources():
    sources = []
    for f in sorted(RAW.glob('PMC*.xml')):
        root = ET.parse(f).getroot()
        passages = [' '.join(t.itertext()) for t in root.findall('.//passage/text')]
        if not passages:
            raise ValueError(f'No article text: {f}')
        (TEXTS / (f.stem + '.txt')).write_text('\n\n'.join(passages))
        meta = {x.attrib['key']:x.text for x in root.findall('.//passage')[0].findall('infon')}
        sources.append({'id':f.stem, 'title':passages[0], 'doi':meta.get('article-id_doi'),
            'url':f'https://pmc.ncbi.nlm.nih.gov/articles/{f.stem}/',
            'raw_file':str(f.relative_to(ROOT)), 'text_file':f'texts/{f.stem}.txt',
            'license':root.findtext('.//document/infon[@key="license"]')})
    for key in ['fao_adults','fao_bmr']:
        parser = PlainText()
        parser.feed((RAW / (key+'.html')).read_text(errors='replace'))
        (TEXTS / (key+'.txt')).write_text('\n'.join(x.strip() for x in parser.parts if x.strip()))
        sources.append({'id':key,'url':'https://www.fao.org/4/y5686e/'+('y5686e07.htm' if key=='fao_adults' else 'y5686e0e.htm'),'text_file':f'texts/{key}.txt'})
    sources.append({'id':'dietary_guidelines','title':'Dietary Guidelines for Americans 2025–2030','url':'https://www.realfood.gov/documents/DGA.pdf','raw_file':'raw/dietary_guidelines.pdf','text_file':'texts/dietary_guidelines.txt'})
    rules = json.loads((ROOT / 'science_rules.json').read_text())
    by_id = {s['id']:s for s in sources}
    for rule in rules:
        assert rule['source'] in by_id
        rule['source_url'] = by_id[rule['source']]['url']
        rule['source_text'] = by_id[rule['source']]['text_file']
    return {'sources':sources,'rules':rules}

def build():
    exercises = exercise_records()
    foods = food_records()
    science = scientific_sources()
    dump(MODULES / 'exercises.json', exercises)
    dump(MODULES / 'foods.json', foods)
    dump(MODULES / 'science.json', science)
    db = sqlite3.connect(ROOT / 'fitness.sqlite')
    for table in ['exercises','foods','rules']:
        db.execute(f'DROP TABLE IF EXISTS {table}')
        db.execute(f'CREATE TABLE {table} (id TEXT PRIMARY KEY, search_text TEXT NOT NULL, data TEXT NOT NULL)')
    for table, records in [('exercises',exercises),('foods',foods),('rules',science['rules'])]:
        for row in records:
            data = json.dumps(row,ensure_ascii=False)
            db.execute(f'INSERT INTO {table} VALUES (?,?,?)',(row['id'],data.casefold(),data))
    db.commit()
    assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    db.close()
    hashes = {str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in RAW.iterdir() if f.is_file()}
    dump(ROOT / 'checksums.json', hashes)
    status = {
        'as_of':'2026-12-07', 'storage':'local_workspace_reference_not_model_training',
        'counts':{'exercise_catalog_entries':len(exercises),'exercise_counts_by_source':dict(collections.Counter(x['source'] for x in exercises)),
            'wger_with_russian_translation':sum(x['id'].startswith('wger:') and bool(x.get('name_ru')) for x in exercises),
            'food_entries':len(foods),'foods_by_source':dict(collections.Counter(x['source'] for x in foods)),
            'foods_calculation_ready':sum(x['calculation_ready'] for x in foods),
            'science_full_articles':sum(s['id'].startswith('PMC') for s in science['sources']),
            'science_rules':len(science['rules'])},
        'limitations_ru':[
            'Число записей упражнений не равно числу уникальных движений: каталоги могут пересекаться.',
            'Переводы RU-free-exercise-db в основном машинные; технику сверять с оригиналом и наглядным материалом.',
            'wger language=5 соответствует русскому; exerciseinfo возвращает и другие языки, поэтому переводы отфильтрованы локально.',
            'Фотографии упражнений не являются GIF/видео. Не выдавать их за требуемую пользователем анимацию.',
            'Таблица lp-diet сохранена, но заблокирована для расчёта до подтверждения массы, к которой относятся значения.',
            'У жидкостей Open-food-calories неясна согласованность г/мл; такие строки требуют проверки.',
            'Нет надёжных данных о местных марках чалапа, каймака, лаваша и ценах в Бишкеке. Не подставлять произвольные продукты.',
            'Полные рецепты и названия блюд не заменяют таблицу пищевой ценности.',
            'PMC6616272 — мнение/технический отчёт, а не официальный стандарт ACSM.',
            'FAO сохранён в виде главы о взрослых и приложения об основном обмене, а не всех глав отчёта.',
            'Научные позиции ISSN сохранены в редакциях 2017 года; не обозначать их как последние без отдельной проверки.'
        ],
        'not_imported':[
            {'source':'githubusercontent.com / biomedcentral.com / 1cp.ru','reason_ru':'Голые домены не идентифицируют файл; заменены конкретными источниками там, где удалось.'},
            {'source':'Nutrola macro tables / open food dataset','reason_ru':'Прямые заявленные CSV/JSON не получены. Не включены.'},
            {'source':'chipslays/russian-recipes-parser','reason_ru':'Репозиторий с базой рецептов; не подтверждённая таблица КБЖУ.'},
            {'source':'alavrouk/BORSch','reason_ru':'Корпус названий блюд; не таблица КБЖУ.'},
            {'source':'Open Food Facts API','reason_ru':'API упомянут без конкретных продуктов/штрихкодов; массовая база не загружалась. Для местных продуктов нужна этикетка или точный штрихкод.'}
        ]
    }
    dump(ROOT / 'status.json', status)
    print(json.dumps(status['counts'], ensure_ascii=False, indent=2))

if __name__ == '__main__':
    build()
