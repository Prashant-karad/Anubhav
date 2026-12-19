#!/usr/bin/env bash
# Packages the backend for AWS Lambda into backend/.build (the folder template.yaml deploys).
# Lambda runs Linux x86_64 + Python 3.12, so we download wheels for THAT, not for this computer.
set -euo pipefail
cd "$(dirname "$0")/../backend"

rm -rf .build && mkdir -p .build
python3 - <<'PY' > .build/requirements.txt
import tomllib
deps = tomllib.load(open("pyproject.toml", "rb"))["project"]["dependencies"]
# boto3/botocore already exist inside the Lambda runtime, so we skip them to keep the zip small
print("\n".join(d for d in deps if not d.lower().startswith(("boto3", "botocore"))))
PY

python3 -m pip install --quiet --target .build \
  --platform manylinux2014_x86_64 --implementation cp --python-version 3.12 \
  --only-binary=:all: -r .build/requirements.txt
cp -r app .build/app
# the website too, so the Lambda address can serve the whole app without CloudFront
(cd ../frontend && npm run build >/dev/null) && cp -r ../frontend/dist .build/web
find .build -name "__pycache__" -type d -prune -exec rm -rf {} +
rm -f .build/requirements.txt
echo "Lambda package ready: backend/.build ($(du -sh .build | cut -f1))"
