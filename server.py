import http.server
import json
import urllib.request
import urllib.error
import os
import sys
import time
import threading
import webbrowser

PORT = 8080
ROOT = os.path.dirname(os.path.abspath(__file__))

news_cache = None
news_cache_time = 0

MIME = {
    '.html': 'text/html; charset=utf-8',
    '.js':   'application/javascript',
    '.css':  'text/css',
    '.json': 'application/json',
    '.png':  'image/png',
    '.ico':  'image/x-icon',
}

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # silent

    def do_GET(self):
        path = self.path.split('?')[0].lstrip('/')

        if path == 'api/news':
            self.handle_news()
            return

        if path == '' or path == '/':
            path = 'youtube-multiview.html'

        file_path = os.path.join(ROOT, path)
        if os.path.isfile(file_path):
            ext = os.path.splitext(file_path)[1].lower()
            ctype = MIME.get(ext, 'application/octet-stream')
            with open(file_path, 'rb') as f:
                data = f.read()
            self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', len(data))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(404)
            self.end_headers()

    def handle_news(self):
        global news_cache, news_cache_time

        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()

        now = time.time()
        if news_cache and (now - news_cache_time) < 300:
            self.wfile.write(news_cache.encode('utf-8'))
            return

        try:
            today = time.strftime('%Y-%m-%d')
            payload = {
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 1500,
                "tools": [{"type": "web_search_20250305", "name": "web_search"}],
                "system": (
                    "You are a news analyst. Search for the latest urgent news about Iran-Israel tensions and Middle East war. "
                    "Return ONLY a JSON object, no other text: "
                    "{\"items\":[{\"text\":\"news text in Arabic\",\"source\":\"source name\",\"lang\":\"ar\"}]} "
                    "- Collect 10-14 breaking news items "
                    "- Translate all foreign news to Arabic "
                    "- Sources: Al Jazeera, Al Arabiya, Reuters, BBC, AP, CNN, Times of Israel "
                    "- Focus on: strikes, negotiations, military movements, official statements"
                ),
                "messages": [{
                    "role": "user",
                    "content": f"Search now for the latest breaking news on Iran-Israel tensions and Middle East war. Date: {today}"
                }]
            }

            body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            req = urllib.request.Request(
                'https://api.anthropic.com/v1/messages',
                data=body,
                headers={
                    'Content-Type': 'application/json',
                    'anthropic-version': '2023-06-01'
                },
                method='POST'
            )

            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read().decode('utf-8'))

            full_text = ''.join(
                block['text'] for block in result.get('content', [])
                if block.get('type') == 'text'
            )

            # Find JSON in response
            start = full_text.find('{')
            end = full_text.rfind('}') + 1
            if start == -1 or end == 0:
                raise ValueError('No JSON found')

            json_str = full_text[start:end]
            parsed = json.loads(json_str)

            if not parsed.get('items'):
                raise ValueError('Empty items')

            news_cache = json_str
            news_cache_time = now
            self.wfile.write(json_str.encode('utf-8'))
            print(f"[News] Loaded {len(parsed['items'])} items")

        except Exception as e:
            print(f"[News Error] {e}")
            fallback = json.dumps({
                "items": [
                    {"text": "\u062a\u0639\u0630\u0631 \u062a\u062d\u0645\u064a\u0644 \u0627\u0644\u0623\u062e\u0628\u0627\u0631 \u2014 \u0627\u0636\u063a\u0637 \u21bb \u0644\u0644\u0645\u062d\u0627\u0648\u0644\u0629 \u0645\u0631\u0629 \u0623\u062e\u0631\u0649", "source": "\u0627\u0644\u0646\u0638\u0627\u0645", "lang": "ar"}
                ]
            }, ensure_ascii=False)
            self.wfile.write(fallback.encode('utf-8'))

def open_browser():
    time.sleep(1.5)
    webbrowser.open(f'http://localhost:{PORT}/youtube-multiview.html')

if __name__ == '__main__':
    print(f"\n  Server running at http://localhost:{PORT}")
    print(f"  Opening browser...")
    print(f"  Do NOT close this window!\n")
    threading.Thread(target=open_browser, daemon=True).start()
    try:
        with http.server.ThreadingHTTPServer(('', PORT), Handler) as srv:
            srv.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
