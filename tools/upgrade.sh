#!/bin/bash
# ارتقای امن Hoosh: تست سینتکس، جایگزینی، ری‌استارت، و بازگشت خودکار در صورت خطا
set -u
H=/home/ubuntu/hoosh12
NEW=$H/app.new.py
CUR=$H/app.py
BK=$H/backups/app.$(date +%Y%m%d_%H%M%S).py
[ -f "$NEW" ] || { echo "app.new.py پیدا نشد"; exit 1; }
python3 -m py_compile "$NEW" || { echo "سینتکس نامعتبر؛ ارتقا لغو شد"; exit 1; }
[ -f "$CUR" ] && cp "$CUR" "$BK" && echo "پشتیبان: $BK"
mv "$NEW" "$CUR"
sudo systemctl restart hoosh12
sleep 4
if curl -sk https://localhost:8448/api/health | grep -q '"ok": *true'; then
  echo "ارتقا موفق بود"
else
  echo "سلامت سرویس تأیید نشد؛ بازگشت به نسخه قبل"
  [ -f "$BK" ] && cp "$BK" "$CUR" && sudo systemctl restart hoosh12
  exit 1
fi
