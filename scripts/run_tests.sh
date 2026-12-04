#!/usr/bin/env bash
set -e

echo "[+] Setting up environment and running backend test suite..."
export PYTHONPATH=.
export FLASK_CONFIG=testing
export DATABASE_URL=sqlite:///:memory:

pytest -v --cov=ml_backend
