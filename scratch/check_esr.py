import urllib.request
import re
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

url = 'https://www.esrgear.com/categories/protective-cases/iphone-cases/'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'})
try:
    html = urllib.request.urlopen(req, context=ctx, timeout=8).read().decode('utf-8', errors='ignore')
    imgs = re.findall(r'(https://[^\s"\'<>]+\.(?:jpg|png|webp))', html)
    print('ESR images:', len(imgs))
    for i in set(imgs):
        if 'product' in i.lower() or 'case' in i.lower():
            print(' ', i)
except Exception as e:
    print('ESR err:', e)
