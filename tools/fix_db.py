#!/usr/bin/env python3
import sqlite3, pathlib, shutil

# پیدا کردن دیتابیس
possible_paths = [
    pathlib.Path.home() / 'hoosh_data' / 'hoosh.db',
    pathlib.Path.home() / 'hoosh12' / 'data' / 'hoosh12.db',
    pathlib.Path.home() / 'hoosh12' / 'data' / 'hoosh.db',
]

print("═══ پیدا کردن دیتابیس ═══")
db_path = None
for p in possible_paths:
    if p.exists():
        size = p.stat().st_size
        print(f"✅ پیدا شد: {p} ({size} bytes)")
        db_path = p
        break

if not db_path:
    print("❌ هیچ دیتابیسی پیدا نشد")
    exit(1)

print()
print("═══ بررسی جدول‌ها ═══")

# باز کردن دیتابیس
conn = sqlite3.connect(str(db_path))
conn.row_factory = sqlite3.Row

# لیست جدول‌ها
tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
print(f"جدول‌های موجود: {tables}")
print()

# ساخت جدول‌های لازم
needed_tables = {
    'runs': "CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, ts TEXT, mode TEXT, goal TEXT, status TEXT, p1 TEXT, p2 TEXT)",
    'tasks': "CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, status TEXT DEFAULT 'todo', priority INTEGER DEFAULT 5, attempts INTEGER DEFAULT 0, notes TEXT DEFAULT '', ts TEXT, done_ts TEXT, project TEXT DEFAULT '')",
    'memory': "CREATE TABLE IF NOT EXISTS memory(k TEXT PRIMARY KEY, v TEXT, ts TEXT)",
    'approvals': "CREATE TABLE IF NOT EXISTS approvals(id TEXT PRIMARY KEY, ts TEXT, payload TEXT, why TEXT, status TEXT DEFAULT 'pending', result TEXT DEFAULT '', task_id INTEGER, risk TEXT DEFAULT '', votes TEXT DEFAULT '')",
    'chat': "CREATE TABLE IF NOT EXISTS chat(id INTEGER PRIMARY KEY AUTOINCREMENT, pane TEXT, role TEXT, text TEXT, ts TEXT, who TEXT DEFAULT '')",
    'settings': "CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)",
    'projects': "CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, path TEXT DEFAULT '', notes TEXT DEFAULT '', ts TEXT)",
}

for name, sql in needed_tables.items():
    if name not in tables:
        print(f"➕ ساخت جدول {name}")
        conn.execute(sql)
    else:
        print(f"✅ جدول {name} موجود است")

conn.commit()

# بررسی و اصلاح ستون‌ها
print()
print("═══ بررسی ستون‌ها ═══")

# بررسی tasks
if 'tasks' in tables:
    cols = [r[1] for r in conn.execute("PRAGMA table_info(tasks)").fetchall()]
    print(f"ستون‌های tasks: {cols}")
    if 'project' not in cols:
        print("➕ اضافه کردن ستون project به tasks")
        conn.execute("ALTER TABLE tasks ADD COLUMN project TEXT DEFAULT ''")
    if 'done_ts' not in cols:
        print("➕ اضافه کردن ستون done_ts به tasks")
        conn.execute("ALTER TABLE tasks ADD COLUMN done_ts TEXT")

# بررسی approvals
if 'approvals' in tables:
    cols = [r[1] for r in conn.execute("PRAGMA table_info(approvals)").fetchall()]
    print(f"ستون‌های approvals: {cols}")
    if 'risk' not in cols:
        print("➕ اضافه کردن ستون risk به approvals")
        conn.execute("ALTER TABLE approvals ADD COLUMN risk TEXT DEFAULT ''")
    if 'votes' not in cols:
        print("➕ اضافه کردن ستون votes به approvals")
        conn.execute("ALTER TABLE approvals ADD COLUMN votes TEXT DEFAULT ''")

# بررسی chat
if 'chat' in tables:
    cols = [r[1] for r in conn.execute("PRAGMA table_info(chat)").fetchall()]
    print(f"ستون‌های chat: {cols}")
    if 'who' not in cols:
        print("➕ اضافه کردن ستون who به chat")
        conn.execute("ALTER TABLE chat ADD COLUMN who TEXT DEFAULT ''")

conn.commit()

# تنظیم پیش‌فرض‌ها
print()
print("═══ تنظیمات پیش‌فرض ═══")
defaults = [
    ('autopilot', 'off'),
    ('watch', 'off'),
    ('smart_approve', 'off'),
    ('learn', 'on'),
    ('interval', '30'),
    ('max_rounds', '3'),
    ('disk_alert', 'on'),
    ('last_disk_alert', ''),
]
for k, v in defaults:
    conn.execute("INSERT OR IGNORE INTO settings(k,v) VALUES(?,?)", (k, v))
    print(f"✅ {k} = {v}")

conn.commit()

# شمارش رکوردها
print()
print("═══ شمارش رکوردها ═══")
for table in ['runs', 'tasks', 'memory', 'approvals', 'chat', 'settings', 'projects']:
    try:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"✅ {table}: {count} رکورد")
    except Exception as e:
        print(f"❌ {table}: خطا - {e}")

conn.close()

print()
print("✅ دیتابیس اصلاح شد")
print("حالا سرویس را ری‌استارت کن:")
print("  sudo systemctl restart hoosh12")
