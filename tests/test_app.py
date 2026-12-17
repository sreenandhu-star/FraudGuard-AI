import os
import tempfile
from backend.app import create_app


def run_smoke_test():
    tmp_db = os.path.join(tempfile.gettempdir(), "test_fraud_smoke.db")
    os.environ["DATABASE_URL"] = f"sqlite:///{tmp_db}"
    app = create_app()
    client = app.test_client()

    r = client.get("/")
    assert r.status_code == 200, f"Home returned {r.status_code}"

    r = client.get("/login")
    assert r.status_code == 200, f"Login returned {r.status_code}"

    r = client.get("/api/dashboard/stats")
    assert r.status_code == 401, f"Unauth API should return 401, got {r.status_code}"

    print("Smoke test passed!")


if __name__ == "__main__":
    run_smoke_test()

