#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# 1. ارتقای VERSION
s = s.replace("VERSION = '12.7'", "VERSION = '12.8'")

# 2. اضافه کردن جدول dependencies
if 'CREATE TABLE IF NOT EXISTS dependencies' not in s:
    schema_idx = s.find('SCHEMA = [')
    if schema_idx != -1:
        end_idx = s.find(']', schema_idx)
        new_table = '    "CREATE TABLE IF NOT EXISTS dependencies(id INTEGER PRIMARY KEY AUTOINCREMENT, task_id INTEGER, depends_on INTEGER, FOREIGN KEY(task_id) REFERENCES tasks(id), FOREIGN KEY(depends_on) REFERENCES tasks(id))",\n'
        s = s[:end_idx] + new_table + s[end_idx:]

# 3. اضافه کردن API داشبورد
if '@app.route(\'/api/dashboard\')' not in s:
    dashboard_api = '''
@app.route('/api/dashboard')
def r_dashboard():
    """داشبورد عملیاتی با آمار زنده"""
    tasks = q('SELECT status, COUNT(*) as count FROM tasks GROUP BY status')
    runs = q('SELECT status, COUNT(*) as count FROM runs GROUP BY status')
    approvals = q('SELECT status, COUNT(*) as count FROM approvals GROUP BY status')
    projects = q('SELECT COUNT(*) as count FROM projects')
    
    # آمار 24 ساعت اخیر
    recent_runs = q("SELECT COUNT(*) as count FROM runs WHERE ts > datetime('now', '-1 day')")
    recent_tasks = q("SELECT COUNT(*) as count FROM tasks WHERE ts > datetime('now', '-1 day')")
    
    # اولویت‌بندی تسک‌ها
    priority_tasks = q("SELECT priority, COUNT(*) as count FROM tasks WHERE status='todo' GROUP BY priority ORDER BY priority")
    
    return jsonify({
        'tasks': {t['status']: t['count'] for t in tasks},
        'runs': {r['status']: r['count'] for r in runs},
        'approvals': {a['status']: a['count'] for a in approvals},
        'projects': projects[0]['count'] if projects else 0,
        'recent': {
            'runs': recent_runs[0]['count'] if recent_runs else 0,
            'tasks': recent_tasks[0]['count'] if recent_tasks else 0
        },
        'priority': {p['priority']: p['count'] for p in priority_tasks}
    })

@app.route('/api/tasks/prioritize', methods=['POST'])
def r_prioritize():
    """اولویت‌بندی هوشمند خودکار"""
    # تسک‌های وابسته را پیدا کن
    deps = q('SELECT task_id, depends_on FROM dependencies')
    dep_map = {}
    for d in deps:
        if d['task_id'] not in dep_map:
            dep_map[d['task_id']] = []
        dep_map[d['task_id']].append(d['depends_on'])
    
    # تسک‌های todo را بگیر
    tasks = q("SELECT * FROM tasks WHERE status='todo' ORDER BY priority, id")
    
    # اولویت‌بندی بر اساس وابستگی و زمان
    for t in tasks:
        # اگر وابستگی دارد، اولویت را افزایش بده
        if t['id'] in dep_map:
            # بررسی کن آیا وابستگی‌ها انجام شده‌اند
            deps_done = all(
                q("SELECT status FROM tasks WHERE id=?", (d,))[0]['status'] == 'done'
                for d in dep_map[t['id']]
            )
            if deps_done:
                # اولویت را افزایش بده
                new_priority = max(1, t['priority'] - 2)
                q("UPDATE tasks SET priority=? WHERE id=?", (new_priority, t['id']))
    
    return jsonify({'ok': True, 'message': 'اولویت‌بندی انجام شد'})

@app.route('/api/tasks/dependencies', methods=['GET', 'POST'])
def r_dependencies():
    """مدیریت وابستگی بین تسک‌ها"""
    if request.method == 'POST':
        d = request.get_json(silent=True) or {}
        task_id = d.get('task_id')
        depends_on = d.get('depends_on')
        if task_id and depends_on:
            q('INSERT INTO dependencies(task_id, depends_on) VALUES(?, ?)', (task_id, depends_on))
        return jsonify({'ok': True})
    
    deps = q('SELECT d.*, t1.title as task_title, t2.title as depends_title FROM dependencies d JOIN tasks t1 ON d.task_id=t1.id JOIN tasks t2 ON d.depends_on=t2.id')
    return jsonify({'dependencies': deps})

@app.route('/api/schedule')
def r_schedule():
    """زمان‌بندی خودکار تسک‌ها"""
    # تسک‌های todo را بر اساس اولویت و وابستگی مرتب کن
    tasks = q("SELECT * FROM tasks WHERE status='todo' ORDER BY priority, id")
    schedule = []
    for i, t in enumerate(tasks):
        schedule.append({
            'order': i + 1,
            'task_id': t['id'],
            'title': t['title'],
            'priority': t['priority'],
            'estimated_time': '30 دقیقه' if t['priority'] <= 3 else '1 ساعت'
        })
    return jsonify({'schedule': schedule})

@app.route('/api/analytics')
def r_analytics():
    """گزارش‌های تحلیلی"""
    # عملکرد 7 روز اخیر
    daily_runs = q("SELECT DATE(ts) as date, COUNT(*) as count, AVG(CASE WHEN status='done' THEN 1 ELSE 0 END) as success_rate FROM runs WHERE ts > datetime('now', '-7 days') GROUP BY DATE(ts)")
    
    # توزیع حالت‌ها
    mode_dist = q('SELECT mode, COUNT(*) as count FROM runs GROUP BY mode')
    
    # میانگین زمان اجرا
    avg_duration = q("SELECT AVG(dur) as avg FROM runs WHERE dur > 0")
    
    return jsonify({
        'daily': daily_runs,
        'modes': {m['mode']: m['count'] for m in mode_dist},
        'avg_duration': avg_duration[0]['avg'] if avg_duration and avg_duration[0]['avg'] else 0
    })
'''
    
    # اضافه کردن قبل از if __name__
    main_idx = s.find("if __name__ == '__main__':")
    if main_idx != -1:
        s = s[:main_idx] + dashboard_api + '\n' + s[main_idx:]

p.write_text(s, encoding='utf-8')
print("✅ بک‌اند v12.8 ارتقا یافت")
print("   ✅ داشبورد عملیاتی")
print("   ✅ اولویت‌بندی هوشمند")
print("   ✅ وابستگی بین تسک‌ها")
print("   ✅ زمان‌بندی خودکار")
print("   ✅ گزارش‌های تحلیلی")
