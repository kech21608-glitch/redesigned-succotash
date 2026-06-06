# api/match.py - Vercel Serverless Function

import re
import json
import requests
from bs4 import BeautifulSoup
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

def clean_team_name(name):
    name = re.sub(r'https?://\S+', '', name)
    name = re.sub(r'[a-zA-Z0-9\-_\.]+\.(com|net|org|ly|ma|tn)', '', name)
    name = re.sub(r'/ar/match/\d+/', '', name)
    return name.strip()

def extract_match_info(url):
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(response.text, 'html.parser')
        page_text = soup.get_text()
        
        info = {}
        
        # أسماء الفرق من الرابط
        vs_match = re.search(r'/([^/]+)-vs-([^/]+)', url, re.I)
        if vs_match:
            info["team1"] = vs_match.group(1).replace('-', ' ').strip()
            info["team2"] = vs_match.group(2).replace('-', ' ').strip()
        else:
            info["team1"] = "الفريق الأول"
            info["team2"] = "الفريق الثاني"
        
        # الوقت
        time_match = re.search(r'وقت المباراة\s+([0-9:]+)\s*([صم])', page_text)
        if time_match:
            info["time"] = f"{time_match.group(1)} {time_match.group(2)}اءً"
        else:
            info["time"] = "وقت غير محدد"
        
        # التاريخ
        date_match = re.search(r'تاريخ المباراة\s+([^\n]+)', page_text)
        if date_match:
            info["date"] = date_match.group(1).strip()
        else:
            info["date"] = "تاريخ غير محدد"
        
        # الملعب
        stadium_match = re.search(r'ملعب\s+المباراة\s+([^\n]+)', page_text)
        if stadium_match:
            info["stadium"] = stadium_match.group(1).strip()
        else:
            info["stadium"] = "ملعب غير محدد"
        
        # القناة
        channel_match = re.search(r'القناة\s+([^\n]+)', page_text)
        if channel_match:
            info["channel"] = channel_match.group(1).strip()
        else:
            info["channel"] = "قناة غير محددة"
        
        # تنظيف الأسماء
        info["team1"] = clean_team_name(info["team1"])
        info["team2"] = clean_team_name(info["team2"])
        
        return info
    except Exception as e:
        raise Exception(f"خطأ: {str(e)}")

def fix_url(raw_url):
    raw_url = raw_url.strip()
    if not raw_url.startswith('http'):
        raw_url = 'https://' + raw_url
    if 'ysscores.com' not in raw_url:
        raw_url = raw_url.replace('//', '')
        if re.match(r'^\d+', raw_url):
            raw_url = f'https://www.ysscores.com/ar/match/{raw_url}'
    return raw_url

class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        # استخراج الرابط من ?url=...
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        match_url = params.get('url', [None])[0]
        
        if not match_url:
            result = {
                "success": False,
                "error": "الرجاء إدخال رابط المباراة",
                "example": "https://your-api.vercel.app/api/match?url=https://www.ysscores.com/ar/match/78601366/Asswehly-SC-vs-Al-Nasr-SC"
            }
        else:
            try:
                url = fix_url(match_url)
                info = extract_match_info(url)
                result = {
                    "success": True,
                    "data": info,
                    "source_url": url
                }
            except Exception as e:
                result = {
                    "success": False,
                    "error": str(e)
                }
        
        self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        
        try:
            data = json.loads(body)
            match_url = data.get('url')
        except:
            match_url = None
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        if not match_url:
            result = {"success": False, "error": "الرجاء إدخال رابط المباراة"}
        else:
            try:
                url = fix_url(match_url)
                info = extract_match_info(url)
                result = {"success": True, "data": info, "source_url": url}
            except Exception as e:
                result = {"success": False, "error": str(e)}
        
        self.wfile.write(json.dumps(result, ensure_ascii=False).encode('utf-8'))