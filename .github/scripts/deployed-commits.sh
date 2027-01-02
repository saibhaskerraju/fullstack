#!/usr/bin/env bash
# Print the commits that environments other than dev may be running: for each one,
# the last successful deployment and the attempts after it.
#
# Usage: deployed-commits.sh <owner>/<repo>
#
# dev is left out: it runs one of the newest images, which are kept anyway.
set -euo pipefail

repo=$1

environments=$(gh api --paginate "repos/$repo/environments?per_page=100" \
  --jq '.environments[].name | select(. != "dev" and test("^[a-z]{2,8}$"))')

for environment in $environments; do
  # Newest first.
  deployments=$(gh api --paginate "repos/$repo/deployments?environment=$environment&per_page=100" \
    --jq '.[] | "\(.id) \(.sha)"')
  while read -r id sha; do
    [ -n "$id" ] || continue
    echo "$sha"
    succeeded=$(gh api "repos/$repo/deployments/$id/statuses?per_page=100" \
      --jq 'any(.[]; .state == "success")')
    [ "$succeeded" = true ] && break
  done <<< "$deployments"
done
