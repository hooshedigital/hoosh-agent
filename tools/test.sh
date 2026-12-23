#!/bin/bash
set -u
H=/home/ubuntu/hoosh12
echo "═══════════════════════════════════════════════════"
echo "  تست کامل Hoosh v12.2"
echo "═══════════════════════════════════════════════════"
echo

# 1. بررسی فایل
echo "۱. بررسی فایل app.new.py"
if [ -f "$H/app.new.py" ]; then
    lines=$(wc -l < "$H/app.new.py")
    echo "   ✅ فایل موجود است ($lines خط)"
    if python3 -m py_compile "$H/app.new.py" 2>/dev/null; then
        echo "   ✅ سینتکس درست است"
    else
        echo "   ❌ سینتکس نامعتبر"
        python3 -m py_compile "$H/app.new.py"
    fi
else
    echo "   ❌ فایل app.new.py پیدا نشد"
fi
echo

# 2. بررسی سرویس
echo "۲. بررسی سرویس hoosh12"
if systemctl is-active --quiet hoosh12; then
    echo "   ✅ سرویس فعال است"
    systemctl status hoosh12 --no-pager | grep -E "Active:|Main PID:" | sed 's/^/   /'
else
    echo "   ❌ سرویس فعال نیست"
    systemctl status hoosh12 --no-pager | tail -5 | sed 's/^/   /'
fi
echo

# 3. بررسی API health
echo "۳. بررسی API health"
health=$(curl -sk https://localhost:8448/api/health 2>/dev/null)
if echo "$health" | grep -q '"ok":true'; then
    echo "   ✅ API health پاسخ می‌دهد"
    echo "   $health"
else
    echo "   ❌ API health پاسخ نمی‌دهد"
    echo "   خروجی: $health"
fi
echo

# 4. بررسی تنظیمات
echo "۴. بررسی تنظیمات"
P=$(grep '^HOOSH_PASS=' ~/.v3_agent_env | cut -d= -f2-)
settings=$(curl -sk -H "X-Auth: $P" https://localhost:8448/api/settings 2>/dev/null)
if echo "$settings" | grep -q '"version"'; then
    echo "   ✅ تنظیمات قابل خواندن است"
    echo "   نسخه: $(echo "$settings" | grep -o '"version":"[^"]*"' | cut -d'"' -f4)"
    echo "   خلبان: $(echo "$settings" | grep -o '"autopilot":"[^"]*"' | cut -d'"' -f4)"
    echo "   Claude: $(echo "$settings" | grep -o '"claude":"[^"]*"' | cut -d'"' -f4)"
else
    echo "   ❌ تنظیمات قابل خواندن نیست"
    echo "   خروجی: $settings"
fi
echo

# 5. بررسی دیتابیس
echo "۵. بررسی دیتابیس"
if [ -f "$H/data/hoosh12.db" ]; then
    size=$(du -h "$H/data/hoosh12.db" | cut -f1)
    echo "   ✅ دیتابیس موجود است ($size)"
    tables=$(sqlite3 "$H/data/hoosh12.db" ".tables" 2>/dev/null | wc -w)
    echo "   ✅ $tables جدول"
    tasks=$(sqlite3 "$H/data/hoosh12.db" "SELECT COUNT(*) FROM tasks" 2>/dev/null)
    echo "   ✅ $tasks تسک"
    runs=$(sqlite3 "$H/data/hoosh12.db" "SELECT COUNT(*) FROM runs" 2>/dev/null)
    echo "   ✅ $runs گزارش"
else
    echo "   ❌ دیتابیس پیدا نشد"
fi
echo

# 6. بررسی SSL
echo "۶. بررسی SSL"
if [ -f "$H/ssl/fullchain.pem" ] && [ -f "$H/ssl/privkey.pem" ]; then
    echo "   ✅ فایل‌های SSL موجود است"
    expiry=$(openssl x509 -in "$H/ssl/fullchain.pem" -noout -enddate 2>/dev/null | cut -d= -f2)
    echo "   ✅ انقضا: $expiry"
else
    echo "   ❌ فایل‌های SSL پیدا نشد"
fi
echo

# 7. بررسی پورت
echo "۷. بررسی پورت 8448"
if ss -tlnp | grep -q ':8448'; then
    echo "   ✅ پورت 8448 در حال گوش دادن است"
    ss -tlnp | grep ':8448' | sed 's/^/   /'
else
    echo "   ❌ پورت 8448 در حال گوش دادن نیست"
fi
echo

# 8. بررسی لاگ‌های اخیر
echo "۸. آخرین لاگ‌های سرویس"
journalctl -u hoosh12 -n 5 --no-pager | sed 's/^/   /'
echo

echo "═══════════════════════════════════════════════════"
echo "  تست کامل شد"
echo "═══════════════════════════════════════════════════"
