#!/usr/bin/env bash
# Idempotent deployment script for Graf Wilayah-Aktor-Bukti v2, Enclosure Salido,
# and Ranji 3D Graf-v2 navigation links to westkust-prod (/atlas/riset/*).
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROD_USER_HOST="${PROD_SSH_HOST:-ubuntu@103.171.184.94}"
PROD_PORT="${PROD_SSH_PORT:-22142}"
PROD_KEY="${PROD_SSH_KEY:-/Users/ladangid/Documents/wsl-recovery/naro/.ssh/westkust-salido.pem}"
PROD_REPO="${PROD_REPO_DIR:-/home/ubuntu/westkust-routes}"
SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=10 -p "$PROD_PORT" -i "$PROD_KEY")

echo "==> 1. Checking local Dashboard, Graf v2, Regen, Ranji 3D v2, Diaspora, Penyakit & Enclosure bundles"
test -f "$ROOT_DIR/tools/riset_dashboard/web/index.html"
test -f "$ROOT_DIR/tools/riset_dashboard/web/styles.css"
test -f "$ROOT_DIR/tools/graph_v2/web/index.html"
test -f "$ROOT_DIR/tools/graph_v2/web/data/graph_v2_data.json"
test -f "$ROOT_DIR/tools/graph_v2/web/data/dh_models_summary.json"
test -f "$ROOT_DIR/tools/graph_v2/web/assets/dh_models/m5b_counter_accounting.svg"
test -f "$ROOT_DIR/tools/graph_v2/web/regen/index.html"
test -f "$ROOT_DIR/tools/ranji_3d_v2/web/dist/index.html"
test -f "$ROOT_DIR/tools/ranji_3d_v2/web/dist/data/scene_core.json"
test -f "$ROOT_DIR/tools/adat_viz/sumatra_maplibre.js"
test -f "$ROOT_DIR/tools/adat_viz/geni_tree.js"
test -f "$ROOT_DIR/tools/adat_viz/cluster_3d_math.js"
test -f "$ROOT_DIR/tools/adat_viz/data/math_pack.json"
test -f "$ROOT_DIR/tools/enclosure_salido/web/index.html"
test -f "$ROOT_DIR/tools/enclosure_salido/web/app.js"
test -f "$ROOT_DIR/tools/enclosure_salido/web/data/enclosure_data.json"
test -f "$ROOT_DIR/tools/enclosure_salido/web/data/model5b_counter_accounting.json"
test -f "$ROOT_DIR/tools/enclosure_salido/web/data/model5c_enclave_expansion.json"
test -f "$ROOT_DIR/tools/enclosure_salido/web/js/enclave_v5c.js"
test -f "$ROOT_DIR/tools/diaspora_minang/web/dist/index.html"
test -f "$ROOT_DIR/tools/penyakit_swk/web/dist/index.html"
test -f "$ROOT_DIR/tools/justitie_padang/web/dist/index.html"

echo "==> 2. Preparing target directories on $PROD_USER_HOST"
ssh "${SSH_OPTS[@]}" "$PROD_USER_HOST" "mkdir -p '$PROD_REPO/astro-dist/atlas/riset/graf' '$PROD_REPO/astro-dist/atlas/riset/etnografi/data' '$PROD_REPO/astro-dist/atlas/riset/surat/data' '$PROD_REPO/astro-dist/atlas/riset/diaspora' '$PROD_REPO/astro-dist/atlas/riset/penyakit' '$PROD_REPO/astro-dist/atlas/riset/enclosure' '$PROD_REPO/astro-dist/atlas/riset/justitie' '$PROD_REPO/astro-dist/atlas/riset/ranji-3d' '$PROD_REPO/astro-dist/atlas/riset/ranji-3d-v1/data' '$PROD_REPO/astro-dist/atlas/riset/ranji-3d-v1/vendor' && if [ -f '$PROD_REPO/astro-dist/atlas/riset/index.html' ] && [ ! -f '$PROD_REPO/astro-dist/atlas/riset/index.html.bak.20261231' ]; then cp '$PROD_REPO/astro-dist/atlas/riset/index.html' '$PROD_REPO/astro-dist/atlas/riset/index.html.bak.20261231'; fi"

echo "==> 2b. Syncing Dashboard Riset (/atlas/riset/)"
rsync -avz -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/riset_dashboard/web/index.html" \
  "$ROOT_DIR/tools/riset_dashboard/web/styles.css" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/"

echo "==> 3. Syncing Graf v2 (/atlas/riset/graf/)"
rsync -avz --delete -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/graph_v2/web/" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/graf/"

echo "==> 3b. Syncing Standalone Ethnography (/atlas/riset/etnografi/)"
rsync -avz -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/graph_v2/web/etnografi.html" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/etnografi/index.html"
rsync -avz -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/graph_v2/web/etnografi.js" \
  "$ROOT_DIR/tools/graph_v2/web/styles.css" \
  "$ROOT_DIR/tools/graph_v2/web/d3.min.js" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/etnografi/"
rsync -avz -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/graph_v2/web/data/etnografi_data.json" \
  "$ROOT_DIR/tools/graph_v2/web/data/nagari_soekoe_crosswalk.json" \
  "$ROOT_DIR/tools/graph_v2/web/data/paleography_queue.json" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/etnografi/data/"

echo "==> 3c. Syncing Standalone Letters Atlas (/atlas/riset/surat/)"
rsync -avz -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/graph_v2/web/surat.html" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/surat/index.html"
rsync -avz -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/graph_v2/web/surat.js" \
  "$ROOT_DIR/tools/graph_v2/web/styles.css" \
  "$ROOT_DIR/tools/graph_v2/web/d3.min.js" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/surat/"
rsync -avz -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/graph_v2/web/data/surat_data.json" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/surat/data/"

echo "==> 3d. Syncing Standalone Diaspora Minangkabau (/atlas/riset/diaspora/)"
rsync -avz --delete -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/diaspora_minang/web/dist/" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/diaspora/"

echo "==> 3e. Syncing Standalone Medical & Epidemic History (/atlas/riset/penyakit/)"
rsync -avz --delete -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/penyakit_swk/web/dist/" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/penyakit/"

echo "==> 4. Syncing Enclosure Salido (/atlas/riset/enclosure/)"
rsync -avz --delete -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/enclosure_salido/web/" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/enclosure/"

echo "==> 4b. Syncing Standalone Raad van Justitie Padang (/atlas/riset/justitie/)"
rsync -avz --delete -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/justitie_padang/web/dist/" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/justitie/"

echo "==> 5. Syncing Ranji 3D v2 (/atlas/riset/ranji-3d/) & preserving Ranji 3D v1 (/atlas/riset/ranji-3d-v1/)"
rsync -avz --delete -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/ranji_3d_v2/web/dist/" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/ranji-3d/"
rsync -avz -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/adat_viz/index.html" \
  "$ROOT_DIR/tools/adat_viz/app.js" \
  "$ROOT_DIR/tools/adat_viz/geni_tree.js" \
  "$ROOT_DIR/tools/adat_viz/cluster_3d_math.js" \
  "$ROOT_DIR/tools/adat_viz/sumatra_maplibre.js" \
  "$ROOT_DIR/tools/adat_viz/style.css" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/ranji-3d-v1/"
rsync -avz -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/adat_viz/data/viz_data.json" \
  "$ROOT_DIR/tools/adat_viz/data/math_pack.json" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/ranji-3d-v1/data/"
rsync -avz -e "ssh -o BatchMode=yes -p $PROD_PORT -i $PROD_KEY" \
  "$ROOT_DIR/tools/adat_viz/vendor/" \
  "$PROD_USER_HOST:$PROD_REPO/astro-dist/atlas/riset/ranji-3d-v1/vendor/"

echo "==> 6. Setting read permissions & reloading voc_nginx"
ssh "${SSH_OPTS[@]}" "$PROD_USER_HOST" "chmod -R a+rX '$PROD_REPO/astro-dist/atlas/riset/index.html' '$PROD_REPO/astro-dist/atlas/riset/styles.css' '$PROD_REPO/astro-dist/atlas/riset/graf' '$PROD_REPO/astro-dist/atlas/riset/etnografi' '$PROD_REPO/astro-dist/atlas/riset/surat' '$PROD_REPO/astro-dist/atlas/riset/diaspora' '$PROD_REPO/astro-dist/atlas/riset/penyakit' '$PROD_REPO/astro-dist/atlas/riset/enclosure' '$PROD_REPO/astro-dist/atlas/riset/justitie' '$PROD_REPO/astro-dist/atlas/riset/ranji-3d' '$PROD_REPO/astro-dist/atlas/riset/ranji-3d-v1' && cd '$PROD_REPO' && docker compose exec -T nginx nginx -t && docker compose exec -T nginx nginx -s reload"

echo "==> 7. Live HTTPS smoke checks"
curl -sI https://silida.org/atlas/api/health | head -n 5
curl -sI https://silida.org/atlas/linimasa/ | head -n 5
curl -sI https://silida.org/atlas/riset/ | head -n 5
curl -sI https://silida.org/atlas/riset/graf | head -n 5
curl -sI https://silida.org/atlas/riset/graf/ | head -n 5
curl -sI https://silida.org/atlas/riset/graf/regen/ | head -n 5
curl -sS -i https://silida.org/atlas/riset/graf/api/config | head -n 12
curl -sI https://silida.org/atlas/riset/etnografi/ | head -n 5
curl -sS -i https://silida.org/atlas/riset/etnografi/api/config | head -n 12
curl -sI https://silida.org/atlas/riset/surat/ | head -n 5
curl -sI https://silida.org/atlas/riset/diaspora/ | head -n 5
curl -sI https://silida.org/atlas/riset/penyakit/ | head -n 5
curl -sI https://silida.org/atlas/riset/ranji-3d/ | head -n 5
curl -sI https://silida.org/atlas/riset/ranji-3d-v1/ | head -n 5
curl -sI https://silida.org/atlas/riset/enclosure/ | head -n 5
curl -sI https://silida.org/atlas/riset/justitie/ | head -n 5
echo "Deploy finished."
