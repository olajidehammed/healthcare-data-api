"""Local educational REST API for fictional healthcare encounters."""
import os
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from datetime import date
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

Service = Literal['General', 'Nutrition', 'Follow-up']
Status = Literal['Scheduled', 'Completed', 'Cancelled', 'No-show']
Facility = Literal['Clinic A', 'Clinic B', 'Clinic C']

class VisitIn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    patient_code: str = Field(pattern=r'^SYN-[0-9]{4}$')
    facility: Facility
    service: Service
    visit_date: date
    status: Status = 'Scheduled'

class VisitPatch(BaseModel):
    model_config = ConfigDict(extra='forbid')
    facility: Facility | None = None
    service: Service | None = None
    visit_date: date | None = None
    status: Status | None = None

    @model_validator(mode='after')
    def nonempty_nonnull(self):
        if not self.model_fields_set or any(getattr(self, k) is None for k in self.model_fields_set):
            raise ValueError('Provide at least one non-null field')
        return self

class Visit(VisitIn):
    id: int

class VisitPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[Visit]

SCHEMA = '''CREATE TABLE IF NOT EXISTS visits (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 patient_code TEXT NOT NULL CHECK(length(patient_code)=8 AND patient_code GLOB 'SYN-[0-9][0-9][0-9][0-9]'),
 facility TEXT NOT NULL CHECK(facility IN ('Clinic A','Clinic B','Clinic C')),
 service TEXT NOT NULL CHECK(service IN ('General','Nutrition','Follow-up')),
 visit_date TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('Scheduled','Completed','Cancelled','No-show'))
);
CREATE INDEX IF NOT EXISTS ix_visits_facility_status ON visits(facility,status);
CREATE INDEX IF NOT EXISTS ix_visits_date ON visits(visit_date);'''

@contextmanager
def connect(path):
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def init_db(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as conn:
        conn.executescript(SCHEMA)

def require_visit(conn, visit_id):
    row = conn.execute('SELECT * FROM visits WHERE id=?', (visit_id,)).fetchone()
    if row is None:
        raise HTTPException(404, 'Visit not found')
    return dict(row)

def create_app(db_path=None):
    path = str(db_path or os.getenv('API_DB', 'data/visits.sqlite'))

    @asynccontextmanager
    async def lifespan(app):
        init_db(path)
        yield

    api = FastAPI(title='Healthcare Data API', version='1.0.0',
                  description='Local learning API. Synthetic encounters only; no real patient data. No authentication.', lifespan=lifespan)

    @api.get('/health')
    def health():
        with connect(path) as conn:
            conn.execute('SELECT 1').fetchone()
        return {'status': 'ok', 'mode': 'synthetic-demo'}

    @api.get('/visits', response_model=VisitPage)
    def list_visits(facility: Facility | None = None, status: Status | None = None,
                    service: Service | None = None, start: date | None = None,
                    end: date | None = None, limit: int = Query(20, ge=1, le=100),
                    offset: int = Query(0, ge=0)):
        if start and end and start > end:
            raise HTTPException(422, 'start must not follow end')
        filters, params = [], []
        for column, value in [('facility', facility), ('status', status), ('service', service)]:
            if value is not None:
                filters.append(f'{column}=?'); params.append(value)
        if start:
            filters.append('visit_date>=?'); params.append(start.isoformat())
        if end:
            filters.append('visit_date<=?'); params.append(end.isoformat())
        where = ' WHERE ' + ' AND '.join(filters) if filters else ''
        with connect(path) as conn:
            conn.execute('BEGIN')  # consistent count and page snapshot
            total = conn.execute('SELECT COUNT(*) FROM visits'+where, params).fetchone()[0]
            items = conn.execute('SELECT * FROM visits'+where+' ORDER BY id LIMIT ? OFFSET ?', [*params,limit,offset]).fetchall()
        return dict(total=total, limit=limit, offset=offset, items=[dict(x) for x in items])

    @api.post('/visits', response_model=Visit, status_code=201)
    def add_visit(body: VisitIn, response: Response):
        values = body.model_dump(mode='json')
        with connect(path) as conn:
            cur = conn.execute('INSERT INTO visits(patient_code,facility,service,visit_date,status) VALUES(?,?,?,?,?)', tuple(values[k] for k in ('patient_code','facility','service','visit_date','status')))
            result = require_visit(conn, cur.lastrowid)
        response.headers['Location'] = f"/visits/{result['id']}"
        return result

    @api.get('/visits/{visit_id}', response_model=Visit)
    def get_visit(visit_id: int):
        with connect(path) as conn:
            return require_visit(conn, visit_id)

    @api.patch('/visits/{visit_id}', response_model=Visit)
    def patch_visit(visit_id: int, body: VisitPatch):
        values = body.model_dump(exclude_unset=True, mode='json')
        # Column names originate only from the explicit Pydantic model; values are bound.
        with connect(path) as conn:
            cur = conn.execute('UPDATE visits SET '+','.join(k+'=?' for k in values)+' WHERE id=?', [*values.values(), visit_id])
            if cur.rowcount == 0:
                raise HTTPException(404, 'Visit not found')
            return require_visit(conn, visit_id)

    @api.delete('/visits/{visit_id}', status_code=204)
    def delete_visit(visit_id: int):
        with connect(path) as conn:
            cur = conn.execute('DELETE FROM visits WHERE id=?', (visit_id,))
            if cur.rowcount == 0:
                raise HTTPException(404, 'Visit not found')
        return Response(status_code=204)

    @api.get('/summary')
    def summary():
        with connect(path) as conn:
            rows = conn.execute('SELECT status, COUNT(*) AS n FROM visits GROUP BY status').fetchall()
        counts = {s: 0 for s in ('Scheduled','Completed','Cancelled','No-show')}
        counts.update({r['status']: r['n'] for r in rows})
        eligible = counts['Completed'] + counts['No-show']
        return {'total': sum(counts.values()), 'by_status': counts,
                'no_show_denominator': eligible,
                'no_show_rate': counts['No-show']/eligible if eligible else None}

    return api

app = create_app()
