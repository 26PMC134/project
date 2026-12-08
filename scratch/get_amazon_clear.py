import urllib.request, re, ssl, os
from PIL import Image

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

# Let's search Bing images with query: "site:amazon.com/dp/ iphone 15 pro max clear case magsafe"
q = 'site:amazon.com "iphone 15 pro max" "clear case" "magsafe" "shockproof"'
url = f'https://www.bing.com/images/search?q={urllib.parse.quote(q)}&FORM=HDRSC2'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0'})
html = urllib.request.urlopen(req, context=ctx).read().decode('utf-8', errors='ignore')
murls = re.findall(r'murl&quot;:&quot;(https://m\.media-amazon\.com/images/I/[^&]+)&quot;', html)

print("Found Amazon media URLs:", len(murls))
out_dir = r'e:\project\scratch\candidates'
for idx, u in enumerate(murls[:6]):
    fn = os.path.join(out_dir, f'amazon_clear_{idx}.jpg')
    try:
        r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(r, context=ctx, timeout=8) as resp:
            open(fn, 'wb').write(resp.read())
        im = Image.open(fn)
        print(f"Downloaded amazon_clear_{idx}: {im.size} from {u}")
    except Exception as e:
        print("Err:", e)
