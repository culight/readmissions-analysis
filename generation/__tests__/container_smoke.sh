#!/usr/bin/env bash
# Objective: Build the generation image and validate its packaged CLI.
set -euo pipefail

module_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
image_tag="${1:-generation:test}"

docker build --tag "$image_tag" "$module_dir"
docker run --rm "$image_tag" --help >/dev/null
docker run --rm --entrypoint python "$image_tag" -c \
  'from generation.data_generation import plan_batches; assert len(plan_batches(5, 2)) == 3'
