"""Creates the KAĞAN gem packs as consumable in-app purchases in App Store Connect.

Safe to run again: every step checks what already exists and only adds what is missing.
Needs env ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_P8. Usage: python tools/asc_iap.py <review-screenshot.png>
"""
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

import jwt

APP_ID = '6842574788'
API = 'https://api.appstoreconnect.apple.com'
REVIEW_NOTE = ('Gems are a consumable in-game currency. Open STORE (the gem button on the main menu) - '
               'the four gem packs are at the top. Gems unlock jets and let the player continue a mission.')
# product id, gems, USD price (same ids as Google Play and IAP_IDS in index.html)
PRODUCTS = [('gems_80', 80, '0.99'), ('gems_450', 450, '4.99'), ('gems_1000', 1000, '9.99'), ('gems_2200', 2200, '19.99')]
LOC = {
    'en-US': ('{n} Gems', '{n} gems to unlock jets and continue missions.'),
    'tr': ('{n} Elmas', 'Uçak açmak ve göreve devam etmek için {n} elmas.'),
    'ru': ('{n} кристаллов', '{n} кристаллов для самолётов и продолжения боя.'),
}


def token():
    now = int(time.time())
    return jwt.encode({'iss': os.environ['ASC_ISSUER_ID'], 'iat': now, 'exp': now + 1100, 'aud': 'appstoreconnect-v1'},
                      os.environ['ASC_KEY_P8'], algorithm='ES256', headers={'kid': os.environ['ASC_KEY_ID'], 'typ': 'JWT'})


def api(method, path, body=None, ok404=False):
    url = path if path.startswith('http') else API + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={'Authorization': 'Bearer ' + token(), 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors='replace')
        if ok404 and e.code == 404:
            return None
        print(f'!! {method} {path} -> HTTP {e.code}\n{txt[:2000]}')
        raise


def all_pages(path):
    out, nxt = [], path
    while nxt:
        r = api('GET', nxt)
        out += r.get('data', [])
        nxt = r.get('links', {}).get('next')
    return out


def find_or_create(pid, n):
    r = api('GET', f'/v1/apps/{APP_ID}/inAppPurchasesV2?filter[productId]={pid}')
    if r['data']:
        print(f'  exists: {r["data"][0]["id"]} state={r["data"][0]["attributes"].get("state")}')
        return r['data'][0]['id']
    r = api('POST', '/v2/inAppPurchases', {'data': {'type': 'inAppPurchases', 'attributes': {
        'name': f'{n} Gems', 'productId': pid, 'inAppPurchaseType': 'CONSUMABLE', 'reviewNote': REVIEW_NOTE},
        'relationships': {'app': {'data': {'type': 'apps', 'id': APP_ID}}}}})
    print(f'  created: {r["data"]["id"]}')
    return r['data']['id']


def localizations(iid, n):
    have = {x['attributes']['locale'] for x in api('GET', f'/v2/inAppPurchases/{iid}/inAppPurchaseLocalizations')['data']}
    for loc, (name, desc) in LOC.items():
        if loc in have:
            continue
        api('POST', '/v1/inAppPurchaseLocalizations', {'data': {'type': 'inAppPurchaseLocalizations',
            'attributes': {'locale': loc, 'name': name.format(n=n), 'description': desc.format(n=n)},
            'relationships': {'inAppPurchaseV2': {'data': {'type': 'inAppPurchases', 'id': iid}}}}})
        print(f'  localization added: {loc}')


def price(iid, usd):
    r = api('GET', f'/v2/inAppPurchases/{iid}/iapPriceSchedule', ok404=True)
    if r and r.get('data'):
        print('  price schedule exists')
        return
    pts = all_pages(f'/v2/inAppPurchases/{iid}/pricePoints?filter[territory]=USA&limit=200')
    pp = next((p for p in pts if p['attributes'].get('customerPrice') == usd), None)
    if not pp:
        raise SystemExit(f'no USA price point {usd}; first ones: {[p["attributes"].get("customerPrice") for p in pts[:10]]}')
    api('POST', '/v1/inAppPurchasePriceSchedules', {
        'data': {'type': 'inAppPurchasePriceSchedules', 'relationships': {
            'inAppPurchase': {'data': {'type': 'inAppPurchases', 'id': iid}},
            'baseTerritory': {'data': {'type': 'territories', 'id': 'USA'}},
            'manualPrices': {'data': [{'type': 'inAppPurchasePrices', 'id': '${price0}'}]}}},
        'included': [{'type': 'inAppPurchasePrices', 'id': '${price0}', 'attributes': {'startDate': None},
                      'relationships': {'inAppPurchasePricePoint': {'data': {'type': 'inAppPurchasePricePoints', 'id': pp['id']}}}}]})
    print(f'  price set: USD {usd} (other countries follow Apple\'s equalized prices)')


def availability(iid, territories):
    r = api('GET', f'/v2/inAppPurchases/{iid}/inAppPurchaseAvailability', ok404=True)
    if r and r.get('data'):
        print('  availability exists')
        return
    api('POST', '/v1/inAppPurchaseAvailabilities', {'data': {'type': 'inAppPurchaseAvailabilities',
        'attributes': {'availableInNewTerritories': True},
        'relationships': {'inAppPurchase': {'data': {'type': 'inAppPurchases', 'id': iid}},
                          'availableTerritories': {'data': [{'type': 'territories', 'id': t} for t in territories]}}}})
    print(f'  availability set: {len(territories)} countries (China mainland excluded)')


def screenshot(iid, png):
    r = api('GET', f'/v2/inAppPurchases/{iid}/appStoreReviewScreenshot', ok404=True)
    if r and r.get('data'):
        print('  review screenshot exists')
        return
    blob = open(png, 'rb').read()
    r = api('POST', '/v1/inAppPurchaseAppStoreReviewScreenshots', {'data': {
        'type': 'inAppPurchaseAppStoreReviewScreenshots', 'attributes': {'fileName': 'gem-store.png', 'fileSize': len(blob)},
        'relationships': {'inAppPurchaseV2': {'data': {'type': 'inAppPurchases', 'id': iid}}}}})
    sid = r['data']['id']
    for op in r['data']['attributes']['uploadOperations']:
        part = blob[op['offset']:op['offset'] + op['length']]
        req = urllib.request.Request(op['url'], data=part, method=op['method'],
                                     headers={h['name']: h['value'] for h in op.get('requestHeaders', [])})
        urllib.request.urlopen(req, timeout=120).read()
    api('PATCH', f'/v1/inAppPurchaseAppStoreReviewScreenshots/{sid}', {'data': {
        'type': 'inAppPurchaseAppStoreReviewScreenshots', 'id': sid,
        'attributes': {'uploaded': True, 'sourceFileChecksum': hashlib.md5(blob).hexdigest()}}})
    print('  review screenshot uploaded')


def main():
    png = sys.argv[1]
    app = api('GET', f'/v1/apps/{APP_ID}')['data']['attributes']
    print(f'app: {app.get("name")} ({app.get("bundleId")}) primary locale {app.get("primaryLocale")}')
    territories = [t['id'] for t in all_pages('/v1/territories?limit=200') if t['id'] != 'CHN']
    for pid, n, usd in PRODUCTS:
        print(f'== {pid}: {n} gems, USD {usd}')
        iid = find_or_create(pid, n)
        for step in (lambda: localizations(iid, n), lambda: price(iid, usd),
                     lambda: availability(iid, territories), lambda: screenshot(iid, png)):
            try:
                step()
            except urllib.error.HTTPError:
                print('  (step failed, continuing)')
        st = api('GET', f'/v2/inAppPurchases/{iid}')['data']['attributes'].get('state')
        print(f'  state now: {st}')


if __name__ == '__main__':
    main()
