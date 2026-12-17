"""Create App Store version 4.5, attach the newest processed 4.5 build, set "What's New" in 7 languages
and submit it for review. Texts/screenshots are copied by Apple from the previous version. Safe to re-run."""
import sys, time, urllib.error
sys.path.insert(0, 'tools')
from asc_listing import api, APP_ID, COPYRIGHT, L, SUPPORT, SITE

VER = '4.5'
NEW = {
    'tr': "• Elmasla devam edince tam silah gücü, füzeler ve 8 saniye seri ateş\n• Yeni, daha gerçekçi ses efektleri\n"
          "• Ekranda henüz görünmeyen düşmanlar artık vurulmuyor\n• Oyun başında jetin her zaman 3D görünüyor\n• Hata düzeltmeleri",
    'en-US': "• Continuing with gems now restores full firepower, missiles and 8 s of rapid fire\n• New, more realistic sound effects\n"
             "• Enemies that are not yet on screen can no longer be hit\n• Your jet always appears in 3D from the first frame\n• Bug fixes",
    'ru': "• Продолжение за кристаллы возвращает полную огневую мощь, ракеты и 8 с скорострельности\n• Новые, более реалистичные звуки\n"
          "• Враги за пределами экрана больше не поражаются\n• Самолёт с первого кадра отображается в 3D\n• Исправления ошибок",
    'de-DE': "• Weiterspielen mit Edelsteinen gibt volle Feuerkraft, Raketen und 8 s Schnellfeuer\n• Neue, realistischere Soundeffekte\n"
             "• Gegner außerhalb des Bildschirms können nicht mehr getroffen werden\n• Dein Jet erscheint sofort in 3D\n• Fehlerbehebungen",
    'fr-FR': "• Continuer avec des gemmes rend toute la puissance de feu, les missiles et 8 s de tir rapide\n• Nouveaux effets sonores plus réalistes\n"
             "• Les ennemis hors de l'écran ne peuvent plus être touchés\n• Votre jet s'affiche en 3D dès la première image\n• Corrections de bugs",
    'es-ES': "• Continuar con gemas devuelve toda la potencia de fuego, los misiles y 8 s de disparo rápido\n• Nuevos efectos de sonido más realistas\n"
             "• Ya no se puede alcanzar a enemigos fuera de la pantalla\n• Tu caza aparece en 3D desde el primer momento\n• Corrección de errores",
    'zh-Hans': "• 使用钻石继续游戏时恢复满火力、导弹并获得 8 秒速射\n• 全新更逼真的音效\n• 屏幕外的敌人不再会被击中\n• 战机从第一帧起即以 3D 显示\n• 错误修复",
}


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
    submit(v['id'])
    print('\nDONE')
