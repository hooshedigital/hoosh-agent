#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# Add analytics endpoint before PAGE
page_idx = s.find("PAGE = ")
if page_idx == -1:
    print("❌ PAGE not found")
    exit(1)

analytics_code = '''
@app.route('/api/analytics')
def r_analytics():
    """Analytics endpoint for reports"""
    # Last 7 days stats
    daily = q("""
        SELECT DATE(ts) as date, COUNT(*) as count,
               SUM(CASE WHEN status='done' THEN 1 ELSE 0 END) as success
        FROM runs
        WHERE ts > datetime('now', '-7 days')
        GROUP BY DATE(ts)
        ORDER BY date
    """)
    
    # Mode distribution
    modes = q("SELECT mode, COUNT(*) as count FROM runs GROUP BY mode")
    
    # Average duration
    avg_dur = q("SELECT AVG(CAST(json_extract(p1, '$.dur') AS INTEGER)) as avg FROM runs WHERE p1 LIKE '%dur%'")
    
    return jsonify({
        'daily': [{'date': d['date'], 'count': d['count'], 'success_rate': d['success']/max(1,d['count'])} for d in daily],
        'modes': {m['mode']: m['count'] for m in modes},
        'avg_duration': avg_dur[0]['avg'] if avg_dur else 0
    })

'''

if '@app.route(\'/api/analytics\')' not in s:
    s = s[:page_idx] + analytics_code + s[page_idx:]
    print("✅ Analytics endpoint added")

p.write_text(s, encoding='utf-8')
