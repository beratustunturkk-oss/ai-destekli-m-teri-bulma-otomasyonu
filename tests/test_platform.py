import json
import socket
import time
from datetime import timedelta
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.analysis import ai_strategy, audit_html, demo_html, score_lead
from backend.db import Automation, Business, Job, Organization, Record, Session, Usage, User, now
from backend.discovery import build_query, discover
from backend.main import app, job_execute, reserve_usage, scheduler_tick
from backend.security import hash_password, public_target, safe_fetch, verify_password


def create(c, **extra):
    r = c.post("/api/businesses", json={"name": "TEST • Örnek Restoran", "category": "Restoran", "address": "Test adresi", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def await_job(c, job_id):
    for _ in range(100):
        result = next(j for j in c.get("/api/jobs").json() if j["id"] == job_id)
        if result["status"] not in ("running", "queued"):
            return result
        time.sleep(0.02)
    pytest.fail("Görev süresi aşıldı")


def test_password_hash():
    encoded = hash_password("uzun-parola-123")
    assert "uzun-parola-123" not in encoded
    assert verify_password("uzun-parola-123", encoded)
    assert not verify_password("wrong", encoded)


def test_auth_validation_and_logout(client):
    assert client.get("/api/businesses").status_code == 401
    assert client.post("/api/auth/register", json={"email": "bad", "password": "short"}).status_code == 422
    assert client.post("/api/auth/register", json={"email": "x@example.test", "password": "long-password123"}).status_code == 200
    assert client.get("/api/auth/me").json()["role"] == "owner"
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json={"email": "x@example.test", "password": "wrong-password123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "x@example.test", "password": "long-password123"}).status_code == 200


def test_tenant_isolation(account):
    b = create(account)
    record = account.post(f"/api/businesses/{b['id']}/demos", json={}).json()
    with TestClient(app, headers={"X-Requested-With": "LeadHunter"}) as other:
        assert other.post("/api/auth/register", json={"email": "other@example.test", "password": "test-password-1234"}).status_code == 200
        assert other.get("/api/businesses").json() == []
        for endpoint in [f"/api/businesses/{b['id']}", "/preview/" + record["id"]]:
            assert other.get(endpoint).status_code == 404
        assert other.post(f"/api/businesses/{b['id']}/notes", json={"text": "escape"}).status_code == 404
        assert other.delete("/api/businesses/" + b["id"]).status_code == 404


def test_csrf_and_origin(account):
    assert account.post("/api/businesses", json={}, headers={"X-Requested-With": ""}).status_code == 403
    assert account.post("/api/businesses", json={}, headers={"Origin": "https://evil.example"}).status_code == 403
    assert account.get("/api/health", headers={"Host": "evil.example"}).status_code == 400


def test_role_permissions(account):
    with Session() as db:
        user = db.scalar(select(User))
        user.role = "member"
        db.commit()
    settings = account.get("/api/auth/me").json()["settings"]
    assert account.put("/api/settings", json=settings).status_code == 403


def test_duplicate_and_unknown_score(account):
    b = create(account)
    assert account.post("/api/businesses", json={"name": b["name"], "category": "Restoran", "address": "Test adresi"}).status_code == 409
    result = account.post(f"/api/businesses/{b['id']}/audit").json()
    job = await_job(account, result["id"])
    assert job["status"] == "completed"
    assert job["result"]["score"] is None
    assert job["result"]["coverage"] == 0
    assert job["result"]["recommendations"] == []


def test_complete_local_sales_flow(account):
    b = create(account, website_status="absent", email="contact@example.test")
    job = account.post(f"/api/businesses/{b['id']}/audit").json()
    result = await_job(account, job["id"])
    assert result["status"] == "completed"
    assert result["result"]["score"] == 100
    assert result["result"]["coverage"] == 40
    demo = account.post(f"/api/businesses/{b['id']}/demos", json={"title": "<script>alert(1)</script>", "color": "#112233"}).json()
    preview = account.get(demo["preview_url"])
    assert preview.status_code == 200
    assert "<script>alert" not in preview.text
    assert "noindex" in preview.text
    assert "sandbox" in preview.headers["content-security-policy"]
    msg = account.post(f"/api/businesses/{b['id']}/messages", json={"channel": "email"}).json()
    assert msg["data"]["status"] == "draft" and msg["data"]["sent"] is False
    for v in (1, 2):
        proposal = account.post(f"/api/businesses/{b['id']}/proposals", json={"setup_price": 10000, "scope": "Kurumsal web sitesi tasarımı"}).json()
        assert proposal["data"]["version"] == v
    assert account.post(f"/api/businesses/{b['id']}/stage", json={"stage": "Satış gerçekleşti", "value": 10000}).status_code == 200
    assert account.get("/api/dashboard").json()["revenue"] == 10000


def test_suppression(account):
    b = create(account, website_status="absent")
    assert account.post(f"/api/businesses/{b['id']}/stage", json={"stage": "İletişim istemiyor"}).status_code == 200
    assert account.post(f"/api/businesses/{b['id']}/messages", json={}).status_code == 409
    assert account.post(f"/api/businesses/{b['id']}/stage", json={"stage": "İletişime geçildi"}).status_code == 409


def test_import_transaction_dedupe_and_export(account):
    text = "name,category,address\nTest A,Kafe,Adres A\nTest A,Kafe,Adres A\n"
    result = account.post("/api/import", json={"csv_text": text}).json()
    assert result == {"created": 1, "duplicates": 1}
    bad = "name,category\nTest B,Kafe\nX,Kafe"
    assert account.post("/api/import", json={"csv_text": bad}).status_code == 422
    assert len(account.get("/api/businesses").json()) == 1
    create(account, name="=DANGEROUS()")
    result = account.get("/api/export/csv")
    assert "'=DANGEROUS()" in result.text
    assert len(account.get("/api/export/json").json()) == 2


def test_note_crm_delete_cascade(account):
    b = create(account)
    assert account.post(f"/api/businesses/{b['id']}/notes", json={"text": "Görüşme notu"}).status_code == 200
    assert account.post(f"/api/businesses/{b['id']}/stage", json={"stage": "fake"}).status_code == 422
    assert account.delete("/api/businesses/" + b["id"]).status_code == 200
    assert account.get("/api/businesses/" + b["id"]).status_code == 404
    with Session() as db:
        assert db.scalar(select(Record).where(Record.business_id == b["id"])) is None


def test_score_missing_data_and_weights():
    assert score_lead({"website": None, "social": None})["score"] is None
    result = score_lead({"website": 80, "social": None, "contact": 100})
    assert result["score"] == 88 and result["coverage"] == 40
    result = score_lead({"website": 80, "contact": 100}, {"website": 0, "contact": 100})
    assert result["score"] == 100


def test_html_measured_not_lighthouse():
    html = '<html><head><title>Test</title><meta name="viewport" content="width=device-width"></head><body><h1>Test</h1><img src="x"><a href="mailto:info@example.test">Eposta</a></body></html>'
    result = audit_html(html, {}, "https://example.test")
    assert result["checks"]["https"] is True
    assert result["score"] == 55
    assert result["contacts"]["email"] == ["info@example.test"]
    assert "Lighthouse" in result["method"]
    assert any(f["key"] == "alt" for f in result["findings"])


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1",
        "http://localhost",
        "http://169.254.169.254",
        "http://10.0.0.1",
        "http://[::1]",
        "file:///etc/passwd",
        "http://example.com:8080",
        "http://user:pw@example.com",
    ],
)
def test_ssrf_private_urls(url):
    with pytest.raises((ValueError, socket.gaierror)):
        public_target(url)


def test_ssrf_mixed_dns_rebinding():
    with patch("backend.security.socket.getaddrinfo", return_value=[(2, 1, 6, "", ("8.8.8.8", 80)), (2, 1, 6, "", ("127.0.0.1", 80))]):
        with pytest.raises(ValueError):
            public_target("http://rebind.example")


def test_fetch_pins_ip_and_redirect_revalidates():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(302, headers={"location": "http://127.0.0.1"})

    original = httpx.Client
    with (
        patch("backend.security.socket.getaddrinfo", side_effect=[[(2, 1, 6, "", ("8.8.8.8", 443))], [(2, 1, 6, "", ("127.0.0.1", 80))]]),
        patch("backend.security.httpx.Client", side_effect=lambda **kw: original(transport=httpx.MockTransport(handler), **kw)),
    ):
        with pytest.raises(ValueError):
            safe_fetch("https://public.example")
    assert requests[0].url.host == "8.8.8.8"
    assert requests[0].headers["host"] == "public.example"
    assert requests[0].extensions["sni_hostname"] == "public.example"


def test_fetch_size_limit():
    original = httpx.Client
    with (
        patch("backend.security.socket.getaddrinfo", return_value=[(2, 1, 6, "", ("8.8.8.8", 443))]),
        patch(
            "backend.security.httpx.Client",
            side_effect=lambda **kw: original(
                transport=httpx.MockTransport(lambda _: httpx.Response(200, headers={"content-type": "text/html"}, content=b"x" * 100)), **kw
            ),
        ),
    ):
        with pytest.raises(ValueError, match="boyutu"):
            safe_fetch("https://example.test", max_bytes=10)


def test_query_validation(account):
    assert account.post("/api/discovery", json={"categories": ['";malicious;']}).status_code == 422
    assert account.post("/api/discovery", json={"radius_km": 101}).status_code == 422
    result = account.post("/api/discovery/estimate", json={"radius_km": 20}).json()
    assert result["cost_usd"] == 0 and result["queries"] == 1
    assert "around:20000" in build_query({"latitude": 41, "longitude": 29, "radius_km": 20, "categories": ["Restoran"], "limit": 30})


def test_mock_discovery_dedup_unknown_site(account):
    sample = [{"name": "TEST • OSM İşletmesi", "category": "Kafe", "osm_id": "node/123", "website_status": "unknown", "source": "test-fixture"}]
    with Session() as db:
        org = db.scalar(select(Organization))
        org.settings = {**org.settings, "allow_public_overpass": True}
        db.commit()
    with patch("backend.main.discover", return_value=(sample, None)):
        for count in [1, 0]:
            result = account.post("/api/discovery", json={"categories": ["Kafe"]}).json()
            job = await_job(account, result["id"])
            assert job["status"] == "completed", job
            assert job["result"]["created"] == count
    b = account.get("/api/businesses").json()[0]
    assert b["data"]["website_status"] == "unknown"
    assert b["score"] is None


def test_overpass_parsing_website_unknown():
    data = {"elements": [{"type": "node", "id": 2, "lat": 41.0, "lon": 29.0, "tags": {"name": "TEST • Kafe", "amenity": "cafe"}}]}
    original = httpx.Client
    with patch(
        "backend.discovery.httpx.Client",
        side_effect=lambda **kw: original(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=data)), **kw),
    ):
        results, _ = discover({"latitude": 41, "longitude": 29, "radius_km": 1, "categories": ["Kafe"], "limit": 10, "_public_opt_in": True})
    assert results[0]["website_status"] == "unknown"
    assert results[0]["license"].endswith("ODbL 1.0")


def test_daily_budget_reserves_attempts(account):
    with Session() as db:
        org = db.scalar(select(Organization))
        reserve_usage(db, org.id, "gemini", 1)
        with pytest.raises(ValueError, match="sınırı"):
            reserve_usage(db, org.id, "gemini", 1)
        assert db.scalar(select(Usage)).status == "reserved"


def test_cancel_and_retry(account):
    with Session() as db:
        org = db.scalar(select(Organization))
        job = Job(org_id=org.id, kind="audit", status="queued", params={})
        db.add(job)
        db.commit()
        job_id = job.id
    assert account.post(f"/api/jobs/{job_id}/cancel").json()["status"] == "cancelled"
    job_execute(job_id)
    assert account.post(f"/api/jobs/{job_id}/retry").status_code == 409


def test_failure_retry_limit(account):
    with Session() as db:
        org = db.scalar(select(Organization))
        job = Job(org_id=org.id, kind="audit", status="failed", attempts=3, params={"business_id": "missing"})
        db.add(job)
        db.commit()
        job_id = job.id
    assert account.post(f"/api/jobs/{job_id}/retry").status_code == 409


def test_automation_report_and_schedule(account):
    result = account.post("/api/automations", json={"name": "TEST • Günlük rapor", "action": "daily_report", "enabled": True})
    assert result.status_code == 200
    with Session() as db:
        rule = db.get(Automation, result.json()["id"])
        rule.next_run = now() - timedelta(hours=1)
        db.commit()
    scheduler_tick()
    reports = account.get("/api/records?kind=daily_report").json()
    assert len(reports) == 1
    scheduler_tick()
    assert len(account.get("/api/records?kind=daily_report").json()) == 1
    assert account.post("/api/automations/" + result.json()["id"] + "/disable").status_code == 200


def test_gemini_schema_and_evidence_validation(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    original = httpx.Client

    def handler(request):
        body = json.loads(request.content)
        assert "responseJsonSchema" in body["generationConfig"]
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": json.dumps({"summary": "Test stratejisi", "suggestions": ["İhtiyacı doğrula"], "evidence_ids": ["bad-id"]})}
                            ]
                        }
                    }
                ]
            },
        )

    with patch("backend.analysis.httpx.Client", side_effect=lambda **kw: original(transport=httpx.MockTransport(handler), **kw)):
        with pytest.raises(ValueError, match="kanıt"):
            ai_strategy("gemini", [{"id": "ok"}], ["ok"])


def test_gemini_quota_no_paid_fallback(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    original = httpx.Client
    with patch(
        "backend.analysis.httpx.Client", side_effect=lambda **kw: original(transport=httpx.MockTransport(lambda _: httpx.Response(429)), **kw)
    ):
        with pytest.raises(ValueError, match="Ücretli geçiş yapılmadı"):
            ai_strategy("gemini", [], [])


def test_templates_differ_and_escape():
    a = Business(name="<script>x</script>", category="Restoran", data={})
    b = Business(name="Test", category="Oto servisi", data={})
    restaurant = demo_html(a, {})
    service = demo_html(b, {})
    assert "<script>x</script>" not in restaurant
    assert "Menü ve mekân" in restaurant
    assert "Servis süreci" in service
    assert "noindex" in service


def test_settings_weight_validation(account):
    settings = account.get("/api/auth/me").json()["settings"]
    settings["weights"]["website"] = 100
    assert account.put("/api/settings", json=settings).status_code == 422


def test_social_manual_evidence(account):
    b = create(account, social_metrics={"posts_last_30_days": 1, "source": "TEST manuel rapor"})
    job = account.post(f"/api/businesses/{b['id']}/audit").json()
    result = await_job(account, job["id"])
    assert result["result"]["social_score"] == 8
    assert result["result"]["recommendations"][0]["price_key"] == "social"
    assert result["result"]["google_score"] is None


def test_conflicting_website_data_rejected(account):
    assert (
        account.post(
            "/api/businesses", json={"name": "Test site", "category": "Kafe", "website": "https://example.test", "website_status": "absent"}
        ).status_code
        == 422
    )
    assert account.post("/api/businesses", json={"name": "Test site", "category": "Kafe", "website_status": "present"}).status_code == 422


def test_advanced_crm_stage_preserved_on_analysis(account):
    b = create(account, website_status="absent")
    account.post(f"/api/businesses/{b['id']}/stage", json={"stage": "Satış gerçekleşti", "value": 5000})
    job = account.post(f"/api/businesses/{b['id']}/audit").json()
    assert await_job(account, job["id"])["status"] == "completed"
    assert account.get("/api/businesses/" + b["id"]).json()["stage"] == "Satış gerçekleşti"
    account.post(f"/api/businesses/{b['id']}/demos", json={})
    assert account.get("/api/businesses/" + b["id"]).json()["stage"] == "Satış gerçekleşti"


def test_public_overpass_default_closed(monkeypatch):
    monkeypatch.delenv("ALLOW_PUBLIC_OVERPASS", raising=False)
    monkeypatch.delenv("OVERPASS_URL", raising=False)
    with pytest.raises(ValueError, match="kapalı"):
        discover({"latitude": 41, "longitude": 29, "radius_km": 1, "categories": ["Kafe"], "limit": 10})


def test_gemini_missing_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="tanımlı değil"):
        ai_strategy("gemini", [], [])


def test_timestamps_include_timezone(account):
    b = create(account)
    assert b["created"].endswith("+00:00")


def test_successful_ai_adapter(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-only-key")
    original = httpx.Client
    valid = {"summary": "Test stratejisi", "suggestions": ["Doğrulanmış ihtiyacı görüşün"], "evidence_ids": ["evidence-1"]}
    response = {"candidates": [{"content": {"parts": [{"text": json.dumps(valid)}]}}], "usageMetadata": {"totalTokenCount": 52}}
    with patch(
        "backend.analysis.httpx.Client",
        side_effect=lambda **kw: original(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=response)), **kw),
    ):
        result = ai_strategy("gemini", [], ["evidence-1"])
    assert result["tokens"] == 52 and result["review_required"] is True


def test_ollama_structured_adapter():
    original = httpx.Client
    valid = {"summary": "Test", "suggestions": ["İhtiyacı doğrulayın"], "evidence_ids": []}

    def handler(request):
        assert request.url.path == "/api/chat"
        assert json.loads(request.content)["stream"] is False
        return httpx.Response(200, json={"message": {"content": json.dumps(valid)}, "eval_count": 10, "prompt_eval_count": 20})

    with patch("backend.analysis.httpx.Client", side_effect=lambda **kw: original(transport=httpx.MockTransport(handler), **kw)):
        result = ai_strategy("ollama", [], [])
    assert result["provider"] == "ollama" and result["tokens"] == 30
