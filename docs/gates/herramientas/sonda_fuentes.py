"""Sonda de solo lectura: portada, robots.txt y página legal de cada dominio candidato."""
import csv,sys,os,re,json,subprocess,concurrent.futures as cf,html
from urllib.parse import urljoin,urlparse
CSV,OUT=sys.argv[1],sys.argv[2]
UA='bodegas-espana-gate000A/1.0 (+https://github.com/pedri77/bodegas-espana; auditoria de solo lectura)'
def get(url,dest):
    r=subprocess.run(['curl','-sS','-L','--max-time','25','--max-redirs','5','-A',UA,'-H','Accept-Language: es','-o',dest,'-w','%{http_code} %{url_effective}',url],capture_output=True,text=True)
    p=r.stdout.split(' ',1)
    return (p[0] if p and p[0] else '000', p[1] if len(p)>1 else '', r.stderr.strip()[:120])
LEGAL=re.compile(r'(condiciones|aviso[-_ ]?legal|terminos|términos|terms|legal|conditions|cgv|cgu)',re.I)
def uno(row):
    d=row['candidate_domain']; base=f'{OUT}/raw/{d}'; os.makedirs(base,exist_ok=True); res={'id':row['source_id'],'dominio':d}
    c,u,e=get(f'https://{d}/',base+'/home.html')
    if c=='000': c,u,e=get(f'https://www.{d}/',base+'/home.html')
    res['home']=(c,u,e)
    host=urlparse(u).netloc or d
    res['robots']=get(f'https://{host}/robots.txt',base+'/robots.txt')[:2]
    leg=[]
    try:
        h=open(base+'/home.html',errors='replace').read()
        for m in re.finditer(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>',h,re.S|re.I):
            href,txt=html.unescape(m.group(1)),re.sub(r'<[^>]+>',' ',m.group(2))
            if LEGAL.search(href) or LEGAL.search(txt):
                full=urljoin(u,href)
                if full.startswith('http') and full not in leg and not full.lower().endswith('.pdf'): leg.append(full)
    except Exception as ex: res['err']=str(ex)
    pri=sorted(leg,key=lambda x:(0 if re.search(r'condiciones|terms|terminos|conditions',x,re.I) else 1,len(x)))[:2]
    res['legal']=[]
    for i,l in enumerate(pri):
        c2,u2,_=get(l,f'{base}/legal{i}.html'); res['legal'].append((c2,u2))
    return res
rows=list(csv.DictReader(open(CSV,encoding='utf-8-sig')))
with cf.ThreadPoolExecutor(8) as ex: R=list(ex.map(uno,rows))
json.dump(R,open(OUT+'/sonda.json','w'),ensure_ascii=False,indent=1)
for r in R: print(r['id'],r['dominio'],r['home'][0],r['robots'][0],[x[0] for x in r['legal']])
