"""Generate static documentation from a real seeded local API response."""
from pathlib import Path
import json, html, tempfile
from fastapi.testclient import TestClient
from app import create_app
from seed import seed
ROOT=Path(__file__).resolve().parent

def build():
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'example.sqlite';seed(path)
        with TestClient(create_app(path)) as c:
            summary=c.get('/summary').json(); page=c.get('/visits?limit=2').json()
    esc=lambda o:html.escape(json.dumps(o,indent=2))
    endpoints=[('GET','/health','Database connectivity check'),('GET','/visits','Filter by facility, status, service, date; paginate'),('POST','/visits','Create a synthetic visit'),('GET','/visits/{id}','Retrieve a visit'),('PATCH','/visits/{id}','Update permitted fields'),('DELETE','/visits/{id}','Delete a visit'),('GET','/summary','Outcome counts and no-show rate')]
    rows=''.join(f'<tr><td><code>{m}</code></td><td><code>{p}</code></td><td>{html.escape(t)}</td></tr>' for m,p,t in endpoints)
    doc=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Healthcare Data API</title><style>body{{margin:0;background:#f3f6fa;color:#183548;font:16px system-ui}}main{{max-width:1050px;margin:auto;padding:28px 18px}}section{{background:white;border:1px solid #d9e3ea;border-radius:12px;padding:22px;margin:20px 0}}h1{{font-size:clamp(28px,5vw,44px)}}small{{color:#486477}}.metrics{{display:flex;flex-wrap:wrap;gap:28px}}.metrics b{{display:block;font-size:30px;color:#176d62}}table{{border-collapse:collapse;width:100%}}th,td{{padding:10px;border-bottom:1px solid #d9e3ea;text-align:left}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#edf2f6;padding:16px;border-radius:8px}}.scroll{{overflow:auto}}a{{color:#176d62}}</style></head><body><main><small>BACKEND ENGINEERING · REST API · SQLITE</small><h1>Healthcare Data API</h1><p>Validated endpoints and reproducible synthetic visit records.</p><section><strong>Static documentation, not a hosted API.</strong><p>The examples below were generated from the local FastAPI application. No live requests or personal data are collected by this site. Run the backend locally to use Swagger UI at <code>http://127.0.0.1:8000/docs</code>.</p></section><section class="metrics"><div><b>{summary['total']}</b> synthetic visits</div><div><b>7</b> endpoints</div><div><b>{summary['by_status']['Completed']}</b> completed</div><div><b>{summary['no_show_rate']:.1%}</b> no-show rate</div></section><section><h2>Architecture</h2><p>Client → FastAPI / Pydantic validation → parameterized SQLite queries → JSON response.</p><h2>Endpoint catalogue</h2><div class="scroll"><table><tr><th>Method</th><th>Path</th><th>Purpose</th></tr>{rows}</table></div></section><section><h2>Example: GET /visits?limit=2</h2><pre>{esc(page)}</pre><h2>Example: GET /summary</h2><pre>{esc(summary)}</pre><p>No-show rate excludes cancelled and scheduled records. Empty denominator returns null.</p></section><section><h2>Run locally</h2><pre>python -m pip install -r requirements-dev.txt\npython seed.py\nuvicorn app:app --host 127.0.0.1 --port 8000</pre><p>Educational only. No authentication or access control. Never enter actual healthcare data or deploy this prototype publicly as a writable service.</p><p><a href="https://github.com/olajidehammed/healthcare-data-api">Source repository</a></p></section></main></body></html>'''
    (ROOT/'docs/index.html').write_text(doc,encoding='utf-8');print(summary)
if __name__=='__main__':build()
