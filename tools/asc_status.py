"""Print App Store review/release status for KAGAN (read-only)."""
import os, time, jwt, requests
APP = '6842574788'
def tok():
    now = int(time.time())
    return jwt.encode({'iss': os.environ['ASC_ISSUER_ID'], 'iat': now, 'exp': now + 1100, 'aud': 'appstoreconnect-v1'},
                      os.environ['ASC_KEY_P8'], algorithm='ES256', headers={'kid': os.environ['ASC_KEY_ID'], 'typ': 'JWT'})
H = {'Authorization': 'Bearer ' + tok()}
def g(p, **q): r = requests.get('https://api.appstoreconnect.apple.com/v1/' + p, headers=H, params=q); return r.json()
for v in g(f'apps/{APP}/appStoreVersions', limit=5).get('data', []):
    a = v['attributes']; print('VERSION', a.get('versionString'), a.get('appStoreState'), a.get('appVersionState'), a.get('createdDate'))
for s in g(f'apps/{APP}/reviewSubmissions', limit=5).get('data', []):
    a = s['attributes']; print('SUBMISSION', a.get('state'), a.get('submittedDate'))
for p in g(f'apps/{APP}/inAppPurchasesV2', limit=10).get('data', []):
    a = p['attributes']; print('IAP', a.get('productId'), a.get('state'))
