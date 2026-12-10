# 이슈 폼(.github/ISSUE_TEMPLATE/status.yml) 내용을 읽어 dec/status.json을 바꿉니다.
import json, os, re, sys, datetime

body = os.environ.get('ISSUE_BODY', '')
fields = {}
for m in re.finditer(r'^### (.+?)\s*\n+(.*?)(?=\n### |\Z)', body, flags=re.S | re.M):
    v = m.group(2).strip()
    fields[m.group(1).strip()] = '' if v == '_No response_' else v

code = fields.get('코드', '')
act = fields.get('처리', '완료')
date = fields.get('날짜 (YYYY-MM-DD)', '')
url = fields.get('게시물 주소 (선택)', '')
note = fields.get('메모 (선택)', '')
kst = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=9)
if not date:
    date = kst.strftime('%Y-%m-%d')
if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', date):
    sys.exit(f'날짜 형식이 틀렸습니다: {date}')
if url and not url.startswith('https://'):
    sys.exit(f'게시물 주소는 https:// 로 시작해야 합니다: {url}')

path = 'dec/status.json'
st = json.load(open(path, encoding='utf-8'))
sec = 'confirmed' if re.fullmatch(r'R\d{2}', code) else 'published'
if code not in st[sec]:
    sys.exit(f'알 수 없는 코드: {code}')
done = not act.startswith('되돌리기')
item = st[sec][code]
item['done'] = done
item['date'] = date if done else ''
if sec == 'published':
    item['url'] = url if done else ''
item['note'] = note if done else ''
item['by'] = 'issue'
st['updated'] = kst.strftime('%Y-%m-%d')
json.dump(st, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.environ.get('GITHUB_OUTPUT', '/dev/null'), 'a').write(f'summary={code} → {"완료 " + date if done else "미완료"}\n')
print(code, done, date)
