#!/usr/bin/env bash
# Builds the web app against the deployed API and uploads it to the website bucket.
# Usage: deploy/deploy_site.sh <stack-name>      (default stack name: anubhav)
set -euo pipefail
STACK="${1:-anubhav}"
cd "$(dirname "$0")/.."

out() { aws cloudformation describe-stacks --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }
API_URL="$(out ApiUrl)"; SITE_BUCKET="$(out SiteBucket)"; DIST_ID="$(out DistributionId)"

# The API address is baked into the build (Vite reads VITE_API_URL at build time).
(cd frontend && VITE_API_URL="${API_URL%/}" npm run build)

# Long cache for hashed files; the service worker and index.html must always be re-checked.
aws s3 sync frontend/dist "s3://$SITE_BUCKET" --delete \
  --exclude "index.html" --exclude "sw.js" --exclude "manifest.webmanifest" \
  --cache-control "public,max-age=31536000,immutable"
aws s3 cp frontend/dist/index.html "s3://$SITE_BUCKET/index.html" --cache-control "no-cache"
aws s3 cp frontend/dist/sw.js "s3://$SITE_BUCKET/sw.js" --cache-control "no-cache"
aws s3 cp frontend/dist/manifest.webmanifest "s3://$SITE_BUCKET/manifest.webmanifest" --cache-control "no-cache"
aws cloudfront create-invalidation --distribution-id "$DIST_ID" --paths "/*" >/dev/null
echo "Site updated: $(out SiteUrl)"
