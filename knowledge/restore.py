"""Restore locally retrieved article text that is not redistributed by this repo."""
import json
from pathlib import Path
from download import get
from build import build

ROOT=Path(__file__).resolve().parent
ARTICLE='PMC4278349'

if __name__=='__main__':
    raw=ROOT/'raw'/f'{ARTICLE}.xml'
    if not raw.exists():
        result=get((raw.name,f'https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/{ARTICLE}/unicode'))
        if result['status']!='downloaded':
            raise SystemExit('Не удалось получить статью. Остальные модули и готовый индекс доступны; повторите позже.')
    build()
    print('Локальные исходники восстановлены, индекс базы пересобран.')
