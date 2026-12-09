import re
import os
import urllib.parse
from main import app

client = app.test_client()

routes = ['/', '/about', '/events', '/gallery_page', '/support', '/volunteer', '/contact', '/notifications']
for r in routes:
    resp = client.get(r)
    html = resp.data.decode('utf-8')
    imgs = re.findall(r'<img[^>]+src=[\'"]([^\'"]+)[\'"]', html)
    missing_imgs = []
    for img in imgs:
        if img.startswith('/static/'):
            local_path = urllib.parse.unquote(img[1:].replace('/', os.sep))
            if not os.path.exists(local_path):
                missing_imgs.append(img)
    # Check for video poster / src
    videos = re.findall(r'<(?:video|source)[^>]+(?:src|poster)=[\'"]([^\'"]+)[\'"]', html)
    missing_vids = []
    for vid in videos:
        if vid.startswith('/static/'):
            local_path = urllib.parse.unquote(vid[1:].replace('/', os.sep))
            if not os.path.exists(local_path):
                missing_vids.append(vid)

    print(f"{r:18s} | imgs: {len(imgs):2d} (missing: {missing_imgs}) | vids missing: {missing_vids}")
