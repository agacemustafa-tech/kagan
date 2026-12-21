"""Create the next App Store version, attach the newest processed 4.5 build, set "What's New" in 7 languages
and submit it for review. Texts/screenshots are copied by Apple from the previous version. Safe to re-run."""
import sys, time, urllib.error
sys.path.insert(0, 'tools')
from asc_listing import api, APP_ID, COPYRIGHT, L, SUPPORT, SITE
import os, hashlib, urllib.request

VER = '4.7'
NEW = {
    'tr': "• Sefer haritası: her bölüm hayali bir ülkede geçiyor\n• PİLOTLAR: 8 pilot kartı, rozetle aç ve terfi ettir\n"
          "• Oyun kaldığın bölümden devam ediyor\n• Can kaybında ateş gücü artık düşmüyor\n• Telefon görüşmesinden sonra ses kaybı giderildi",
    'en-US': "• Campaign map: every level takes place in a fictional country\n• PILOTS: 8 pilot cards, unlock and promote them with badges\n"
             "• Continue from the level you reached\n• Losing a life no longer lowers your firepower\n• Fixed sound loss after a phone call",
    'ru': "• Карта похода: каждый уровень проходит в вымышленной стране\n• ПИЛОТЫ: 8 карточек пилотов, открывайте и повышайте их за значки\n"
          "• Игра продолжается с достигнутого уровня\n• Потеря жизни больше не снижает огневую мощь\n• Исправлена пропажа звука после звонка",
    'de-DE': "• Feldzugkarte: jedes Level spielt in einem erfundenen Land\n• PILOTEN: 8 Pilotenkarten, mit Abzeichen freischalten und befördern\n"
             "• Weiterspielen ab dem erreichten Level\n• Ein verlorenes Leben senkt die Feuerkraft nicht mehr\n• Tonausfall nach Anrufen behoben",
    'fr-FR': "• Carte de campagne : chaque niveau se déroule dans un pays imaginaire\n• PILOTES : 8 cartes de pilotes à débloquer et promouvoir avec des insignes\n"
             "• Reprenez au niveau atteint\n• Perdre une vie ne réduit plus la puissance de feu\n• Correction de la perte du son après un appel",
    'es-ES': "• Mapa de campaña: cada nivel transcurre en un país ficticio\n• PILOTOS: 8 cartas de piloto, desbloquéalas y ascíendelas con insignias\n"
             "• Continúa desde el nivel alcanzado\n• Perder una vida ya no reduce la potencia de fuego\n• Corregida la pérdida de sonido tras una llamada",
    'zh-Hans': "• 远征地图：每一关都在一个虚构国家进行\n• 飞行员：8 张飞行员卡，用徽章解锁和晋升\n• 从到达的关卡继续游戏\n• 损失生命不再降低火力\n• 修复来电后声音消失的问题",
}
PREVIEW = 'tools/preview/app-preview.mp4'   # 886x1920, 30 s, real gameplay captured on an iPhone


def preview(vid):
    """Upload the App Preview video to the primary language and Turkish (other languages fall back to the primary)."""
    if not os.path.exists(PREVIEW):
        print('  no preview file'); return []
    prim = api('GET', f'/v1/apps/{APP_ID}')['data']['attributes'].get('primaryLocale')
    locs = {x['attributes']['locale']: x['id'] for x in api('GET', f'/v1/appStoreVersions/{vid}/appStoreVersionLocalizations')['data']}
    blob = open(PREVIEW, 'rb').read(); ids = []
    for loc in dict.fromkeys([prim, 'tr']):
        if loc not in locs: continue
        sets = api('GET', f'/v1/appStoreVersionLocalizations/{locs[loc]}/appPreviewSets')['data']
        ps = next((x for x in sets if x['attributes'].get('previewType') == 'IPHONE_67'), None)
        if ps:
            old = api('GET', f'/v1/appPreviewSets/{ps["id"]}/appPreviews')['data']
            if old: print(f'  {loc}: preview already there'); ids += [o['id'] for o in old]; continue
        else:
            ps = api('POST', '/v1/appPreviewSets', {'data': {'type': 'appPreviewSets', 'attributes': {'previewType': 'IPHONE_67'},
                'relationships': {'appStoreVersionLocalization': {'data': {'type': 'appStoreVersionLocalizations', 'id': locs[loc]}}}}})['data']
        r = api('POST', '/v1/appPreviews', {'data': {'type': 'appPreviews', 'attributes': {'fileName': 'kagan-preview.mp4',
            'fileSize': len(blob), 'mimeType': 'video/mp4', 'previewFrameTimeCode': '00:00:01:00'},
            'relationships': {'appPreviewSet': {'data': {'type': 'appPreviewSets', 'id': ps['id']}}}}})['data']
        for op in r['attributes']['uploadOperations']:
            part = blob[op['offset']:op['offset'] + op['length']]
            urllib.request.urlopen(urllib.request.Request(op['url'], data=part, method=op['method'],
                headers={h['name']: h['value'] for h in op.get('requestHeaders', [])}), timeout=300).read()
        api('PATCH', f'/v1/appPreviews/{r["id"]}', {'data': {'type': 'appPreviews', 'id': r['id'],
            'attributes': {'uploaded': True, 'sourceFileChecksum': hashlib.md5(blob).hexdigest()}}})
        print(f'  {loc}: preview uploaded'); ids.append(r['id'])
    # Apple processes the video; wait until it is done before submitting
    for _ in range(60):
        st = [api('GET', f'/v1/appPreviews/{i}')['data']['attributes'].get('assetDeliveryState', {}).get('state') for i in ids]
        print('  preview processing:', st)
        if all(x in ('COMPLETE', 'FAILED') for x in st): break
        time.sleep(20)
    return ids


def newest_build():
    for attempt in range(40):
        r = api('GET', f'/v1/builds?filter[app]={APP_ID}&filter[preReleaseVersion.version]={VER}&sort=-uploadedDate&limit=5')
        for b in r['data']:
            print('  build', b['attributes'].get('version'), b['attributes'].get('processingState'), b['attributes'].get('uploadedDate'))
        if r['data'] and r['data'][0]['attributes'].get('processingState') == 'VALID':
            return r['data'][0]
        print('  newest build still processing, waiting 30 s')
        time.sleep(30)
    raise SystemExit('no processed build')


def get_version():
    vs = api('GET', f'/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&limit=10')['data']
    for v in vs:
        print('  version', v['attributes'].get('versionString'), v['attributes'].get('appStoreState'))
    for v in vs:
        if v['attributes'].get('versionString') == VER:
            return v
    r = api('POST', '/v1/appStoreVersions', {'data': {'type': 'appStoreVersions',
        'attributes': {'platform': 'IOS', 'versionString': VER, 'copyright': COPYRIGHT, 'releaseType': 'AFTER_APPROVAL'},
        'relationships': {'app': {'data': {'type': 'apps', 'id': APP_ID}}}}})
    print('  created version', VER)
    return r['data']


def whats_new(vid):
    have = {x['attributes']['locale']: x['id'] for x in api('GET', f'/v1/appStoreVersions/{vid}/appStoreVersionLocalizations')['data']}
    print('  locales:', list(have))
    for loc, txt in NEW.items():
        try:
            if loc in have:
                api('PATCH', f'/v1/appStoreVersionLocalizations/{have[loc]}', {'data': {'type': 'appStoreVersionLocalizations',
                    'id': have[loc], 'attributes': {'whatsNew': txt}}})
            else:
                v = L[loc]
                api('POST', '/v1/appStoreVersionLocalizations', {'data': {'type': 'appStoreVersionLocalizations',
                    'attributes': {'locale': loc, 'whatsNew': txt, 'description': v[5], 'keywords': v[3],
                                   'promotionalText': v[4], 'supportUrl': SUPPORT, 'marketingUrl': SITE},
                    'relationships': {'appStoreVersion': {'data': {'type': 'appStoreVersions', 'id': vid}}}}})
            print(f'  {loc}: what\'s new set')
        except urllib.error.HTTPError:
            print(f'  {loc}: failed')


def submit(vid):
    open_states = ('READY_FOR_REVIEW', 'WAITING_FOR_REVIEW', 'IN_REVIEW', 'UNRESOLVED_ISSUES')
    subs = api('GET', f'/v1/reviewSubmissions?filter[app]={APP_ID}&filter[platform]=IOS&limit=10')['data']
    for s in subs:
        print('  submission', s['id'], s['attributes'].get('state'))
    sub = next((s for s in subs if s['attributes'].get('state') == 'READY_FOR_REVIEW'), None)
    if any(s['attributes'].get('state') in ('WAITING_FOR_REVIEW', 'IN_REVIEW') for s in subs):
        print('  a submission is already waiting / in review: nothing to do')
        return
    if not sub:
        sub = api('POST', '/v1/reviewSubmissions', {'data': {'type': 'reviewSubmissions', 'attributes': {'platform': 'IOS'},
            'relationships': {'app': {'data': {'type': 'apps', 'id': APP_ID}}}}})['data']
        print('  created submission', sub['id'])
    try:
        api('POST', '/v1/reviewSubmissionItems', {'data': {'type': 'reviewSubmissionItems', 'relationships': {
            'reviewSubmission': {'data': {'type': 'reviewSubmissions', 'id': sub['id']}},
            'appStoreVersion': {'data': {'type': 'appStoreVersions', 'id': vid}}}}})
        print('  version added to submission')
    except urllib.error.HTTPError:
        print('  (item add failed, maybe already added)')
    r = api('PATCH', f'/v1/reviewSubmissions/{sub["id"]}', {'data': {'type': 'reviewSubmissions', 'id': sub['id'],
        'attributes': {'submitted': True}}})
    print('  SUBMITTED, state:', r['data']['attributes'].get('state'))


if __name__ == '__main__':
    b = newest_build()
    v = get_version()
    api('PATCH', f'/v1/appStoreVersions/{v["id"]}', {'data': {'type': 'appStoreVersions', 'id': v['id'],
        'attributes': {'copyright': COPYRIGHT, 'releaseType': 'AFTER_APPROVAL'}}})
    api('PATCH', f'/v1/appStoreVersions/{v["id"]}/relationships/build', {'data': {'type': 'builds', 'id': b['id']}})
    print(f'  version {VER} uses build {b["attributes"].get("version")}')
    whats_new(v['id'])
    try:
        preview(v['id'])
    except urllib.error.HTTPError:
        print('  (preview failed, submitting without it)')
    submit(v['id'])
    print('\nDONE')
