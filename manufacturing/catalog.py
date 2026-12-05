"""Refresh selected catalog facts only. No CAD, BOM, refs, coords, order qty or credentials sent."""
import csv
import datetime as dt
import html
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
STOP_DETAIL = Event()  # honor a detail-page rate limit for the rest of a run
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
HW = HERE.parent / 'hardware'
URL = 'https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList'


def choices(carrier_xml):
    out = {}
    def put(scope, refs, lookup, basis, gate):
        for ref in refs.split():
            assert (scope, ref) not in out, (scope, ref)
            out[scope, ref] = lookup, basis, gate
    for row in csv.DictReader((HERE / 'choices.csv').open()):
        put(*row.values())
    for r in csv.DictReader((HW / 'servo/bom.csv').open()):
        if r['Manufacturer'] == 'PCB copper only': continue
        put('servo', r['Reference'], r['MPN or selection'].split(' (')[0], 'design', r['Notes'])
    for c in ET.parse(carrier_xml).findall('.//components/comp'):
        fields = {f.get('name'): f.text for f in c.findall('fields/field')}
        if fields.get('Supplier Part'):
            put('carrier', c.get('ref'), fields['Supplier Part'], 'schematic supplier ID', 'Reconcile MPN vs value, finish, pin 1 and fitted variant')
    return out


def lookup(key):
    import requests
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    row = {'lookup':key, 'checked_utc':now}
    payload = {'keyword':key, 'searchType':2, 'currentPage':1, 'pageSize':25}
    # Exact manufacturer strings only (or exact component code). Multiple manufacturers
    # with generic part numbers remain unqualified until engineer reviews the selected brand.
    resp = requests.post(URL, json=payload, timeout=22)
    if not resp.ok: return dict(row, result=f'query unavailable HTTP {resp.status_code}')
    obj = resp.json(); assert obj['code'] == 200, obj.get('msg')
    hits = [x for x in (obj['data']['componentPageInfo']['list'] or []) if key.casefold() in (str(x['componentCode']).casefold(), str(x['componentModelEn']).casefold())]
    if not hits: return dict(row, result='no exact result in first 25 (not proof unavailable)')
    hits.sort(key=lambda x: (x['componentLibraryType']!='base', not x['preferredComponentFlag'], -(x['stockCount'] or 0), x['componentCode']))
    hit = hits[0]; code = hit['componentCode']; url = 'https://jlcpcb.com/partdetail/'+code
    text = ''
    if not STOP_DETAIL.is_set():
        resp = requests.get(url, timeout=22)
        if resp.status_code == 429:
            STOP_DETAIL.set()
        elif resp.ok:
            text = ' '.join(html.unescape(re.sub('<[^>]+>',' ',re.sub(r'<(script|style)\b[^>]*>.*?</\1>','',resp.text,flags=re.S))).split())
    service = re.search(r'PCBA Type (Economic and Standard|Standard and Economic|Standard|Economic)', text)
    typ = {'base':'Basic','expand':'Extended'}.get(hit['componentLibraryType'],hit['componentLibraryType'])
    return dict(row, result='exact ID', mpn=hit['componentModelEn'], maker=hit['componentBrandEn'], code=code, package=hit['componentSpecificationEn'], description=hit['describe'], library=typ, preferred=str(hit['preferredComponentFlag']), pcba=service[1] if service else 'not established', stock_snapshot=hit['stockCount'], source=url)


if __name__ == '__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('carrier_xml'); args=p.parse_args()
    keys=sorted({x[0] for x in choices(args.carrier_xml).values()}); fields='lookup checked_utc result mpn maker code package description library preferred pcba stock_snapshot source'.split()
    with ThreadPoolExecutor(4) as pool:
        rows=list(pool.map(lookup,keys))
    with (HERE/'catalog.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(f'{len(rows)} keys checked; {sum(r["result"]=="exact ID" for r in rows)} exact catalog IDs')
