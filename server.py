from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import feedparser
import os
import requests as req_lib

app = Flask(__name__, static_folder='.')
CORS(app)

@app.route('/')
def index():
    return send_from_directory('.', 'app.html')

SOURCES = [
    {'url': 'https://vnexpress.net/rss/games.rss',                'name': 'VnExpress Game',     'lang': 'vi'},
    {'url': 'https://gamek.vn/rss',                               'name': 'GameK',              'lang': 'vi'},
    {'url': 'https://feeds.ign.com/ign/all',                      'name': 'IGN',                'lang': 'en'},
    {'url': 'https://www.pcgamer.com/rss/',                       'name': 'PC Gamer',           'lang': 'en'},
    {'url': 'https://www.gamespot.com/feeds/mashup/',             'name': 'GameSpot',           'lang': 'en'},
    {'url': 'https://www.polygon.com/rss/index.xml',              'name': 'Polygon',            'lang': 'en'},
    {'url': 'https://kotaku.com/rss',                             'name': 'Kotaku',             'lang': 'en'},
    {'url': 'https://www.gamesradar.com/feeds/articletype/news/', 'name': 'GamesRadar',         'lang': 'en'},
]

def parse_source(src):
    try:
        feed = feedparser.parse(src['url'], agent='Mozilla/5.0')
        items = []
        for e in feed.entries[:8]:
            thumb = ''
            if hasattr(e, 'media_thumbnail') and e.media_thumbnail:
                thumb = e.media_thumbnail[0].get('url', '')
            elif hasattr(e, 'enclosures') and e.enclosures:
                thumb = e.enclosures[0].get('href', '')
            items.append({
                'title':       e.get('title', ''),
                'link':        e.get('link', ''),
                'description': e.get('summary', '')[:400],
                'pubDate':     e.get('published', ''),
                'thumbnail':   thumb,
                'source':      src['name'],
                'lang':        src.get('lang', 'en'),
            })
        return items
    except Exception as ex:
        print(f"Lỗi {src['name']}: {ex}")
        return []

@app.route('/news')
def get_news():
    import concurrent.futures
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futures = {ex.submit(parse_source, src): src for src in SOURCES}
        for future in concurrent.futures.as_completed(futures, timeout=30):
            try:
                results.extend(future.result())
            except Exception as e:
                print(f"Lỗi: {e}")
    seen, unique = set(), []
    for item in results:
        key = item['title'][:40].lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return jsonify({'items': unique[:40], 'total': len(unique)})

@app.route('/proxy/anthropic', methods=['POST'])
def proxy_anthropic():
    key = os.environ.get('ANTHROPIC_KEY', '')
    r = req_lib.post('https://api.anthropic.com/v1/messages',
        headers={'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'},
        json=request.get_json(), timeout=60)
    return jsonify(r.json()), r.status_code

@app.route('/ping')
def ping():
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    app.run(host='0.0.0.0', port=port, debug=False)
