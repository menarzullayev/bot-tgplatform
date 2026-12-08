#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
exec python3 -c "
import uvicorn
uvicorn.run('tgplatform.presentation.api.main:create_app', factory=True, host='0.0.0.0', port=8001)
"
