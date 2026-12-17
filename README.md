# AI-Based Financial Fraud Detection (FraudGuard AI)

Full-stack Flask + SQLAlchemy + scikit-learn web application for single and batch financial fraud screening, risk analytics, transaction history, PDF/CSV reporting, and admin user management.

## Features
- **Single & Batch Prediction**: Score 30-feature credit card transactions individually or via CSV upload.
- **Risk Classification**: Maps fraud probabilities to `LOW` (< 30%), `MEDIUM` (30%–70%), and `HIGH` (>= 70%).
- **Analytics Dashboard**: Daily screening trends, risk breakdown, amount & probability histograms, and optional saved model evaluation metrics (`evaluation/model_metrics.json`).
- **Transaction History**: Search, filter by risk/prediction, paginate, export filtered CSV, and delete records.
- **PDF & CSV Reports**: Generate and download audit reports using ReportLab and Pandas.
- **Role-Based Auth**: Session-based authentication with `USER` and `ADMIN` roles.

## Quick Start
See [SETUP.md](SETUP.md) for full VS Code setup instructions.

