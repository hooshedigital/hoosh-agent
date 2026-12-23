#!/usr/bin/env python3
"""
Self-upgrade system from GitHub
Usage: python3 self_upgrade.py [--check|--upgrade]
"""
import subprocess
import sys
import pathlib
import datetime

BACKUP_DIR = pathlib.Path.home() / 'hoosh12' / 'backups'
APP_PATH = pathlib.Path.home() / 'hoosh12' / 'app.py'

def get_local_version():
    """Get current version from app.py"""
    try:
        content = APP_PATH.read_text(encoding='utf-8')
        for line in content.split('\n'):
            if line.startswith("VERSION = "):
                return line.split("'")[1]
    except:
        pass
    return "unknown"

def check_updates():
    """Check for updates from GitHub"""
    print("🔍 Checking for updates...")
    
    # Detect current branch
    branch_result = subprocess.run(
        ['git', 'rev-parse', '--abbrev-ref', 'HEAD'],
        cwd=APP_PATH.parent,
        capture_output=True,
        text=True
    )
    current_branch = branch_result.stdout.strip()
    print(f"📌 Current branch: {current_branch}")
    
    # Fetch latest from GitHub
    result = subprocess.run(
        ['git', 'fetch', 'origin', current_branch],
        cwd=APP_PATH.parent,
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        print(f"❌ Git fetch failed: {result.stderr}")
        return None
    
    # Compare local vs remote
    local = subprocess.run(
        ['git', 'rev-parse', 'HEAD'],
        cwd=APP_PATH.parent,
        capture_output=True,
        text=True
    ).stdout.strip()
    
    remote = subprocess.run(
        ['git', 'rev-parse', f'origin/{current_branch}'],
        cwd=APP_PATH.parent,
        capture_output=True,
        text=True
    ).stdout.strip()
    
    if local == remote:
        print("✅ Already up to date")
        return False
    
    # Get commit info
    commits = subprocess.run(
        ['git', 'log', f'{local}..{remote}', '--oneline'],
        cwd=APP_PATH.parent,
        capture_output=True,
        text=True
    ).stdout.strip()
    
    print(f"📦 Updates available:")
    print(commits)
    return True

def backup():
    """Create backup before upgrade"""
    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_path = BACKUP_DIR / f'pre_upgrade_{ts}'
    backup_path.mkdir(parents=True, exist_ok=True)
    
    subprocess.run(['cp', str(APP_PATH), str(backup_path / 'app.py')])
    
    db_path = APP_PATH.parent / 'data' / 'hoosh12.db'
    if db_path.exists():
        subprocess.run(['cp', str(db_path), str(backup_path / 'hoosh12.db')])
    
    print(f"✅ Backup created: {backup_path}")
    return backup_path

def upgrade():
    """Perform upgrade from GitHub"""
    print("🚀 Starting upgrade...")
    
    backup_path = backup()
    
    # Detect branch
    branch_result = subprocess.run(
        ['git', 'rev-parse', '--abbrev-ref', 'HEAD'],
        cwd=APP_PATH.parent,
        capture_output=True,
        text=True
    )
    current_branch = branch_result.stdout.strip()
    
    # Pull latest
    result = subprocess.run(
        ['git', 'pull', 'origin', current_branch],
        cwd=APP_PATH.parent,
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        print(f"❌ Git pull failed: {result.stderr}")
        return False
    
    # Syntax check
    result = subprocess.run(
        ['python3', '-m', 'py_compile', str(APP_PATH)],
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        print(f"❌ Syntax error after upgrade:")
        print(result.stderr)
        print("🔄 Rolling back...")
        subprocess.run(['cp', str(backup_path / 'app.py'), str(APP_PATH)])
        return False
    
    print("✅ Syntax OK")
    
    # Restart service
    result = subprocess.run(
        ['sudo', 'systemctl', 'restart', 'hoosh12'],
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        print(f"❌ Service restart failed: {result.stderr}")
        return False
    
    import time
    time.sleep(3)
    
    result = subprocess.run(
        ['systemctl', 'is-active', 'hoosh12'],
        capture_output=True,
        text=True
    )
    
    if result.stdout.strip() != 'active':
        print("❌ Service not active after restart")
        return False
    
    new_version = get_local_version()
    print(f"✅ Upgrade complete! Version: {new_version}")
    return True

if __name__ == '__main__':
    if '--check' in sys.argv:
        check_updates()
    elif '--upgrade' in sys.argv:
        if check_updates():
            upgrade()
    else:
        print("Usage: python3 self_upgrade.py [--check|--upgrade]")
