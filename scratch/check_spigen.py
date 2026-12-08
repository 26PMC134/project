import urllib.request
import re
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

url = 'https://www.spigen.com/collections/iphone-16-pro-max'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'})
try:
    html = urllib.request.urlopen(req, context=ctx, timeout=8).read().decode('utf-8', errors='ignore')
    imgs = re.findall(r'(//cdn\.shopify\.com/s/files/[^\s"\'<>]+\.(?:jpg|png|webp))', html)
    print('Spigen images:', len(imgs))
    for i in list(set(imgs))[:15]:
        print('  https:' + i)
except Exception as e:
    print('Spigen err:', e)
