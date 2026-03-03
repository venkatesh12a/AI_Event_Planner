#!/usr/bin/env python
"""Full-stack test script for Event Management app."""
import requests
import json
import sys

BASE = 'http://127.0.0.1:5000'
ERRORS = []

def test(label, r, expect_success=True):
    try:
        d = r.json()
        ok = d.get('success') == expect_success
        print(f"{'PASS' if ok and r.status_code < 500 else 'FAIL'} | {label} | status={r.status_code} | success={d.get('success')}")
        if not ok or r.status_code >= 500:
            ERRORS.append(f"{label}: status={r.status_code}, body={json.dumps(d)[:200]}")
    except Exception as e:
        print(f"FAIL | {label} | status={r.status_code} | error={e}")
        ERRORS.append(f"{label}: status={r.status_code}, error={e}")

def test_page(label, r):
    ok = r.status_code == 200
    print(f"{'PASS' if ok else 'FAIL'} | {label} | status={r.status_code}")
    if not ok:
        ERRORS.append(f"{label}: status={r.status_code}")

print("=" * 60)
print("FULL-STACK TEST SUITE")
print("=" * 60)

# 1. Health check
print("\n--- Health Check ---")
r = requests.get(f'{BASE}/api/auth/health')
test('Health Check', r)

# 2. Customer pages
print("\n--- Customer Pages ---")
for p in ['/', '/services', '/gallery', '/booking', '/contact', '/login', '/register']:
    r = requests.get(f'{BASE}{p}')
    test_page(f'Customer Page {p}', r)

# 3. Admin pages
print("\n--- Admin Pages ---")
for p in ['/admin/login', '/admin/dashboard', '/admin/labour', '/admin/labour/add',
          '/admin/labour/attendance', '/admin/expenses', '/admin/expenses/add',
          '/admin/bookings', '/admin/billing', '/admin/billing/create',
          '/admin/designs', '/admin/designs/upload', '/admin/profile']:
    r = requests.get(f'{BASE}{p}')
    test_page(f'Admin Page {p}', r)

# 4. Admin login
print("\n--- Admin Auth ---")
r = requests.post(f'{BASE}/api/auth/admin/login', json={'username': 'admin', 'password': 'admin123'})
test('Admin Login', r)
login_resp = r.json()
token = login_resp.get('data', {}).get('access_token', '')
headers = {'Authorization': f'Bearer {token}'}

# 5. Admin API endpoints
print("\n--- Admin API Endpoints ---")
admin_endpoints = [
    ('GET', '/api/admin/dashboard/stats'),
    ('GET', '/api/admin/dashboard/revenue'),
    ('GET', '/api/admin/dashboard/expenses'),
    ('GET', '/api/admin/dashboard/booking-trends'),
    ('GET', '/api/admin/dashboard/profit'),
    ('GET', '/api/admin/dashboard/recent-activity'),
    ('GET', '/api/admin/profile'),
    ('GET', '/api/admin/customers'),
    ('GET', '/api/labour/'),
    ('GET', '/api/expenses/'),
    ('GET', '/api/expenses/types'),
    ('GET', '/api/expenses/today'),
    ('GET', '/api/bookings/'),
    ('GET', '/api/bookings/stats'),
    ('GET', '/api/bookings/today'),
    ('GET', '/api/bookings/upcoming'),
    ('GET', '/api/billing/'),
    ('GET', '/api/designs/'),
    ('GET', '/api/designs/public'),
    ('GET', '/api/designs/stats'),
]
for method, ep in admin_endpoints:
    r = requests.request(method, f'{BASE}{ep}', headers=headers)
    test(f'{method} {ep}', r)

# 6. Public API endpoints (no auth needed)
print("\n--- Public API Endpoints ---")
public_endpoints = [
    ('GET', '/api/ai/themes'),
    ('GET', '/api/customer/home-data'),
    ('GET', '/api/customer/contact-info'),
]
for method, ep in public_endpoints:
    r = requests.request(method, f'{BASE}{ep}')
    test(f'{method} {ep}', r)

# 7. Customer registration
print("\n--- Customer Auth ---")
r = requests.post(f'{BASE}/api/auth/customer/register', json={
    'full_name': 'TestUser', 'phone': '9876543210',
    'email': 'test@test.com', 'password': 'test1234', 'address': 'Test Address'
})
reg_resp = r.json()
if r.status_code == 409:
    print(f"INFO | Customer already registered - {reg_resp.get('message')}")
else:
    test('Customer Register', r)

# 8. Customer login
r = requests.post(f'{BASE}/api/auth/customer/login',
                  json={'email': 'test@test.com', 'password': 'test1234'})
test('Customer Login', r)
cust_resp = r.json()
cust_token = cust_resp.get('data', {}).get('access_token', '')
cust_headers = {'Authorization': f'Bearer {cust_token}'}

# 9. Get /me
print("\n--- User Profile ---")
r = requests.get(f'{BASE}/api/auth/me', headers=headers)
test('Admin /me', r)
r = requests.get(f'{BASE}/api/auth/me', headers=cust_headers)
test('Customer /me', r)

# 10. Customer booking
print("\n--- Customer Booking ---")
r = requests.post(f'{BASE}/api/bookings/', json={
    'event_type': 'Wedding', 'event_date': '2026-04-01',
    'event_location': 'Test Location',
    'customer_name': 'TestUser', 'customer_phone': '9876543210'
}, headers=cust_headers)
test('Customer Create Booking', r)
booking_data = r.json()
booking_id = booking_data.get('data', {}).get('booking_id')

# 11. My bookings
r = requests.get(f'{BASE}/api/bookings/my-bookings', headers=cust_headers)
test('My Bookings', r)

# 12. AI Chat
print("\n--- AI Features ---")
r = requests.post(f'{BASE}/api/ai/chat',
                  json={'message': 'Hello', 'event_type': 'Wedding'})
test('AI Chat', r)

# 13. Budget Calculator
r = requests.post(f'{BASE}/api/ai/budget-calculator',
                  json={'event_type': 'Wedding', 'guest_count': 200,
                        'duration_days': 2, 'package': 'Premium'})
test('Budget Calculator', r)

# 14. Add labour (admin)
print("\n--- Labour Management ---")
r = requests.post(f'{BASE}/api/labour/', data={
    'name': 'Test Worker', 'phone': '9876543211', 'age': 30,
    'daily_wage': 500, 'address': 'Test Address'
}, headers=headers)
test('Add Labour', r)
labour_resp = r.json()
labour_id = labour_resp.get('data', {}).get('id') if labour_resp.get('success') else None

if labour_id:
    r = requests.get(f'{BASE}/api/labour/{labour_id}', headers=headers)
    test('Get Labour Detail', r)

# 15. Add expense (admin)
print("\n--- Expense Management ---")
r = requests.post(f'{BASE}/api/expenses/', json={
    'expense_type': 'Decoration Materials', 'amount': 5000,
    'expense_date': '2026-03-03', 'description': 'Test Expense'
}, headers=headers)
test('Add Expense', r)

# 16. Billing tests
print("\n--- Billing ---")
if booking_id:
    r = requests.get(f'{BASE}/api/billing/booking/{booking_id}', headers=headers)
    test('Get Booking for Billing', r)

r = requests.get(f'{BASE}/api/billing/payment-statement', headers=headers)
test('Payment Statement', r)

# Summary
print("\n" + "=" * 60)
if ERRORS:
    print(f"FAILED TESTS: {len(ERRORS)}")
    for e in ERRORS:
        print(f"  - {e}")
else:
    print("ALL TESTS PASSED!")
print("=" * 60)
