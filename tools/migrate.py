#!/usr/bin/env python3
import sqlite3, pathlib, shutil, json

OLD_DB = pathlib.Path.home() / 'hoosh_data' / 'hoosh.db'
NEW_DB = pathlib.Path.home() / 'hoosh12' / 'data' / 'hoosh12.db'

print(f"دیتابیس قدیمی: {OLD_DB}")
print(f"دیتابیس جدید: {NEW_DB}")
print()

if not OLD_DB.exists():
    print("❌ دیتابیس قدیمی پیدا نشد")
    exit(1)

# پشتیبان از دیتابیس جدید
if NEW_DB.exists():
    backup = NEW_DB.with_suffix('.db.backup')
    shutil.copy(NEW_DB, backup)
    print(f"✅ پشتیبان از دیتابیس جدید: {backup}")

# باز کردن دیتابیس قدیمی
old = sqlite3.connect(str(OLD_DB))
old.row_factory = sqlite3.Row

# بررسی جداول قدیمی
old_tables = [r[0] for r in old.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
print(f"✅ جداول دیتابیس قدیمی: {old_tables}")
print()

# باز کردن دیتابیس جدید
new = sqlite3.connect(str(NEW_DB))
new.row_factory = sqlite3.Row

# ساخت جداول جدید
new.executescript("""
CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, ts TEXT, mode TEXT, goal TEXT, status TEXT, p1 TEXT, p2 TEXT);
CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, status TEXT DEFAULT 'todo', priority INTEGER DEFAULT 5, attempts INTEGER DEFAULT 0, notes TEXT DEFAULT '', ts TEXT, done_ts TEXT, project TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS memory(k TEXT PRIMARY KEY, v TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS approvals(id TEXT PRIMARY KEY, ts TEXT, payload TEXT, why TEXT, status TEXT DEFAULT 'pending', result TEXT DEFAULT '', task_id INTEGER, risk TEXT DEFAULT '', votes TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS chat(id INTEGER PRIMARY KEY AUTOINCREMENT, pane TEXT, role TEXT, text TEXT, ts TEXT, who TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, path TEXT DEFAULT '', notes TEXT DEFAULT '', ts TEXT);
""")
new.commit()

# انتقال داده‌ها
transferred = {}

# runs
if 'runs' in old_tables:
    rows = old.execute("SELECT * FROM runs").fetchall()
    for r in rows:
        try:
            new.execute("INSERT OR IGNORE INTO runs(id,ts,mode,goal,status,p1,p2) VALUES(?,?,?,?,?,?,?)",
                       (r['id'], r['ts'], r['mode'], r['goal'], r['status'], r['p1'], r['p2']))
            transferred['runs'] = transferred.get('runs', 0) + 1
        except Exception as e:
            print(f"⚠️  خطا در انتقال run {r['id']}: {e}")

# tasks
if 'tasks' in old_tables:
    rows = old.execute("SELECT * FROM tasks").fetchall()
    for r in rows:
        try:
            new.execute("INSERT OR IGNORE INTO tasks(id,title,status,priority,attempts,notes,ts,done_ts,project) VALUES(?,?,?,?,?,?,?,?,?)",
                       (r['id'], r['title'], r['status'], r['priority'], r['attempts'], r['notes'], r['ts'], r.get('done_ts'), r.get('project', '')))
            transferred['tasks'] = transferred.get('tasks', 0) + 1
        except Exception as e:
            print(f"⚠️  خطا در انتقال task {r['id']}: {e}")

# memory
if 'memory' in old_tables:
    rows = old.execute("SELECT * FROM memory").fetchall()
    for r in rows:
        try:
            new.execute("INSERT OR IGNORE INTO memory(k,v,ts) VALUES(?,?,?)",
                       (r['k'], r['v'], r['ts']))
            transferred['memory'] = transferred.get('memory', 0) + 1
        except Exception as e:
            print(f"⚠️  خطا در انتقال memory {r['k']}: {e}")

# approvals
if 'approvals' in old_tables:
    rows = old.execute("SELECT * FROM approvals").fetchall()
    for r in rows:
        try:
            new.execute("INSERT OR IGNORE INTO approvals(id,ts,payload,why,status,result,task_id,risk,votes) VALUES(?,?,?,?,?,?,?,?,?)",
                       (r['id'], r['ts'], r['payload'], r['why'], r['status'], r.get('result', ''), r.get('task_id'), r.get('risk', ''), r.get('votes', '')))
            transferred['approvals'] = transferred.get('approvals', 0) + 1
        except Exception as e:
            print(f"⚠️  خطا در انتقال approval {r['id']}: {e}")

# chat
if 'chat' in old_tables:
    rows = old.execute("SELECT * FROM chat").fetchall()
    for r in rows:
        try:
            new.execute("INSERT OR IGNORE INTO chat(id,pane,role,text,ts,who) VALUES(?,?,?,?,?,?)",
                       (r['id'], r['pane'], r['role'], r['text'], r['ts'], r.get('who', '')))
            transferred['chat'] = transferred.get('chat', 0) + 1
        except Exception as e:
            print(f"⚠️  خطا در انتقال chat {r['id']}: {e}")

# settings
if 'settings' in old_tables:
    rows = old.execute("SELECT * FROM settings").fetchall()
    for r in rows:
        try:
            new.execute("INSERT OR REPLACE INTO settings(k,v) VALUES(?,?)",
                       (r['k'], r['v']))
            transferred['settings'] = transferred.get('settings', 0) + 1
        except Exception as e:
            print(f"⚠️  خطا در انتقال setting {r['k']}: {e}")

new.commit()

print()
print("═══ نتیجه انتقال ═══")
for table, count in transferred.items():
    print(f"✅ {table}: {count} رکورد")

# تنظیم پیش‌فرض‌ها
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
    new.execute("INSERT OR IGNORE INTO settings(k,v) VALUES(?,?)", (k, v))
new.commit()
print("✅ تنظیمات پیش‌فرض اعمال شد")

old.close()
new.close()

print()
print("✅ انتقال کامل شد")
print("حالا سرویس را ری‌استارت کن:")
print("  sudo systemctl restart hoosh12")
