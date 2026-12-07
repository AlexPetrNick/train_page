"""Download only the supplied sources and their documented public endpoints."""
import concurrent.futures, hashlib, json, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
RAW = ROOT / 'raw'
SOURCES = {
 'exercises_en.json': 'https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/dist/exercises.json',
 'exercises_ru.json': 'https://raw.githubusercontent.com/leadpioneer/RU-free-exercise-db/main/dist/exercises.ru.json',
 'exercises_ru_README.md': 'https://raw.githubusercontent.com/leadpioneer/RU-free-exercise-db/main/README.md',
 'exercise_LICENSE.txt': 'https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/LICENSE.md',
 'nutrients.csv': 'https://raw.githubusercontent.com/j2kun/lp-diet/main/nutrients.csv',
 'open_food_calories.json': 'https://raw.githubusercontent.com/chpalitom09-bot/Open-food-calories/main/data/Open-food-calories.json',
 'open_food_README.md': 'https://raw.githubusercontent.com/chpalitom09-bot/Open-food-calories/main/README.md',
 'open_food_LICENSE.txt': 'https://raw.githubusercontent.com/chpalitom09-bot/Open-food-calories/main/LICENSE',
 'calories.csv': 'https://raw.githubusercontent.com/PythonCharmers/PythonCharmersData/master/calories.csv',
 'fao_adults.html': 'https://www.fao.org/4/y5686e/y5686e07.htm',
 'fao_bmr.html': 'https://www.fao.org/4/y5686e/y5686e0e.htm',
 'dietary_guidelines.pdf': 'https://www.realfood.gov/documents/DGA.pdf',
 'wger_languages.json': 'https://wger.de/api/v2/language/?limit=100',
 'wger_muscles.json': 'https://wger.de/api/v2/muscle/?limit=100',
 'wger_equipment.json': 'https://wger.de/api/v2/equipment/?limit=100',
 'lp_diet_readme.txt': 'https://raw.githubusercontent.com/j2kun/lp-diet/main/README.md',
}
for pmc in ['PMC4278349','PMC9528903','PMC6616272','PMC5477153','PMC5470183','PMC5469049','PMC5596471']:
    SOURCES[pmc + '.xml'] = 'https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/' + pmc + '/unicode'

def get(item):
    name, url = item
    result = {'file': 'raw/' + name, 'url': url}
    try:
        req = urllib.request.Request(url, headers={'User-Agent':'PersonalFitnessReference/1.0'})
        with urllib.request.urlopen(req, timeout=40) as response:
            data = response.read(25000000)
            result.update(final_url=response.url, content_type=response.headers.get('Content-Type'))
        (RAW / name).write_bytes(data)
        result.update(status='downloaded', bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    except Exception as exc:
        result.update(status='failed', error=str(exc))
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return result

if __name__ == '__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(get, SOURCES.items()))
    (ROOT / 'downloads.json').write_text(json.dumps(results, ensure_ascii=False, indent=2))
