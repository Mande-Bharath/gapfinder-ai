import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.main import app
from fastapi.testclient import TestClient

client=TestClient(app)

def test_health():
    r=client.get('/api/v1/health'); assert r.status_code==200; assert r.json()['status']=='ok'

def test_demo_login():
    r=client.post('/api/v1/auth/login',json={'email':'demo@gapfinder.ai','password':'GapFinderDemo!2026'})
    assert r.status_code==200
    assert r.json()['access_token']

def test_auth_rejects_invalid_credentials():
    r=client.post('/api/v1/auth/login',json={'email':'nobody@example.com','password':'not-a-valid-password'})
    assert r.status_code==401

def test_retrieval_insufficient_evidence_is_explicit():
    login=client.post('/api/v1/auth/login',json={'email':'demo@gapfinder.ai','password':'GapFinderDemo!2026'}).json()
    h={'Authorization':'Bearer '+login['access_token']}
    r=client.post('/api/v1/retrieval/search?query=quantum_unicorns',headers=h)
    assert r.status_code==200
    assert r.json()['answer'].startswith('Insufficient information')
