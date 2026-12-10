import json,re,os,sys,html
OUT=sys.argv[1]; R=json.load(open(OUT+'/sonda.json'))
def txt(p):
    try: h=open(p,errors='replace').read()
    except: return ''
    h=re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',h,flags=re.S|re.I)
    return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',h)))
CL=re.compile(r'[^.;]{0,160}(scrap|robots?\b|spider|crawl|automatizad|automated|miner[ií]a de (datos|textos)|data mining|extracci[oó]n|extraction|reutilizaci[oó]n|base[s]? de datos|sui generis|fines comerciales|uso comercial|commercial (use|purpose)|comparador|price comparison|reproducci[oó]n)[^.;]{0,160}',re.I)
def robots(p):
    try: t=open(p,errors='replace').read()
    except: return {}
    if '<html' in t.lower()[:500]: return {'html':True}
    grupos={};ua=[];prev_rule=False;sm=0
    for l in t.splitlines():
        l=l.split('#')[0].strip()
        if ':' not in l: continue
        k,v=[x.strip() for x in l.split(':',1)];k=k.lower()
        if k=='user-agent':
            if prev_rule: ua=[]
            ua.append(v.lower());prev_rule=False
        elif k in('disallow','allow','crawl-delay'):
            prev_rule=True
            for u in ua: grupos.setdefault(u,[]).append((k,v))
        elif k=='sitemap': sm+=1
    g=grupos.get('*',[])
    ia=[u for u,rs in grupos.items() if any(k=='disallow' and v=='/' for k,v in rs) and u!='*']
    return {'todo_vetado':any(k=='disallow' and v=='/' for k,v in g),'n_disallow':sum(1 for k,v in g if k=='disallow' and v),
            'delay':next((v for k,v in g if k=='crawl-delay'),''),'sitemaps':sm,'bots_vetados':ia[:40],'n_bots_vetados':len(ia),
            'muestra':[v for k,v in g if k=='disallow' and v][:8]}
for r in R:
    b=f"{OUT}/raw/{r['dominio']}"
    r['rb']=robots(b+'/robots.txt') if r['robots'][0]=='200' else {}
    home=open(b+'/home.html',errors='replace').read() if os.path.exists(b+'/home.html') else ''
    r['plataforma']=next((n for n,p in [('Shopify','cdn.shopify'),('PrestaShop','prestashop'),('Magento','Magento_|mage/cookies|/static/version'),('WooCommerce','woocommerce'),('Salesforce CC','demandware'),('VTEX','vtex')] if re.search(p,home,re.I)),'')
    r['afil']=sorted({n for n,p in [('Awin','awin1\\.com|dwin1\\.com'),('Tradedoubler','tradedoubler'),('TradeTracker','tradetracker'),('Webgains','webgains'),('programa propio','afiliad|affiliate')] if re.search(p,home,re.I)})
    r['cl']=[]
    for i,(c,u) in enumerate(r['legal']):
        if c!='200': continue
        t=txt(f'{b}/legal{i}.html'); r.setdefault('legal_len',[]).append(len(t))
        seen=set()
        for m in CL.finditer(t):
            k=m.group(1).lower()
            if k in seen: continue
            seen.add(k); r['cl'].append((u,k,m.group(0).strip()[:330]))
json.dump(R,open(OUT+'/analisis.json','w'),ensure_ascii=False,indent=1)
for r in R:
    rb=r['rb']; print(r['id'],r['dominio'],r['home'][0],'|',rb.get('todo_vetado'),rb.get('n_disallow'),rb.get('delay'),rb.get('sitemaps'),rb.get('n_bots_vetados'),'|',r['plataforma'],r['afil'],'|',sorted({c[1] for c in r['cl']}))
