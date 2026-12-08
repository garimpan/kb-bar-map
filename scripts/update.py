"""KB국민카드 가맹점 조회에서 서울 25개 구의 주점 분류 가맹점을 모아 data.json을 갱신합니다."""
import json, re, sys, time, http.cookiejar, urllib.request, urllib.parse, datetime, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = 'https://m.kbcard.com/BON/DVIEW/MBAM0002'
API = 'https://m.kbcard.com/BON/API/MBAM0002?isAjax=Y&isNoFrame=Y&responseContentType=json&ajaxStep=searchList'
GUS = ['강남구','강동구','강북구','강서구','관악구','광진구','구로구','금천구','노원구','도봉구','동대문구','동작구','마포구','서대문구','서초구','성동구','성북구','송파구','양천구','영등포구','용산구','은평구','종로구','중구','중랑구']
KWS = ['호프','주점','포차','이자카야','맥주','비어','술집','선술집','실내포차','치킨','통닭','와인','칵테일','하이볼','사케','막걸리','전집','꼬치','야키토리','노가리','오뎅','포장마차','요리주점','PUB','BAR','라운지','한잔','역전할머니','투다리','와라와라','생활맥주','깐부','노래','가요','단란','클럽','나이트']
UA = 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'

def norm(s):
    s = re.sub(r'(?<=[가-힣]{2})제(?=\d)', '', s)
    s = re.sub(r'[0-9·.,]', '', s)
    s = re.sub(r'동$', '', s); s = re.sub(r'가$', '', s); s = re.sub(r'동$', '', s); s = re.sub(r'본$', '', s)
    return s

def main():
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    op.addheaders = [('User-Agent', UA)]
    t0 = time.time(); op.open(PAGE, timeout=20).read(); print('page ok', round(time.time()-t0, 1), 's', flush=True)
    rows, fails, n = {}, 0, 0
    for gu in GUS:
        print(gu, 'rows', len(rows), 'fails', fails, round(time.time()-t0), 's', flush=True)
        if n >= 6 and fails == n: sys.exit('중단: KB 조회가 계속 실패합니다(접속 차단 가능성)')
        for kw in KWS:
            n += 1
            body = urllib.parse.urlencode({'한글시도명':'서울','한글시군구명':gu,'가맹점명':kw,'가맹점번호':'','사업자등록번호':''}).encode()
            for t in range(3):
                try:
                    req = urllib.request.Request(API, data=body, headers={'Content-Type':'application/x-www-form-urlencoded;charset=UTF-8','Accept':'application/json, text/javascript, */*; q=0.01','X-Requested-With':'XMLHttpRequest','Referer':PAGE})
                    j = json.loads(op.open(req, timeout=15).read().decode('utf-8'))
                    for x in j.get('resultList') or []:
                        no = str(int(x['가맹점번호'])).zfill(9)
                        rows.setdefault(no, [x['한글시군구명'], x['한글읍면동명'] or '', x['가맹점명'], no, x['가맹점업종명'] or ''])
                    break
                except Exception as e:
                    if t == 2: fails += 1; print('fail', gu, kw, repr(e), flush=True)
                    time.sleep(3)
            time.sleep(0.4)
    bars = sorted([r for r in rows.values() if '주점' in r[4] and r[0] in GUS], key=lambda r: (r[0], r[1], r[2]))
    print('queried', len(rows), 'bars', len(bars), 'fails', fails)
    path = os.path.join(ROOT, 'data.json')
    prev = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {'bars': []}
    if fails > 50 or len(bars) < 0.7 * len(prev['bars']):
        sys.exit(f'중단: 결과가 비정상입니다 (bars {len(bars)}, 이전 {len(prev["bars"])}, 실패 {fails})')
    D = json.load(open(os.path.join(ROOT, 'dongs.json'), encoding='utf-8'))
    cent, approx = {}, []
    for r in bars:
        k = f'{r[0]}|{r[1]}'
        if k in cent: continue
        c = D['ov'].get(k) or D['stem'].get(f'{r[0]}|{norm(r[1])}') or D['adm'].get(k)
        if not c: c = D['gucent'][r[0]]; approx.append(k)
        cent[k] = c
    kst = datetime.datetime.utcnow() + datetime.timedelta(hours=9)
    out = {'updated': kst.strftime('%Y-%m-%d'), 'bars': bars, 'cent': cent, 'gucent': D['gucent'], 'approx': approx}
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('approx', approx)

if __name__ == '__main__':
    main()
