#!/usr/bin/env bash
# Keep the newest images of one GHCR package and delete the rest.
#
# Usage: prune-images.sh <owner> <package> <tag just pushed> [how many to keep]
#
# The image just pushed is always kept, whatever its date: pushing the same
# commit again finds the existing version, which can be older than others.
# Deletes only versions, so cd.yml must push exactly one version per image.
set -euo pipefail

owner=$1 package=$2 pushed=$3 keep=${4:-2}

case $(gh api "users/$owner" --jq .type) in
  Organization) scope=orgs ;;
  *) scope=users ;;
esac
versions="$scope/$owner/packages/container/$package/versions"

stale=$(
  gh api --paginate "$versions?per_page=100" |
    jq -rs --arg pushed "$pushed" --argjson keep "$keep" '
      add
      | sort_by([(.metadata.container.tags | index([$pushed]) != null), .created_at])
      | reverse
      | .[$keep:][].id'
)

for id in $stale; do
  echo "Deleting $package version $id"
  gh api --method DELETE "$versions/$id"
done
