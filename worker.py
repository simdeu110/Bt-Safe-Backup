#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import argparse, json, sys
from lib.core import run_job

p = argparse.ArgumentParser(description='BT Safe Backup worker')
p.add_argument('category', choices=['website', 'database'])
a = p.parse_args()
try:
    result = run_job(a.category, source='cron')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result and all(x.get('status') for x in result) else 2)
except Exception as exc:
    print(str(exc), file=sys.stderr)
    sys.exit(1)
