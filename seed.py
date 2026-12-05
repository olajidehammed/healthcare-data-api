"""Insert reproducible fictional visits into an empty database; never overwrite data."""
import argparse
from datetime import date, timedelta
import random
from app import connect, init_db

def seed(path):
    init_db(path)
    rng = random.Random(20261205)
    with connect(path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT COUNT(*) FROM visits').fetchone()[0]:
            raise ValueError('Database is not empty; choose a fresh database')
        rows=[]
        for i in range(120):
            rows.append((f'SYN-{i%40+1:04}', ('Clinic A','Clinic B','Clinic C')[i%3],
                         ('General','Nutrition','Follow-up')[i%3],
                         (date(2025,1,1)+timedelta(days=rng.randrange(90))).isoformat(),
                         rng.choices(['Completed','No-show','Cancelled','Scheduled'],[70,15,10,5])[0]))
        conn.executemany('INSERT INTO visits(patient_code,facility,service,visit_date,status) VALUES(?,?,?,?,?)',rows)
    return len(rows)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',default='data/visits.sqlite');a=p.parse_args();print(f'{seed(a.db)} fictional visits inserted')
