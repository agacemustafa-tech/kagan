"""Fills the App Store listing of KAĞAN in App Store Connect (safe to re-run; it only fills/updates).

Category, subtitle, privacy URL, age rating, version number + build, descriptions/keywords in 7 languages,
iPhone 6.7" screenshots, App Review contact, free price, availability (all but China mainland).
It never submits for review. Needs env ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_P8.
Usage: python tools/asc_listing.py <screenshots-dir with tr/en/ru/de/fr/es/zh subfolders>
"""
import hashlib
import json
import os
import sys
import time
import traceback
import urllib.error
import urllib.request

import jwt

APP_ID = '6842574788'
API = 'https://api.appstoreconnect.apple.com'
SITE = 'https://agacemustafa-tech.github.io/kagan/'
PRIVACY = SITE + 'privacy.html'
SUPPORT = SITE + 'support.html'
COPYRIGHT = '2026 Mustafa Önal'
REVIEW = dict(contactFirstName='Mustafa', contactLastName='Onal', contactPhone='+905423718470',
              contactEmail='agacegames.kagan@gmail.com', demoAccountRequired=False,
              notes=(
                  "1. Screen recording: attached to our reply in App Review (recorded on iPhone 13 Pro Max, latest iOS). It shows launch, "
                  "Captain Ece's briefing, gameplay, a boss fight, the hangar and a sandbox purchase of a gem pack.\n"
                  "2. Purpose and audience: KAGAN is an offline vertical arcade shooter for casual players aged 9+. The player flies a "
                  "fighter jet through 6 fictional operations and defeats boss ships. It provides short, fun gaming sessions.\n"
                  "3. Access: no setup, login or account. Tap TAKE OFF on the main menu; Captain Ece explains the controls (drag the jet "
                  "with a finger, firing is automatic, bomb button at bottom right).\n"
                  "4. External services: only Apple In-App Purchase (StoreKit) for gem packs. No servers, no analytics, no ads, no AI services. "
                  "Fonts may load from Google Fonts.\n"
                  "5. Regional differences: none. The app works the same in all regions; only the language follows the device (7 languages).\n"
                  "6. Regulated industry / third-party material: not applicable. All art, characters and names are original; no real flags or logos.\n"
                  "7. In-App Purchase: four consumable gem packs (gems_80, gems_450, gems_1000, gems_2200), opened with the gem button on the "
                  "main menu (STORE). Gems unlock jets earlier and let the player continue a mission after being shot down. "
                  "Everything can also be earned by playing."))

# locale -> (shots folder, app name, subtitle, keywords, promo text, description)
L = {}
L['tr'] = ('tr', 'KAGAN: Jet Savaşı', 'Türk jetleriyle gökyüzü savaşı',
           'uçak,jet,savaş uçağı,shooter,arcade,hava,pilot,siha,helikopter,boss,bomba,türk,atış,füze',
           "Yüzbaşı Ece seni bekliyor Komutan! Türk savaş jetleriyle 6 harekâtı tamamla, dev düşman gemilerini indir.",
           """KAĞAN – Jet Savaşı, Türk savaş jetleriyle oynanan hızlı ve heyecanlı bir arcade uçak oyunu!

Yüzbaşı Ece'nin brifingini al, kokpite geç ve gökyüzünü düşmandan temizle. Uçağını parmağınla yönet, ateş otomatik: sen mermilerden kaç, hedefleri vur.

ÖZELLİKLER
• 6 harekât: Şafak, Kartal, Gece Kuşu, Beyaz Kalkan, Fırtına ve Zirve
• Her harekâtın sonunda dev düşman gemileri: Ana Gemi, Uçan Kale ve Kara Kanat. Yarı canında öfkelenirler!
• Hangarda açılan savaş jetleri, SİHA'lar ve refakat helikopterleri
• Atölyede mühimmat, zırh, kalkan ve bomba yükseltmeleri
• Güç kutuları: kalkan, hızlı ateş, mıknatıs ve daha fazlası
• Zor anlar için bomba; güdümlü füzelere karşı fişek ve gemisavar füze
• Günlük ödüller, görevler ve başarımlar
• 7 dil: Türkçe, English, Русский, Deutsch, Français, Español, 中文
• Hesap gerekmez, internetsiz de oynanır

Oyun ücretsizdir. İsteğe bağlı elmas paketleri satın alınabilir: elmaslarla uçakları beklemeden açabilir, düştüğünde kaldığın yerden devam edebilirsin.

Destek: agacegames.kagan@gmail.com""")
L['en-US'] = ('en', 'KAGAN: Jet Fighter', 'Arcade jet shooter in the sky',
              'jet,plane,shooter,arcade,air,fighter,pilot,war,shmup,drone,boss,bomb,sky,aircraft,missile',
              "Captain Ece is waiting for you, Commander! Fly Turkish fighter jets through 6 operations and take down giant enemy ships.",
              """KAĞAN – Jet Fighter is a fast, action-packed arcade shooter where you fly Turkish fighter jets!

Get your briefing from Captain Ece, jump into the cockpit and clear the skies. Steer your jet with your finger and firing is automatic: dodge the bullets and hit your targets.

FEATURES
• 6 operations: Dawn, Eagle, Nighthawk, White Shield, Storm and Summit
• Giant enemy ships at the end of every operation: the Mothership, the Flying Fortress and the Black Wing. They get enraged at half health!
• Unlock fighter jets, combat drones and escort helicopters in the hangar
• Upgrade ammo, armor, shield and bombs in the workshop
• Power-up crates: shield, rapid fire, magnet and more
• Bombs for tight spots; flares against guided missiles and anti-ship missiles
• Daily rewards, missions and achievements
• 7 languages: Türkçe, English, Русский, Deutsch, Français, Español, 中文
• No account needed, plays offline

The game is free to play. Optional gem packs are available: gems unlock jets early and let you continue a mission where you fell.

Support: agacegames.kagan@gmail.com""")
L['ru'] = ('ru', 'KAGAN: Jet Fighter', 'Аркадный воздушный бой',
           'самолет,истребитель,шутер,аркада,пилот,небо,война,дрон,босс,бомба,стрелялка,авиация,ракета',
           "Капитан Эдже ждёт вас, командир! Пройдите 6 операций на турецких истребителях и сбейте гигантские вражеские корабли.",
           """KAĞAN – динамичный аркадный шутер, в котором вы пилотируете турецкие истребители!

Получите брифинг от капитана Эдже, садитесь в кабину и очистите небо от врага. Управляйте самолётом пальцем, огонь ведётся автоматически: уворачивайтесь от пуль и поражайте цели.

ОСОБЕННОСТИ
• 6 операций: «Рассвет», «Орёл», «Ночной ястреб», «Белый щит», «Шторм» и «Вершина»
• Гигантские вражеские корабли в конце каждой операции: Флагман, Летающая крепость и Чёрное крыло. На половине здоровья они звереют!
• Открывайте истребители, ударные дроны и вертолёты сопровождения в ангаре
• Улучшайте боезапас, броню, щит и бомбы в мастерской
• Ящики усилений: щит, скорострел, магнит и другое
• Бомба для трудных моментов; ловушки против управляемых ракет и противокорабельные ракеты
• Ежедневные награды, задания и достижения
• 7 языков: Türkçe, English, Русский, Deutsch, Français, Español, 中文
• Без аккаунта, можно играть без интернета

Игра бесплатная. Доступны необязательные пакеты кристаллов: с ними можно открывать самолёты раньше и продолжать миссию с места падения.

Поддержка: agacegames.kagan@gmail.com""")
L['de-DE'] = ('de', 'KAGAN: Jet Fighter', 'Arcade-Jet-Shooter am Himmel',
              'jet,flugzeug,shooter,arcade,kampfjet,pilot,luftkampf,drohne,boss,bombe,himmel,ballern,rakete',
              "Hauptmann Ece wartet auf dich, Kommandant! Fliege türkische Kampfjets durch 6 Operationen und hol riesige Feindschiffe vom Himmel.",
              """KAĞAN ist ein schneller Arcade-Shooter, in dem du türkische Kampfjets fliegst!

Hol dir das Briefing von Hauptmann Ece, steig ins Cockpit und säubere den Himmel. Steuere deinen Jet mit dem Finger, gefeuert wird automatisch: Weiche den Kugeln aus und triff deine Ziele.

FEATURES
• 6 Operationen: Morgenrot, Adler, Nachtfalke, Weißer Schild, Sturm und Gipfel
• Riesige Feindschiffe am Ende jeder Operation: Mutterschiff, Fliegende Festung und Schwarze Schwinge. Bei halber Energie werden sie wütend!
• Schalte im Hangar Kampfjets, Drohnen und Begleithubschrauber frei
• Verbessere Munition, Panzerung, Schild und Bomben in der Werkstatt
• Power-up-Kisten: Schild, Schnellfeuer, Magnet und mehr
• Bomben für brenzlige Momente; Täuschkörper gegen Lenkraketen und Schiffsabwehrraketen
• Tägliche Belohnungen, Missionen und Erfolge
• 7 Sprachen: Türkçe, English, Русский, Deutsch, Français, Español, 中文
• Kein Konto nötig, offline spielbar

Das Spiel ist kostenlos. Optionale Edelstein-Pakete sind erhältlich: Damit schaltest du Jets früher frei und setzt eine Mission dort fort, wo du abgestürzt bist.

Support: agacegames.kagan@gmail.com""")
L['fr-FR'] = ('fr', 'KAGAN: Jet Fighter', 'Combat aérien arcade en jet',
              'avion,jet,shooter,arcade,chasseur,pilote,combat,drone,boss,bombe,ciel,shmup,missile',
              "La Capitaine Ece vous attend, Commandant ! Pilotez des chasseurs turcs à travers 6 opérations et abattez des vaisseaux géants.",
              """KAĞAN est un shooter arcade nerveux où vous pilotez des avions de chasse turcs !

Recevez le briefing de la Capitaine Ece, montez dans le cockpit et nettoyez le ciel. Dirigez votre avion du doigt, le tir est automatique : esquivez les balles et touchez vos cibles.

FONCTIONNALITÉS
• 6 opérations : Aube, Aigle, Faucon de nuit, Bouclier blanc, Tempête et Sommet
• Des vaisseaux ennemis géants à la fin de chaque opération : le Vaisseau-mère, la Forteresse volante et l'Aile noire. Ils deviennent furieux à mi-vie !
• Débloquez des avions de chasse, des drones et des hélicoptères d'escorte au hangar
• Améliorez munitions, blindage, bouclier et bombes à l'atelier
• Caisses de bonus : bouclier, tir rapide, aimant et plus encore
• Bombes pour les moments critiques ; leurres contre les missiles guidés et missiles antinavires
• Récompenses quotidiennes, missions et succès
• 7 langues : Türkçe, English, Русский, Deutsch, Français, Español, 中文
• Aucun compte requis, jouable hors ligne

Le jeu est gratuit. Des packs de gemmes facultatifs sont disponibles : ils débloquent les avions plus tôt et permettent de reprendre une mission là où vous êtes tombé.

Support : agacegames.kagan@gmail.com""")
L['es-ES'] = ('es', 'KAGAN: Jet Fighter', 'Combate aéreo arcade en jet',
              'avion,jet,shooter,arcade,caza,piloto,combate,dron,jefe,bomba,cielo,disparos,misil',
              "¡La Capitana Ece te espera, Comandante! Pilota cazas turcos en 6 operaciones y derriba naves enemigas gigantes.",
              """¡KAĞAN es un shooter arcade trepidante en el que pilotas cazas turcos!

Recibe las órdenes de la Capitana Ece, sube a la cabina y limpia el cielo de enemigos. Dirige tu avión con el dedo y el disparo es automático: esquiva las balas y acierta en tus objetivos.

CARACTERÍSTICAS
• 6 operaciones: Alba, Águila, Halcón Nocturno, Escudo Blanco, Tormenta y Cumbre
• Naves enemigas gigantes al final de cada operación: la Nave Nodriza, la Fortaleza Volante y el Ala Negra. ¡Se enfurecen a media vida!
• Desbloquea cazas, drones de combate y helicópteros de escolta en el hangar
• Mejora munición, blindaje, escudo y bombas en el taller
• Cajas de potenciadores: escudo, disparo rápido, imán y más
• Bombas para los momentos difíciles; bengalas contra misiles guiados y misiles antibuque
• Recompensas diarias, misiones y logros
• 7 idiomas: Türkçe, English, Русский, Deutsch, Français, Español, 中文
• Sin cuenta, se juega sin conexión

El juego es gratuito. Hay paquetes de gemas opcionales: con ellas desbloqueas aviones antes y continúas la misión donde caíste.

Soporte: agacegames.kagan@gmail.com""")
L['zh-Hans'] = ('zh', 'KAGAN: Jet Fighter', '街机喷气式空战',
                '飞机,战机,射击,街机,空战,飞行员,无人机,炸弹,天空,弹幕,导弹,直升机',
                "埃杰上尉在等你，指挥官！驾驶土耳其战机完成6场行动，击落巨型敌舰。",
                """KAĞAN 是一款节奏明快的街机射击游戏，你将驾驶土耳其战机作战！

听取埃杰上尉的任务简报，进入驾驶舱，肃清天空中的敌人。用手指操控战机，自动开火：躲避子弹，击中目标。

特色
• 6场行动：黎明、雄鹰、夜鹰、白盾、风暴和巅峰
• 每场行动结束时都有巨型敌舰：母舰、空中堡垒和黑翼。血量过半时会暴怒！
• 在机库解锁战斗机、无人机和护航直升机
• 在工坊升级弹药、装甲、护盾和炸弹
• 强化箱：护盾、速射、磁铁等
• 危急时刻的炸弹；对抗制导导弹的干扰弹和反舰导弹
• 每日奖励、任务和成就
• 7种语言：Türkçe、English、Русский、Deutsch、Français、Español、中文
• 无需账号，可离线游玩

游戏免费。可选购钻石礼包：钻石可提前解锁战机，坠机后可从原处继续任务。

支持：agacegames.kagan@gmail.com""")

SHOT_ORDER = ['1-ece', '2-oyun', '3-boss', '4-tebrik', '5-hangar', '6-atolye']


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
        with urllib.request.urlopen(req, timeout=90) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors='replace')
        if ok404 and e.code == 404:
            return None
        print(f'!! {method} {path} -> HTTP {e.code}\n{txt[:2500]}')
        raise


def pages(path):
    out, nxt = [], path
    while nxt:
        r = api('GET', nxt)
        out += r.get('data', [])
        nxt = r.get('links', {}).get('next')
    return out


def step(name, fn):
    print(f'\n== {name}')
    try:
        fn()
    except urllib.error.HTTPError:
        print('  (step failed, continuing)')
    except Exception:
        traceback.print_exc()
        print('  (step failed, continuing)')


S = {}


def app_basics():
    a = api('GET', f'/v1/apps/{APP_ID}')['data']['attributes']
    S['primary'] = a.get('primaryLocale')
    print('  app:', {k: a.get(k) for k in ('name', 'bundleId', 'primaryLocale', 'contentRightsDeclaration')})
    if a.get('contentRightsDeclaration') != 'DOES_NOT_USE_THIRD_PARTY_CONTENT':
        api('PATCH', f'/v1/apps/{APP_ID}', {'data': {'type': 'apps', 'id': APP_ID,
            'attributes': {'contentRightsDeclaration': 'DOES_NOT_USE_THIRD_PARTY_CONTENT'}}})
        print('  content rights set: no third-party content')


def app_info():
    infos = api('GET', f'/v1/apps/{APP_ID}/appInfos')['data']
    for i in infos:
        print('  appInfo', i['id'], {k: v for k, v in i['attributes'].items() if 'State' in k or 'state' in k})
    info = next((i for i in infos if i['attributes'].get('appStoreState') != 'READY_FOR_SALE'), infos[0])
    S['info'] = info['id']
    api('PATCH', f'/v1/appInfos/{info["id"]}', {'data': {'type': 'appInfos', 'id': info['id'], 'relationships': {
        'primaryCategory': {'data': {'type': 'appCategories', 'id': 'GAMES'}},
        'primarySubcategoryOne': {'data': {'type': 'appCategories', 'id': 'GAMES_ACTION'}}}}})
    print('  category: Games / Action')


def info_locs():
    have = {x['attributes']['locale']: x for x in api('GET', f'/v1/appInfos/{S["info"]}/appInfoLocalizations')['data']}
    print('  existing app-info locales:', {k: v['attributes'].get('name') for k, v in have.items()})
    for loc, v in L.items():
        try:
            if loc in have:
                api('PATCH', f'/v1/appInfoLocalizations/{have[loc]["id"]}', {'data': {'type': 'appInfoLocalizations',
                    'id': have[loc]['id'], 'attributes': {'subtitle': v[2], 'privacyPolicyUrl': PRIVACY}}})
                print(f'  {loc}: subtitle + privacy updated')
            else:
                api('POST', '/v1/appInfoLocalizations', {'data': {'type': 'appInfoLocalizations',
                    'attributes': {'locale': loc, 'name': v[1], 'subtitle': v[2], 'privacyPolicyUrl': PRIVACY},
                    'relationships': {'appInfo': {'data': {'type': 'appInfos', 'id': S['info']}}}}})
                print(f'  {loc}: created ({v[1]})')
        except urllib.error.HTTPError:
            print(f'  {loc}: failed')


def age_rating():
    r = api('GET', f'/v1/appInfos/{S["info"]}/ageRatingDeclaration')['data']
    print('  current:', json.dumps(r['attributes']))
    want = {}
    for k, v in r['attributes'].items():
        if k in ('kidsAgeBand', 'ageRatingOverride', 'ageRatingOverrideV2', 'koreaAgeRatingOverride', 'developerAgeRatingInfoUrl'):
            continue
        if k == 'gracRatingClassificationNumber':
            continue
        if k == 'violenceCartoonOrFantasy':
            want[k] = 'FREQUENT_OR_INTENSE'
        elif k == 'gunsOrOtherWeapons':
            want[k] = 'INFREQUENT_OR_MILD'  # jets fire missiles and drop bombs, cartoon style, no realistic guns
        elif isinstance(v, bool) or k in ('gambling', 'unrestrictedWebAccess', 'seventeenPlus', 'lootBox', 'messagingAndChat',
                                          'userGeneratedContent', 'advertising', 'parentalControls', 'ageAssurance',
                                          'healthOrWellnessTopics', 'datingAndRelationships', 'sharedLocation',
                                          'socialMedia', 'socialMediaAgeRestricted'):
            want[k] = False
        else:
            want[k] = 'NONE'
    api('PATCH', f'/v1/ageRatingDeclarations/{r["id"]}', {'data': {'type': 'ageRatingDeclarations', 'id': r['id'], 'attributes': want}})
    print('  set:', json.dumps(want))


def version():
    builds = api('GET', f'/v1/builds?filter[app]={APP_ID}&sort=-uploadedDate&limit=10&include=preReleaseVersion')
    pre = {x['id']: x['attributes'].get('version') for x in builds.get('included', [])}
    for b in builds['data']:
        print('  build', b['attributes'].get('version'), b['attributes'].get('processingState'),
              pre.get(b['relationships']['preReleaseVersion']['data']['id']))
    b = next(b for b in builds['data'] if b['attributes'].get('processingState') == 'VALID')
    ver = pre.get(b['relationships']['preReleaseVersion']['data']['id'])
    vs = api('GET', f'/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS')['data']
    for v in vs:
        print('  version', v['id'], v['attributes'].get('versionString'), v['attributes'].get('appStoreState'))
    v = next(v for v in vs if v['attributes'].get('appStoreState') in ('PREPARE_FOR_SUBMISSION', 'DEVELOPER_REJECTED', 'REJECTED', 'METADATA_REJECTED'))
    S['ver'] = v['id']
    api('PATCH', f'/v1/appStoreVersions/{v["id"]}', {'data': {'type': 'appStoreVersions', 'id': v['id'],
        'attributes': {'versionString': ver, 'copyright': COPYRIGHT, 'releaseType': 'AFTER_APPROVAL'}}})
    api('PATCH', f'/v1/appStoreVersions/{v["id"]}/relationships/build', {'data': {'type': 'builds', 'id': b['id']}})
    print(f'  version {ver} with build {b["attributes"].get("version")}, release after approval')


def version_locs():
    have = {x['attributes']['locale']: x['id'] for x in api('GET', f'/v1/appStoreVersions/{S["ver"]}/appStoreVersionLocalizations')['data']}
    print('  existing version locales:', list(have))
    S['vloc'] = {}
    for loc, v in L.items():
        attrs = {'description': v[5], 'keywords': v[3], 'promotionalText': v[4], 'supportUrl': SUPPORT, 'marketingUrl': SITE}
        try:
            if loc in have:
                api('PATCH', f'/v1/appStoreVersionLocalizations/{have[loc]}', {'data': {'type': 'appStoreVersionLocalizations',
                    'id': have[loc], 'attributes': attrs}})
                S['vloc'][loc] = have[loc]
                print(f'  {loc}: texts updated')
            else:
                r = api('POST', '/v1/appStoreVersionLocalizations', {'data': {'type': 'appStoreVersionLocalizations',
                    'attributes': dict(attrs, locale=loc),
                    'relationships': {'appStoreVersion': {'data': {'type': 'appStoreVersions', 'id': S['ver']}}}}})
                S['vloc'][loc] = r['data']['id']
                print(f'  {loc}: texts created')
        except urllib.error.HTTPError:
            print(f'  {loc}: failed')


def upload(kind, set_rel, set_id, png):
    blob = open(png, 'rb').read()
    r = api('POST', f'/v1/{kind}', {'data': {'type': kind, 'attributes': {'fileName': os.path.basename(png), 'fileSize': len(blob)},
        'relationships': {set_rel: {'data': {'type': set_rel + 's' if not set_rel.endswith('s') else set_rel, 'id': set_id}}}}})
    sid = r['data']['id']
    for op in r['data']['attributes']['uploadOperations']:
        part = blob[op['offset']:op['offset'] + op['length']]
        req = urllib.request.Request(op['url'], data=part, method=op['method'],
                                     headers={h['name']: h['value'] for h in op.get('requestHeaders', [])})
        urllib.request.urlopen(req, timeout=120).read()
    api('PATCH', f'/v1/{kind}/{sid}', {'data': {'type': kind, 'id': sid,
        'attributes': {'uploaded': True, 'sourceFileChecksum': hashlib.md5(blob).hexdigest()}}})


def screenshots(shots_dir):
    for loc, lid in S.get('vloc', {}).items():
        folder = os.path.join(shots_dir, L[loc][0])
        files = [os.path.join(folder, n + '.png') for n in SHOT_ORDER if os.path.exists(os.path.join(folder, n + '.png'))]
        if not files:
            print(f'  {loc}: no screenshots found in {folder}')
            continue
        sets = api('GET', f'/v1/appStoreVersionLocalizations/{lid}/appScreenshotSets')['data']
        st = next((s for s in sets if s['attributes'].get('screenshotDisplayType') == 'APP_IPHONE_67'), None)
        if st:
            n = len(api('GET', f'/v1/appScreenshotSets/{st["id"]}/appScreenshots')['data'])
            if n:
                print(f'  {loc}: already has {n} screenshots')
                continue
        else:
            st = api('POST', '/v1/appScreenshotSets', {'data': {'type': 'appScreenshotSets',
                'attributes': {'screenshotDisplayType': 'APP_IPHONE_67'},
                'relationships': {'appStoreVersionLocalization': {'data': {'type': 'appStoreVersionLocalizations', 'id': lid}}}}})['data']
        for f in files:
            try:
                upload('appScreenshots', 'appScreenshotSet', st['id'], f)
            except urllib.error.HTTPError:
                print(f'  {loc}: upload failed {f}')
        print(f'  {loc}: {len(files)} screenshots uploaded')


def review():
    r = api('GET', f'/v1/appStoreVersions/{S["ver"]}/appStoreReviewDetail', ok404=True)
    if r and r.get('data'):
        api('PATCH', f'/v1/appStoreReviewDetails/{r["data"]["id"]}', {'data': {'type': 'appStoreReviewDetails',
            'id': r['data']['id'], 'attributes': REVIEW}})
        print('  review contact updated')
    else:
        api('POST', '/v1/appStoreReviewDetails', {'data': {'type': 'appStoreReviewDetails', 'attributes': REVIEW,
            'relationships': {'appStoreVersion': {'data': {'type': 'appStoreVersions', 'id': S['ver']}}}}})
        print('  review contact created')


def price():
    r = api('GET', f'/v1/apps/{APP_ID}/appPriceSchedule', ok404=True)
    if r and r.get('data'):
        mp = api('GET', f'/v1/appPriceSchedules/{r["data"]["id"]}/manualPrices?include=appPricePoint&limit=5')
        print('  price schedule exists, prices:', [x['attributes'].get('customerPrice') for x in mp.get('included', [])])
        return
    pts = pages(f'/v1/apps/{APP_ID}/appPricePoints?filter[territory]=USA&limit=200')
    pp = next(p for p in pts if float(p['attributes'].get('customerPrice') or 0) == 0)
    api('POST', '/v1/appPriceSchedules', {
        'data': {'type': 'appPriceSchedules', 'relationships': {
            'app': {'data': {'type': 'apps', 'id': APP_ID}},
            'baseTerritory': {'data': {'type': 'territories', 'id': 'USA'}},
            'manualPrices': {'data': [{'type': 'appPrices', 'id': '${p0}'}]}}},
        'included': [{'type': 'appPrices', 'id': '${p0}', 'attributes': {'startDate': None},
                      'relationships': {'appPricePoint': {'data': {'type': 'appPricePoints', 'id': pp['id']}}}}]})
    print('  price: free')


def availability():
    r = api('GET', f'/v1/apps/{APP_ID}/appAvailabilityV2', ok404=True)
    if r and r.get('data'):
        print('  availability exists:', r['data']['attributes'])
        return
    terr = [t['id'] for t in pages('/v1/territories?limit=200')]
    inc = [{'type': 'territoryAvailabilities', 'id': '${' + t + '}', 'attributes': {'available': t != 'CHN'},
            'relationships': {'territory': {'data': {'type': 'territories', 'id': t}}}} for t in terr]
    api('POST', '/v2/appAvailabilities', {'data': {'type': 'appAvailabilities', 'attributes': {'availableInNewTerritories': True},
        'relationships': {'app': {'data': {'type': 'apps', 'id': APP_ID}},
                          'territoryAvailabilities': {'data': [{'type': 'territoryAvailabilities', 'id': x['id']} for x in inc]}}},
        'included': inc})
    print(f'  availability: {len(terr) - 1} of {len(terr)} territories (China mainland off)')


def iaps():
    for i in api('GET', f'/v1/apps/{APP_ID}/inAppPurchasesV2?limit=50')['data']:
        print('  ', i['attributes'].get('productId'), i['attributes'].get('state'))


if __name__ == '__main__':
    shots = sys.argv[1] if len(sys.argv) > 1 else 'ios-shots'
    step('app basics', app_basics)
    step('app info + category', app_info)
    if 'info' in S:
        step('app info localizations', info_locs)
        step('age rating', age_rating)
    step('version + build', version)
    if 'ver' in S:
        step('version texts', version_locs)
        step('screenshots', lambda: screenshots(shots))
        step('review contact', review)
    step('price', price)
    step('availability', availability)
    step('in-app purchases', iaps)
    print('\nDONE')
