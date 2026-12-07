import json
from download import ROOT, get

if __name__ == '__main__':
    results = []
    result = get(('PMC9528903.xml', 'https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/PMC9528903/unicode'))
    results.append(result)
    page = 1
    url = 'https://wger.de/api/v2/exerciseinfo/?language=5&limit=100'
    while url:
        result = get((f'wger_exercises_{page}.json', url))
        results.append(result)
        if result['status'] != 'downloaded':
            break
        data = json.loads((ROOT / result['file']).read_text())
        url = data.get('next')
        page += 1
    (ROOT / 'downloads_remaining.json').write_text(json.dumps(results, ensure_ascii=False, indent=2))
