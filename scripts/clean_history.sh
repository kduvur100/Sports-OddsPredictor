#!/usr/bin/env bash
# clean_history.sh
# Rewrites local commit history to remove all "Co-Authored-By: Claude" lines.
# After running, force-push with:  git push --force-with-lease origin main
#
# Run from ~/Desktop/EdgeLab-Odds:  bash scripts/clean_history.sh

set -euo pipefail
cd "$(dirname "$0")/.."

echo ""
echo "════════════════════════════════════════════════════════"
echo " Stripping Co-Authored-By: Claude lines from commits"
echo "════════════════════════════════════════════════════════"
echo ""

# Count commits that have Co-Authored-By: Claude
N=$(git log --format="%B" | grep -c "Co-Authored-By: Claude" 2>/dev/null || true)
echo "Found $N commits with Claude co-authorship lines."
echo ""

if [ "$N" -eq 0 ]; then
    echo "Nothing to clean — all done."
    exit 0
fi

# Safety backup
BACKUP_BRANCH="backup-before-clean-$(date +%Y%m%d-%H%M%S)"
git branch "$BACKUP_BRANCH"
echo "Created backup branch: $BACKUP_BRANCH"
echo "(Delete it later with: git branch -d $BACKUP_BRANCH)"
echo ""

# Rewrite all commits: strip Co-Authored-By: Claude lines
# Also strips any trailing blank lines left over after the removal.
FILTER_SCRIPT='
import sys, re

msg = sys.stdin.read()

# Remove Co-Authored-By: Claude lines
msg = re.sub(r"\nCo-Authored-By: Claude[^\n]*", "", msg)

# Collapse multiple trailing newlines into one
msg = msg.rstrip("\n") + "\n"

sys.stdout.write(msg)
'

git filter-branch -f \
    --msg-filter "python3 -c '$FILTER_SCRIPT'" \
    -- --all

echo ""
echo "════════════════════════════════════════════════════════"
echo " Done. Verify the result:"
echo ""
echo "   git log --oneline -15"
echo "   git show HEAD         (inspect latest commit message)"
echo ""
echo " If correct, push with:"
echo "   git push --force-with-lease origin main"
echo ""
echo " To undo and restore the original history:"
echo "   git checkout $BACKUP_BRANCH"
echo "   git branch -D main"
echo "   git checkout -b main"
echo "   git push --force-with-lease origin main"
echo "════════════════════════════════════════════════════════"
