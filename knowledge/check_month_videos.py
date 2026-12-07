"""Validate YouTube links through public oEmbed metadata; does not download videos."""
import concurrent.futures
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
program=json.loads((ROOT/'knowledge/equipment_month_2027.json').read_text())
ids={x['v'] for x in program['exercises'].values()}
ids.update(x['id'] for x in program['morning'])
ids.update(x[0] for x in program['stretches'].values())
ids.update(x['warmupId'] for x in program['sessions'].values() if 'warmupId' in x)
# Existing bodyweight demonstrations that the new cycle reuses.
ids.update(['HDL33K7rYGc','SCNI4TBFOnA','r7u7aofrP3g','dtWBAJbuuKg','XbMvNlCUnXA','4xRpGgttca8','BPtFR9TEGDU','q4hzrrvIFtk','qct-gB6bukE','Y1khBnXE83Q'])

def get(video):
    url='https://www.youtube.com/oembed?'+urllib.parse.urlencode({'url':'https://www.youtube.com/watch?v='+video,'format':'json'})
    try:
        with urllib.request.urlopen(url,timeout=12) as response:
            data=json.load(response)
        result={'id':video,'status':'available','title':data['title'],'author':data.get('author_name'),'oembed_url':url,'verification':'metadata_only_not_visual_review'}
    except Exception as exc:
        result={'id':video,'status':'failed','error':str(exc),'oembed_url':url}
    print(json.dumps(result,ensure_ascii=False),flush=True)
    return result

if __name__=='__main__':
    if len(sys.argv)>1:
        ids=set(sys.argv[1:])
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        results=list(pool.map(get,sorted(ids)))
    path=ROOT/'knowledge/month_video_checks.json'
    if path.exists():
        merged={x['id']:x for x in json.loads(path.read_text())}
        merged.update({x['id']:x for x in results})
        results=list(merged.values())
    (ROOT/'knowledge/month_video_checks.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
