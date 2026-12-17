from backend.services.model_service import model_service


def test_model_loads():
    meta = model_service.load()
    print("Loaded:", meta)
    assert meta["n_features"] == 30


if __name__ == "__main__":
    test_model_loads()
    print("Model OK")

