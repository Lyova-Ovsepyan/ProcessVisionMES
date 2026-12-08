"""Создание воспроизводимых синтетических данных для ProcessVision MES."""
import argparse, math, sqlite3, random
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "process.db"
TAGS = [
    ("TEMP_01", "Температура реактора", "°C", 80.0, 100.0, 92.0),
    ("PRES_01", "Давление", "бар", 4.0, 8.0, 6.0),
    ("FLOW_01", "Расход", "м³/ч", 40.0, 70.0, 55.0),
    ("CONC_01", "Концентрация", "%", 18.0, 28.0, 23.0),
]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hours", type=int, default=24)
    args = parser.parse_args()
    random.seed(17)
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE tags(id INTEGER PRIMARY KEY, code TEXT UNIQUE, name TEXT, unit TEXT, nominal REAL NOT NULL);
    CREATE TABLE thresholds(id INTEGER PRIMARY KEY, tag_id INTEGER NOT NULL UNIQUE, low REAL NOT NULL, high REAL NOT NULL, FOREIGN KEY(tag_id) REFERENCES tags(id));
    CREATE TABLE measurements(id INTEGER PRIMARY KEY, tag_id INTEGER NOT NULL,
                      ts TEXT NOT NULL, value REAL NOT NULL,
                      FOREIGN KEY(tag_id) REFERENCES tags(id));
    CREATE INDEX idx_measurements_tag_ts ON measurements(tag_id, ts);
    """)
    cur.executemany("INSERT INTO tags(code,name,unit,nominal) VALUES(?,?,?,?)", [(x[0],x[1],x[2],x[5]) for x in TAGS])
    cur.executemany("INSERT INTO thresholds(tag_id,low,high) VALUES(?,?,?)", [(i+1,x[3],x[4]) for i,x in enumerate(TAGS)])
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    count = args.hours * 60
    rows = []
    for tag_id, tag in enumerate(TAGS, 1):
        code, _, _, low, high, nominal = tag
        for i in range(count):
            t = i / max(1, count)
            wave = math.sin(i / 19.0) * (high-low) * 0.045
            noise = random.gauss(0, (high-low) * 0.018)
            drift = (high-low) * 0.11 * max(0, t-0.65) if code == "TEMP_01" else 0
            value = nominal + wave + noise + drift
            # Контролируемые учебные отклонения в последней части ряда.
            if 0.78 < t < 0.84:
                value = high + (high-low) * (0.08 + 0.02*math.sin(i))
            if code == "FLOW_01" and 0.48 < t < 0.53:
                value = low - (high-low)*0.07
            ts = now - timedelta(minutes=(count-1-i))
            rows.append((tag_id, ts.isoformat(timespec="seconds").replace("+00:00", "Z"), round(value, 4)))
    cur.executemany("INSERT INTO measurements(tag_id,ts,value) VALUES(?,?,?)", rows)
    con.commit()
    con.close()
    print(f"Создана {DB}: {len(rows)} измерений, {len(TAGS)} тегов")
    import subprocess, sys
    subprocess.run([sys.executable, str(Path(__file__).with_name("train_model.py"))], check=True)

if __name__ == "__main__":
    main()
