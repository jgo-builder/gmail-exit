#!/bin/bash
# usage: tok.sh account file -> moves file into ids/, prints next token and count
acct=$1; f=$2; n=$(ls "${WORKSPACE:-$(cd "$(dirname "$0")/../../.." && pwd)}"/gmail-exit/archive/ids | grep -c "^$acct-")
cp "$f" "${WORKSPACE:-$(cd "$(dirname "$0")/../../.." && pwd)}"/gmail-exit/archive/ids/$acct-$(printf %03d $n).txt
grep -o '"nextPageToken":"[0-9]*"' "$f" || echo DONE
