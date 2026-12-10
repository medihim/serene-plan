# 인스타그램 게시물·스토리를 읽어 dec/status.json의 발행 완료를 자동으로 표시합니다.
# 필요: 저장소 Secrets IG_ACCESS_TOKEN (+ Facebook 로그인 토큰이면 IG_USER_ID)
import json, os, re, sys, unicodedata, datetime, urllib.request, urllib.parse

TOKEN, UID = os.environ.get('IG_ACCESS_TOKEN', '').strip(), os.environ.get('IG_USER_ID', '').strip()
if not TOKEN:
    print('IG_ACCESS_TOKEN이 없어 건너뜁니다 (수동 보고만 사용).'); sys.exit(0)
# Facebook 로그인 토큰(시스템 사용자 등) = IG_USER_ID 필요 / Instagram 로그인 토큰(IGAA…) = IG_USER_ID 없이 me
if TOKEN.startswith('IG') or not UID:
    API, UID = 'https://graph.instagram.com/v21.0', 'me'
else:
    API = 'https://graph.facebook.com/v21.0'

def get(path, **q):
    q['access_token'] = TOKEN
    with urllib.request.urlopen(f'{API}/{path}?{urllib.parse.urlencode(q)}', timeout=30) as r:
        return json.load(r)

def kst_date(ts):  # '2026-12-10T11:02:33+0000'
    t = datetime.datetime.strptime(ts[:19], '%Y-%m-%dT%H:%M:%S') + datetime.timedelta(hours=9)
    return t.strftime('%Y-%m-%d')

def norm(s):
    s = unicodedata.normalize('NFKC', s or '')
    return re.sub(r'[\s「」『』、。・：:！!？?#]', '', s)

media = get(f'{UID}/media', fields='id,caption,media_type,media_product_type,timestamp,permalink', limit=50).get('data', [])
try:
    stories = get(f'{UID}/stories', fields='id,timestamp,permalink').get('data', [])
except Exception as e:  # 스토리 권한이 없으면 피드만
    print('stories skip:', e); stories = []

plan = json.load(open('dec/match.json', encoding='utf-8'))
path = 'dec/status.json'
st = json.load(open(path, encoding='utf-8'))
pub = st['published']
used = {v.get('media_id') for v in pub.values() if v.get('media_id')}
changed = []

def days(a, b):
    return (datetime.date.fromisoformat(a) - datetime.date.fromisoformat(b)).days

for p in plan:
    k = p['key']
    cur = pub.get(k, {})
    fill_only = bool(cur.get('done'))  # 수동으로 완료된 항목은 주소만 채움
    if p['kind'] == 'ops' or (fill_only and (cur.get('url') or p['kind'] == 'story')):
        continue
    if p['kind'] == 'story':
        hit = [s for s in stories if kst_date(s['timestamp']) == p['date'] and s['id'] not in used]
        if hit:
            s = hit[0]; used.add(s['id'])
            pub[k].update(done=True, date=p['date'], url=s.get('permalink', ''), note='인스타그램 자동 확인 (스토리)', by='ig', media_id=s['id'])
            changed.append(k)
        continue
    want_reel = p['kind'] == 'reel'
    head = norm(p['head'])[:18]
    same_day = [x for x in plan if x['date'] == p['date'] and x['kind'] == p['kind']]
    best, score = None, 0
    for m in media:
        if m['id'] in used:
            continue
        if (m.get('media_product_type') == 'REELS') != want_reel:
            continue
        d = kst_date(m['timestamp'])
        if not (-2 <= days(d, p['date']) <= 7):
            continue
        cap = norm(m.get('caption'))
        sc = 0
        if head and cap.startswith(head):
            sc = 100
        elif all(norm(w) in cap for w in p['kw']):
            sc = 60
        elif d == p['date'] and len(same_day) == 1:
            sc = 30  # 그날 계획된 게시물이 하나뿐일 때
        if sc > score:
            best, score = m, sc
    if best:
        used.add(best['id'])
        if fill_only:
            pub[k].update(url=best.get('permalink', ''), media_id=best['id'])
        else:
            pub[k].update(done=True, date=kst_date(best['timestamp']), url=best.get('permalink', ''),
                          note=f'인스타그램 자동 확인 (일치도 {score})', by='ig', media_id=best['id'])
        changed.append(k)

if changed:
    st['updated'] = (datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=9)).strftime('%Y-%m-%d')
    json.dump(st, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('자동 표시:', changed or '없음')
open(os.environ.get('GITHUB_OUTPUT', '/dev/null'), 'a').write(f'changed={" ".join(changed)}\n')
