# VS Code Setup & Execution Guide

## 1. Place Your Trained Model
Save your trained model dictionary at:
`model/fraud_detection_model.pkl`

Expected dictionary format:
```python
{"model": trained_model, "scaler": fitted_scaler, "features": list_of_30_feature_names}
```

## 2. Create Virtual Environment & Install Dependencies
Open the VS Code terminal in the project root (`InternMLProject`):
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
> **Important**: Make sure `scikit-learn` matches the version used in Colab (`pip show scikit-learn`). If your Colab used `1.4.2`, install with Python 3.10–3.12 or match the exact version (`pip install scikit-learn==<colab_version>`).

## 3. Configure Environment
Copy `.env.example` to `.env` and update `SECRET_KEY` and `ADMIN_PASSWORD`:
```powershell
Copy-Item .env.example .env
```

## 4. Test Model Loading First
```powershell
python -m tests.test_model
```

## 5. Run the Application
```powershell
python run.py
```
Open http://127.0.0.1:5000 in your browser.
Default admin credentials come from `.env` (or `.env.example` defaults: `admin@fraudguard.local` / `ChangeMe123!`).

