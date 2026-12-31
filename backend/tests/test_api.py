import base64

from app.services.model_service import service
from tests.conftest import image_bytes


def post(client, data: bytes, ctype="image/jpeg", name="leaf.jpg"):
    return client.post("/api/v1/predict", files={"file": (name, data, ctype)})


def test_health_ok(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200 and r.json() == {"status": "ok", "model_loaded": True, "detail": None}


def test_model_info_lists_classes_and_limits(client):
    r = client.get("/api/v1/model-info").json()
    assert [c["class_id"] for c in r["supported_classes"]] == ["healthy", "mosaic", "red_rot"]
    assert any("PILOT" in l for l in r["limitations"])
    assert any("unverified" in l for l in r["limitations"])
    assert any("Bangladesh" in l for l in r["limitations"])
    assert "/" not in str(r["deployment"].get("runtime"))  # no filesystem paths leak


def test_reliable_prediction_with_gradcam(client):
    r = post(client, image_bytes())
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["status"] == "reliable"
    assert j["predicted_class"]["class_id"] in {"healthy", "mosaic", "red_rot"}
    assert 0 <= j["calibrated_confidence"] <= 1
    assert j["guidance"]["next_steps"]
    assert j["explanation"]["available"]
    assert base64.b64decode(j["explanation"]["gradcam_png_base64"]).startswith(b"\x89PNG")
    heat = j["explanation"]["heatmap"]
    assert j["explanation"]["method"] == "Grad-CAM" and len(heat["values"]) == heat["rows"] * heat["columns"] == 49
    assert min(heat["values"]) == 0 and max(heat["values"]) == 1


def test_a_failing_explanation_keeps_the_prediction(client, monkeypatch):
    from ml.explainability import gradcam

    def broken(*_):
        raise RuntimeError("no gradients")

    monkeypatch.setattr(gradcam, "grid", broken)
    j = post(client, image_bytes()).json()
    assert j["status"] == "reliable" and j["predicted_class"]
    assert not j["explanation"]["available"] and j["explanation"]["heatmap"] is None and "failed" in j["explanation"]["note"]
    monkeypatch.setattr(gradcam, "grid", lambda *_: None)
    assert "empty" in post(client, image_bytes()).json()["explanation"]["note"]


def test_the_network_runs_once_per_photo(client, monkeypatch):
    calls, run = [], service.predictor.model.forward_features
    monkeypatch.setattr(service.predictor.model, "forward_features", lambda x: calls.append(1) or run(x))
    assert post(client, image_bytes()).json()["explanation"]["available"] and len(calls) == 1


def test_reliable_result_quotes_only_a_measured_track_record(client, monkeypatch):
    assert "other farms" not in post(client, image_bytes()).json()["message"]  # never measured: say nothing
    monkeypatch.setitem(service.bundle, "metrics", {"external": {"selective": {"accuracy_on_accepted": 0.873}}})
    assert "87% of answers" in post(client, image_bytes()).json()["message"]


def test_red_rot_from_a_photo_is_a_warning_sign_not_a_diagnosis(client, monkeypatch):
    real = service.predictor.predict

    def as_class(name):
        def predict(data):
            r = real(data)
            r.predicted_class, r.top_k[0]["class"] = name, name
            return r
        return predict

    monkeypatch.setattr(service.predictor, "predict", as_class("red_rot"))
    j = post(client, image_bytes()).json()
    assert j["status"] == "reliable"  # the prediction itself is unchanged
    assert "not a confirmed diagnosis" in j["message"] and "Cut a suspect cane open" in j["guidance"]["confirmation"]
    monkeypatch.setattr(service.predictor, "predict", as_class("mosaic"))
    j = post(client, image_bytes()).json()
    assert j["guidance"]["confirmation"] is None and "confirmed diagnosis" not in j["message"]


def test_uncertain_when_below_confidence_threshold(client, monkeypatch):
    monkeypatch.setattr(service.predictor, "limits", [1.01] * len(service.predictor.classes))
    j = post(client, image_bytes()).json()
    assert j["status"] == "uncertain"
    assert j["guidance"] is None  # no treatment advice on a guess
    assert j["predicted_class"]["probability"] == j["calibrated_confidence"]
    assert len(j["alternatives"]) == 2 and all(a["summary"] for a in j["alternatives"])


def test_unsupported_when_not_sugarcane(client, monkeypatch):
    monkeypatch.setattr(service.predictor, "cane_thr", 1.01)
    j = post(client, image_bytes()).json()
    assert j["status"] == "unsupported"
    assert j["predicted_class"] is None and j["calibrated_confidence"] is None
    assert not j["explanation"]["available"]


def test_invalid_image_for_flat_blurry_photo(client):
    j = post(client, image_bytes(noise=False)).json()
    assert j["status"] == "invalid_image"
    assert any("blurry" in q for q in j["uncertainty"]["quality_issues"])


def test_png_and_webp_accepted(client):
    assert post(client, image_bytes("PNG"), "image/png", "a.png").status_code == 200
    assert post(client, image_bytes("WEBP"), "image/webp", "a.webp").status_code == 200


def test_rejects_wrong_type_spoofed_content_and_empty(client):
    assert post(client, b"hello", "text/plain", "a.txt").status_code == 415
    assert post(client, b"not really a jpeg", "image/jpeg").status_code == 415
    assert post(client, b"", "image/jpeg").status_code == 400


def test_rejects_oversize(client, monkeypatch):
    import app.api.routes.predict as pr
    from app.core.config import Settings

    monkeypatch.setattr(pr, "settings", Settings(model_dir=service.predictor and pr.settings.model_dir, max_upload_mb=0.001))
    assert post(client, image_bytes()).status_code == 413


def test_corrupt_jpeg_is_invalid_not_500(client):
    data = image_bytes()[:200]  # truncated, valid magic bytes
    r = post(client, data)
    assert r.status_code == 200 and r.json()["status"] == "invalid_image"


def test_degraded_health_without_model(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    import app.services.model_service as ms
    from app.core.config import Settings
    from app.main import app

    monkeypatch.setattr(ms, "settings", Settings(model_dir=tmp_path))
    with TestClient(app) as c:
        h = c.get("/api/v1/health").json()
        assert h["status"] == "degraded" and str(tmp_path) not in str(h)
        assert "missing" in h["detail"]
        assert post(c, image_bytes()).status_code == 503


def test_load_failures_are_told_apart():
    from app.services.model_service import load_failure

    causes = [ModuleNotFoundError("No module named 'cv2'"), FileNotFoundError("C:/secret/bundle.json"), RuntimeError("bad C:/secret")]
    texts = [load_failure(c) for c in causes]
    assert len(set(texts)) == 3 and not any("secret" in t for t in texts)


def test_internal_error_stays_readable_for_the_browser(client, monkeypatch):
    def boom(_):
        raise RuntimeError("secret detail")

    monkeypatch.setattr(service.predictor, "predict", boom)
    origin = "http://localhost:5173"
    r = client.post("/api/v1/predict", files={"file": ("a.jpg", image_bytes(), "image/jpeg")}, headers={"Origin": origin})
    assert r.status_code == 500 and r.headers["access-control-allow-origin"] == origin
    assert "secret" not in r.text


def test_the_karnataka_statement_is_the_measured_result_of_this_model(monkeypatch, tmp_path):
    from app.services import model_service as m

    report = tmp_path / "karnataka_test.json"
    monkeypatch.setattr(m, "KARNATAKA_REPORT", report)
    warning = "Not yet validated on field images from Karnataka."
    assert m.karnataka_note("convnext-20270101-000000") == warning  # no report at all
    report.write_text('{"convnext_20270101-000000": {"HEALTHY LEAF": {"photos": 400, "right": 0.9}, "DISEASED LEAF": {"photos": 500, "right": 0.7}}}', encoding="utf-8")
    note = m.karnataka_note("convnext-20270101-000000")
    assert "900 field photos" in note and "90%" in note and "70%" in note and "Not yet tested" in note
    assert m.karnataka_note("convnext-20261229-185831") == warning  # another model's result is not borrowed
