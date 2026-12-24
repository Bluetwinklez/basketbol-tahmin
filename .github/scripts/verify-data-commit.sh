#!/usr/bin/env bash
# Checks a change before an automated data commit is published, and in pull requests.
#
#   verify-data-commit.sh <allowlist> <from> <to>
#
#   sports        data/ and the generated docs/kanit evidence folders only
#   observations  data/observations/ only
#   argentina     Argentina LNB history, ledger and evaluation evidence only
#   any           any path (pull requests); the rules below then apply to data/ and to
#                 frozen records elsewhere only
#
# Fails when the change from <from> to <to>:
#   - touches a path outside the allowlist,
#   - is anything but a regular 100644 file being added, modified or deleted
#     (symlinks, submodules, executables and type changes are refused),
#   - touches .gitattributes, .gitmodules or .lfsconfig,
#   - in an automated profile, touches a human-curated policy file (the known-missing
#     list that silences refresh alerts, the improvement policy registry),
#   - modifies or deletes a frozen record: forecasts, ledger and shadow checks,
#     experiment protocols, source snapshots, football input manifests, pick-list stop-rule looks, registered primary reads,
#     and the prospective evidence and runtime settlement reports under docs/kanit may only be added.
# Renames are disabled, so a move is seen as a delete of its source plus an add.
# Paths are read NUL-separated and printed escaped: they come from untrusted commits
# and must not inject workflow commands into the log.
set -euo pipefail

[ $# -eq 3 ] || { echo "usage: $0 sports|observations|argentina|any FROM TO" >&2; exit 2; }
profile=$1 from=$2 to=$3
case "$profile" in
  sports) allow='^(data/|docs/kanit/competitions/|docs/kanit/asia_data/|docs/kanit/live_scorecard/)' ;;
  observations) allow='^data/observations/' ;;
  argentina) allow='^(data/competitions/ARG_LNB|docs/kanit/competitions/ARG_LNB|docs/kanit/argentina_models/|data/argentina_ledger/)' ;;
  any) allow='' ;;
  *) echo "unknown allowlist: $profile" >&2; exit 2 ;;
esac
frozen='^data/(.+/)?forecasts/|^data/football_ledger/archive_manifests/|^data/target_pick_looks/|^data/[^/]+_ledger/check_[^/]+\.json$|^data/[^/]+/experiments/[^/]+/(protocol\.json|source_snapshot\.json\.gz)$|^data/improvement_shadow/checks/|^data/(.+/)?primary_read\.json$|^docs/kanit/(.+/)?prospective/|^docs/kanit/[^/]+_runtime/(forecasts/|check_[^/]+\.json$)'
# Read as trusted policy by later scheduled runs; only a reviewed pull request may change them.
curated='^data/refresh/known_missing\.json$|^data/improvement_policy/'
meta='(^|/)\.(gitattributes|gitmodules|lfsconfig)$'

# The diff is written to a file first: inside a process substitution a failing
# `git diff` (bad ref, missing object) would be invisible to `set -e` and the loop
# would report zero changed paths as a pass.
changes=$(mktemp)
trap 'rm -f "$changes"' EXIT
git diff --no-renames --no-ext-diff --no-textconv --raw -z "$from" "$to" >"$changes"

bad=0
checked=0
while IFS= read -r -d '' info && IFS= read -r -d '' path; do
  read -r oldmode newmode _ _ status <<<"${info#:}"
  checked=$((checked + 1))
  reason=''
  if [ -n "$allow" ]; then
    if ! [[ "$path" =~ $allow ]]; then
      reason='outside the data allowlist'
    elif [[ "$path" =~ $curated ]]; then
      reason='human-curated policy file'
    fi
  elif ! [[ "$path" =~ ^data/ || "$path" =~ $frozen ]]; then
    continue
  fi
  if [ -z "$reason" ]; then
    if [[ "$path" =~ $meta ]]; then
      reason='git attribute or module file'
    elif [[ "$status" != [AMD] ]]; then
      reason="change type $status is not allowed"
    elif [[ "$oldmode" != 100644 && "$oldmode" != 000000 ]] || [[ "$newmode" != 100644 && "$newmode" != 000000 ]]; then
      reason="file mode $oldmode -> $newmode is not a regular file"
    elif [[ "$path" =~ $frozen ]] && [ "$status" != A ]; then
      reason='frozen record is append-only'
    fi
  fi
  if [ -n "$reason" ]; then
    printf '::error::%q: %s (%s)\n' "$path" "$reason" "$status"
    bad=1
  fi
done <"$changes"

[ "$bad" -eq 0 ] && echo "Checked $checked changed paths: OK"
exit "$bad"
