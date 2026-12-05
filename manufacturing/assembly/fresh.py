"""Fail the reproduction gate if fresh ERC, fit, panel or signed path results drift."""
from pathlib import Path
import sys
from audit import read, erc, check, E


def verify(fresh):
    check(erc(read(fresh/'erc.json')) == erc(read(E/'erc.json.gz')), 'fresh ERC differences')
    fit = read(fresh/'fit.json')
    check(fit['objections'] == [] and fit['underside']['stack_nominal_mm'] == 4, 'fresh fit/stack')
    check(read(fresh/'panel.json') == read(E/'panel.json'), 'fresh panel poses/counts')
    # Rows include ordered endpoint identities, polarity, planar and vertical lengths.
    check(read(fresh/'paths.json') == read(E/'paths.json'), 'fresh signed SI paths differ')
    paths = {p['channel']:p['length_proxy_skew_mm'] for p in read(fresh/'paths.json')}
    for pair, ref in [('CTX2', .10273), ('CRX1', .11644)]:
        upstream = paths['USB31_TX' if pair == 'CTX2' else 'USB31_RX']
        # Mux terminal mapping inverts the local signed segment in this channel.
        signed = upstream - paths[pair]
        check(abs(signed-ref)<.00002 and signed>.10, f'{pair} changed: requalify signed channel')
    print('Fresh ERC, fit, panel and signed SI witnesses reproduced; SS skew/production holds remain.')


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
