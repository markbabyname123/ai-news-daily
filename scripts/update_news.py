#!/usr/bin/env python3
"""Collect recent AI news from RSS feeds; optionally summarize with Gemini.
Only publishes items with source URLs and dates. Always links to the original publisher.
"""
import os, json, re, hashlib, html
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data'/'news.json'
FEEDS=[
 ("MIT Technology Review AI","https://www.technologyreview.com/topic/artificial-intelligence/feed/","Research"),
 ("Google AI Blog","https://blog.research.google/feeds/posts/default?alt=rss","Google"),
 ("OpenAI News","https://openai.com/news/rss.xml","OpenAI"),
 ("Anthropic News","https://www.anthropic.com/news/rss.xml","Anthropic"),
 ("The Verge AI","https://www.theverge.com/rss/ai-artificial-intelligence/index.xml","Business"),
 ("TechCrunch AI","https://techcrunch.com/category/artificial-intelligence/feed/","Startups"),
 ("Hugging Face Blog","https://huggingface.co/blog/feed.xml","Tools"),
 (" arXiv AI","https://export.arxiv.org/rss/cs.AI","Research"),
]
def clean(s):
    s=html.unescape(re.sub(r'<[^>]+>',' ',s or ''))
    return re.sub(r'\s+',' ',s).strip()
def tag_text(node,*names):
    for n in names:
        x=node.find(n)
        if x is not None and x.text:return x.text.strip()
    return ''
def parse_date(s):
    if not s:return None
    try:
        d=parsedate_to_datetime(s)
        if d.tzinfo is None:d=d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc)
    except Exception:
        try:return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(timezone.utc)
        except Exception:return None
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'AINewsDailyBot/1.0 (+public news aggregation; contact site owner)'})
    with urllib.request.urlopen(req,timeout=25) as r:return r.read()
def gemini_summary(title,desc,source):
    key=os.getenv('GEMINI_API_KEY')
    if not key:return ''
    try:
        import urllib.request
        prompt=("Write a neutral, factual 2-sentence summary of this AI news item using ONLY the supplied text. "
                "Do not add facts or imply independent verification. If details are insufficient, say what the source reports. "
                f"\nTitle: {title}\nSource: {source}\nText: {desc[:3500]}")
        body=json.dumps({"contents":[{"parts":[{"text":prompt}]}]}).encode()
        req=urllib.request.Request(
          "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key="+key,
          data=body,headers={'Content-Type':'application/json'},method='POST')
        with urllib.request.urlopen(req,timeout=30) as r: data=json.loads(r.read())
        return clean(data['candidates'][0]['content']['parts'][0]['text'])
    except Exception as e:
        print('Gemini summary unavailable:',e)
        return ''
def main():
    articles=[];seen=set()
    for source,feed,default_cat in FEEDS:
        try:
            root=ET.fromstring(fetch(feed))
            for item in root.findall('.//item'):
                title=clean(tag_text(item,'title'))
                url=tag_text(item,'link')
                desc=clean(tag_text(item,'description','{http://purl.org/rss/1.0/modules/content/}encoded'))
                date=parse_date(tag_text(item,'pubDate','{http://purl.org/dc/elements/1.1/}date'))
                if not title or not url or not url.startswith('http'):continue
                if date and (datetime.now(timezone.utc)-date).days>10:continue
                key=hashlib.sha256(url.encode()).hexdigest()
                if key in seen:continue
                seen.add(key)
                category=default_cat
                text=(title+' '+desc).lower()
                if 'chatgpt' in text:category='ChatGPT'
                elif 'openai' in text:category='OpenAI'
                elif 'funding' in text or 'raised' in text or 'acquisition' in text:category='Startups'
                elif 'policy' in text or 'regulation' in text or 'law' in text:category='Policy'
                summary=gemini_summary(title,desc,source) or (desc[:280].rsplit(' ',1)[0]+'…' if len(desc)>280 else desc)
                if not summary:summary='Open the original source for the full announcement, reporting and context.'
                articles.append({"id":key[:12],"title":title,"summary":summary,"url":url,
                  "source":source,"category":category,
                  "published_at":date.isoformat() if date else None,
                  "date_label":date.strftime('%b %d, %Y') if date else 'Recently'})
        except Exception as e:print(f'Feed failed: {source}: {e}')
    articles.sort(key=lambda x:x.get('published_at') or '',reverse=True)
    articles=articles[:90]
    OUT.parent.mkdir(parents=True,exist_ok=True)
    payload={"updated_at":datetime.now(timezone.utc).isoformat(),"articles":articles}
    OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Wrote {len(articles)} articles to {OUT}')
    try:
        from build_archives import main as build_archives
        build_archives()
    except Exception as e:
        print('Archive build skipped:', e)
if __name__=='__main__':main()
