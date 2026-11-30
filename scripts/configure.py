#!/usr/bin/env python3
"""Generate local secrets without hardcoded credentials. Never overwrites .env."""
from pathlib import Path
import secrets
import os
root=Path(__file__).resolve().parent.parent
path=root/'.env'
if path.exists():
    print('.env already exists; kept existing configuration.')
else:
    content='\n'.join(['DB_USER=anomalywatch',f'DB_PASSWORD={secrets.token_urlsafe(24)}',f'JWT_SECRET={secrets.token_urlsafe(48)}',f'ML_SERVICE_KEY={secrets.token_urlsafe(32)}',f'DEV_SEED_PASSWORD={secrets.token_urlsafe(18)}','DEMO_MODE=true','FRONTEND_ORIGIN=http://localhost:5173','COOKIE_SECURE=false',''])
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'w') as f:f.write(content)
    print('Created .env with unique local secrets. The development password is DEV_SEED_PASSWORD in .env.')
