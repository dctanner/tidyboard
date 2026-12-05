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
            if (scope, ref) in out:raise ValueError(('duplicate procurement selection',scope,ref))
            out[scope, ref] = lookup, basis, gate
    for row in csv.DictReader((HERE / 'choices.csv').open()):
        put(*row.values())
    for r in csv.DictReader((HW / 'servo/bom.csv').open()):
        if r['Manufacturer'] == 'PCB copper only': continue
        mpn=r['MPN or selection'].split(' (')[0]
        put('servo', r['Reference'], '0022035035' if mpn=='22-03-5035' else mpn, 'design', r['Notes'])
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
    obj = resp.json()
    if obj['code'] != 200:raise ValueError(obj.get('msg'))
    hits = [x for x in (obj['data']['componentPageInfo']['list'] or []) if key.casefold() in (str(x['componentCode']).casefold(), str(x['componentModelEn']).casefold())]
    # Device strings are not globally unique. Never let cheaper same-name clones
    # outrank the actual design manufacturer. Approved packaging aliases are explicit.
    maker = {'SN74LVC1G17DBVR':'Texas Instruments','SN74LVC1G07DBVR':'Texas Instruments','TLV76033DBZR':'Texas Instruments','TPD1E05U06DYAR':'Texas Instruments','USBLC6-2SC6':'STMicroelectronics','BAT54WS-7-F':'Diodes Incorporated','3568':'Keystone','1711725':'Phoenix Contact','0022035035':'MOLEX'}.get(key)
    if maker: hits = [h for h in hits if h['componentBrandEn'] == maker]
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
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('carrier_xml');p.add_argument('--keep-existing',action='store_true',help='only check missing keys; keep per-key evidence timestamps'); args=p.parse_args()
    keys=sorted({x[0] for x in choices(args.carrier_xml).values()} | {'0297015.WXNV'}); fields='lookup checked_utc result mpn maker code package description library preferred pcba stock_snapshot source'.split()
    existing={r['lookup']:r for r in csv.DictReader((HERE/'catalog.csv').open())} if args.keep_existing else {}
    with ThreadPoolExecutor(3) as pool:
        existing.update((r['lookup'],r) for r in pool.map(lookup,[k for k in keys if k not in existing]))
    rows=[existing[k] for k in keys]
    with (HERE/'catalog.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(f'{len(rows)} keys checked; {sum(r["result"]=="exact ID" for r in rows)} exact catalog IDs')
