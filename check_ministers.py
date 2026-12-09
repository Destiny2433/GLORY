import re, os, sys
sys.path.insert(0, '.')
from main import app

static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static')

def check_route(client, path):
    r = client.get(path)
    html = r.data.decode('utf-8', errors='replace')
    srcs = re.findall(r'src=["\'](/static/[^"\']+)["\']', html)
    missing = []
    for s in srcs:
        rel = s.replace('/static/', '')
        fp = os.path.join(static_dir, rel.replace('%20', ' '))
        if not os.path.exists(fp):
            missing.append(rel)
    print('%-30s | status: %d | imgs: %2d | missing: %s' % (path, r.status_code, len(srcs), missing if missing else '[]'))

routes = ['/frank.html', '/kaywonder.html', '/akinyemi.html', '/babatunde.html', '/pelumi.html']
with app.test_client() as c:
    for rt in routes:
        check_route(c, rt)
print('Done.')
