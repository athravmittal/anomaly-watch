import numpy as np
from datetime import datetime, timedelta, timezone

USERS = [
    ('ACM2278', 'Finance'),
    ('CDE1846', 'Engineering'),
    ('HBB0912', 'Sales'),
    ('JRM7730', 'HR'),
    ('LKP5521', 'IT Ops'),
    ('MTN3308', 'Legal'),
    ('USR0007', 'Finance'),
    ('USR0008', 'Engineering'),
    ('USR0009', 'Sales'),
    ('USR0010', 'HR'),
    ('USR0011', 'IT Ops'),
    ('USR0012', 'Legal'),
    ('USR0013', 'Finance'),
    ('USR0014', 'Engineering'),
    ('USR0015', 'Sales'),
    ('USR0016', 'IT Ops'),
]

COMMON_RESOURCES = [
    'https://intranet.local/portal',
    'https://intranet.local/wiki',
    'https://intranet.local/tools',
    'https://partner.vendor-services.com/api',
]

def generate_expanded():
    rng = np.random.default_rng(42)
    sessions = []
    start = datetime(2026, 9, 1, tzinfo=timezone.utc)
    
    # 75 days across 16 users = 1200 sessions
    for day in range(75):
        is_weekend = (start + timedelta(days=day)).weekday() >= 5
        for u, (user, dept) in enumerate(USERS):
            # Anomalies occur only in second half (day >= 30) for causal split integrity
            is_anomaly = day >= 30 and ((day * 16 + u) % 19 == 0 or (day == 56 and u < 6))
            
            # Subtype of anomaly:
            # 0 = Blatant (off hours, USB, massive files, external upload)
            # 1 = Moderate (off hours or novel cross-dept resource, medium file copy)
            # 2 = Subtle / Borderline (daytime, slightly elevated count, borderline external email)
            sub_type = (day + u) % 3 if is_anomaly else -1
            
            # Start hour:
            if is_anomaly:
                if sub_type == 0:
                    hour = int(rng.choice([21, 22, 23, 1, 2]))
                elif sub_type == 1:
                    hour = int(rng.choice([19, 20, 21]))
                else:
                    # Subtle anomaly during normal hours
                    hour = int(rng.integers(10, 15))
            else:
                # Normal user work hour
                if rng.random() < 0.05:
                    # Occasional legitimate overtime (5% of normal sessions)
                    hour = int(rng.integers(18, 21))
                else:
                    # Normal working day (07:30 to 10:30)
                    hour = int(rng.choice([8, 9, 10]))
            
            minute = int(rng.integers(0, 55))
            session_start = start + timedelta(days=day, hours=hour, minutes=minute)
            events = []
            
            # Normal user department resources
            dept_res = f'/shared/{dept.lower()}/docs'
            user_pc = f'PC-{u + 4400}'
            
            # Build sequence of events
            if is_anomaly and sub_type == 0:
                types = ['Logon', 'Device connect', 'File copy', 'HTTP', 'Email', 'Logoff']
            elif is_anomaly and sub_type == 1:
                types = ['Logon', 'File copy', 'HTTP', 'Email', 'Logoff']
            elif is_anomaly and sub_type == 2:
                types = ['Logon', 'HTTP', 'File copy', 'Email', 'HTTP', 'Logoff']
            else:
                # Normal session types
                if rng.random() < 0.08:
                    types = ['Logon', 'Device connect', 'File copy', 'HTTP', 'Email', 'Logoff']
                elif rng.random() < 0.25:
                    types = ['Logon', 'HTTP', 'File copy', 'HTTP', 'Email', 'Logoff']
                else:
                    types = ['Logon', 'HTTP', 'File copy', 'Email', 'Logoff']
            
            for i, kind in enumerate(types):
                t_offset = session_start + timedelta(minutes=int(i * rng.integers(6, 12)))
                if kind == 'Logon':
                    res = user_pc
                    count = 1
                    b_size = 0
                    ext = False
                elif kind == 'Logoff':
                    res = user_pc
                    count = 1
                    b_size = 0
                    ext = False
                elif kind == 'Device connect':
                    if is_anomaly:
                        res = 'USB storage'
                        count = 1
                        b_size = 0
                        ext = False
                    else:
                        res = rng.choice(['Headset', 'Keyboard', 'Authorized backup drive'])
                        count = 1
                        b_size = 0
                        ext = False
                elif kind == 'File copy':
                    if is_anomaly and sub_type == 0:
                        res = '/finance/payroll/confidential'
                        count = int(rng.integers(180, 320))
                        b_size = int(rng.integers(20000000, 80000000))
                        ext = False
                    elif is_anomaly and sub_type == 1:
                        res = '/finance/payroll/export' if dept != 'Finance' else '/engineering/source/keys'
                        count = int(rng.integers(60, 130))
                        b_size = int(rng.integers(5000000, 25000000))
                        ext = False
                    elif is_anomaly and sub_type == 2:
                        res = '/shared/all-hands/strategic-plans'
                        count = int(rng.integers(25, 60))
                        b_size = int(rng.integers(1500000, 8000000))
                        ext = False
                    else:
                        res = rng.choice([dept_res, f'/shared/{dept.lower()}/reports', '/shared/common/templates'])
                        # Mostly 1-12 files, occasionally legitimate bulk report (20-40 files)
                        count = int(rng.integers(18, 45) if rng.random() < 0.08 else rng.integers(1, 10))
                        b_size = int(count * rng.integers(40000, 150000))
                        ext = False
                elif kind == 'HTTP':
                    if is_anomaly and sub_type in (0, 1):
                        res = 'https://external-cloud-vault.example/upload'
                        count = 1
                        b_size = int(rng.integers(5000000, 40000000))
                        ext = True
                    elif is_anomaly and sub_type == 2:
                        res = 'https://personal-file-share.org/drop'
                        count = 1
                        b_size = int(rng.integers(800000, 4000000))
                        ext = True
                    else:
                        res = rng.choice(COMMON_RESOURCES)
                        count = 1
                        b_size = int(rng.integers(10000, 350000))
                        ext = 'vendor' in res or 'external' in res
                elif kind == 'Email':
                    if is_anomaly and sub_type == 0:
                        res = 'leak-contact@external-mail.net'
                        count = 1
                        b_size = int(rng.integers(30000000, 60000000))
                        ext = True
                    elif is_anomaly and sub_type == 1:
                        res = 'exfil@remote-server.io'
                        count = 1
                        b_size = int(rng.integers(10000000, 25000000))
                        ext = True
                    elif is_anomaly and sub_type == 2:
                        res = 'my-personal-account@gmail.com'
                        count = 1
                        b_size = int(rng.integers(2500000, 7000000))
                        ext = True
                    else:
                        res = f'team-{dept.lower()}@company.local'
                        count = 1
                        # Mostly 20KB-400KB, occasionally 2MB-6MB with presentation
                        b_size = int(rng.integers(1500000, 6000000) if rng.random() < 0.08 else rng.integers(20000, 400000))
                        ext = False
                
                events.append({
                    'timestamp': t_offset.isoformat(),
                    'type': kind,
                    'resource': res,
                    'description': kind,
                    'userId': user,
                    'department': dept,
                    'host': user_pc,
                    'count': count,
                    'bytes': b_size,
                    'external': ext
                })
            
            identifier = f'S-{10000 + day * 16 + u}'
            if day == 56 and u < 6:
                identifier = ['S-20417', 'S-20388', 'S-20352', 'S-20301', 'S-20274', 'S-20219'][u]
            
            sessions.append({
                'id': identifier,
                'userId': user,
                'department': dept,
                'startedAt': events[0]['timestamp'],
                'endedAt': events[-1]['timestamp'],
                'events': events,
                'label': int(is_anomaly)
            })
            
    print(f'Total sessions: {len(sessions)}')
    anomalies = sum(1 for s in sessions if s['label'] == 1)
    print(f'Total anomalies: {anomalies} ({anomalies/len(sessions)*100:.1f}%)')
    return sessions

if __name__ == '__main__':
    generate_expanded()
