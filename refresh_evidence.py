"""Read explicitly dated SOXX/SMH observations, never infer missing flows."""
import json,re,math,os
from pathlib import Path
from datetime import datetime
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from urllib.parse import urljoin,urlsplit
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parent
FILE=ROOT/'data/curated.json'
INDEX='https://www.etf.com/sections/daily-etf-flows'
TICKERS={'SMH','SOXX'}
UA='SemiconductorCapitalMonitor/3.0 (public research-data request)'
MONTHS=r'January|February|March|April|May|June|July|August|September|October|November|December'
DATERX=re.compile(r'\b(?:fund\s+flows|daily\s+flows|flows)\s+for\s+(?:(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day\s*,?\s*)?(('+MONTHS+r')\s+\d{1,2}(?:st|nd|rd|th)?\s*,?\s*20\d{2})\b',re.I)
def html(url):
 req=Request(url,headers={'User-Agent':UA,'Accept':'text/html'})
 with urlopen(req,timeout=10) as r:
  return r.read(6_000_000).decode('utf-8','replace')
def number(x):
 x=x.strip().replace(',','').replace('$','').replace('−','-').strip()
 if x.startswith('(') and x.endswith(')'):x='-'+x[1:-1]
 try:
  n=float(x)
  return n if math.isfinite(n) else None
 except ValueError:return None

def extract_html(raw,url):
 soup=BeautifulSoup(raw,'html.parser')
 # Restrict date to the article intro: publication timestamps and related links are not flow dates.
 content=soup.find('article') or soup.find('main') or soup
 matches=[]
 for node in content.find_all(['p','h1','h2'],limit=25):
  for m in DATERX.finditer(node.get_text(' ',strip=True)):
   s=re.sub(r'(?<=\d)(?:st|nd|rd|th)\b','',m.group(1),flags=re.I).replace(',',' ')
   try:matches.append(datetime.strptime(' '.join(s.split()),'%B %d %Y').date().isoformat())
   except ValueError:pass
 if len(set(matches))!=1:return []
 date=matches[0]
 found={}
 for table in content.find_all('table'):
  expanded=None
  for tr in table.find_all('tr'):
   cells=tr.find_all(['td','th'],recursive=False)
   if not cells:continue
   vals=[c.get_text(' ',strip=True) for c in cells]
   headers=[v.lower().strip() for v in vals]
   flowidx=next((i for i,h in enumerate(headers) if re.search(r'\bnet\s+flows?\b',h) and re.search(r'\b(?:mm|million[s]?|mn)\b',h)),None)
   tickeridx=next((i for i,h in enumerate(headers) if h in ('ticker','symbol')),None)
   if flowidx is not None and tickeridx is not None:
    expanded=(tickeridx,flowidx)
    continue
   if expanded is None or max(expanded)>=len(vals):continue
   ticker=vals[expanded[0]].strip().upper()
   if ticker not in TICKERS:continue
   value=number(vals[expanded[1]])
   if value is not None:
    found.setdefault(ticker,set()).add(value)
 return [dict(date=date,ticker=t,usd_m=next(iter(vals)),source=url,quality='ETF.com dated daily net flow (USD millions); partial coverage') for t,vals in found.items() if len(vals)==1]

def article_links(raw,url):
 for a in BeautifulSoup(raw,'html.parser').select('a[href]'):
  u=urlsplit(urljoin(url,a['href']));p=u.path.rstrip('/')
  if u.scheme=='https' and u.hostname in ('www.etf.com','etf.com') and p.startswith('/sections/daily-etf-flows/') and p.split('/')[-1] not in ('archive','page'):
   yield 'https://www.etf.com'+p

def main():
 data=json.loads(FILE.read_text());existing={(x['date'],x['ticker']):x for x in data.get('flows',[])}
 try:links=list(dict.fromkeys(article_links(html(INDEX),INDEX)))
 except (OSError,ValueError) as exc:
  print('ETF.com unavailable; retained previous observations:',str(exc)[:120]);return
 for url in links[:20]:
  try:
   for row in extract_html(html(url),url):existing[(row['date'],row['ticker'])]=row
  except HTTPError as exc:
   print('Source unavailable',exc.code,url)
   if exc.code in (403,429):break
  except (OSError,ValueError) as exc:print('Source unavailable',url,str(exc)[:90])
 data['flows']=sorted(existing.values(),key=lambda x:(x['date'],x['ticker']),reverse=True)
 FILE.write_text(json.dumps(data,indent=2)+'\n')
 print('ETF flow observations',len(data['flows']))
if __name__=='__main__':main()
