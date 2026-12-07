#!/bin/zsh
# Find a Python that actually has this project's dependencies and run a script
# with it. The default `python3` on this Mac moves around: after an OS update it
# resolved to /usr/bin/python3 3.9.6, which has neither certifi nor yfinance,
# and conda's 3.13 has certifi but not yfinance.
#
#   ./market/run.sh fetch.py
#   ./market/run.sh serve.py
HERE="${0:A:h}"
for P in \
  /Library/Frameworks/Python.framework/Versions/3.12/bin/python3 \
  /opt/homebrew/bin/python3 \
  "$(command -v python3)"; do
  [ -x "$P" ] || continue
  if "$P" -c 'import certifi, yfinance, pandas' >/dev/null 2>&1; then
    export SSL_CERT_FILE="$("$P" -c 'import certifi;print(certifi.where())')"
    export REQUESTS_CA_BUNDLE="$SSL_CERT_FILE"
    exec "$P" "$HERE/${1:-fetch.py}" "${@:2}"
  fi
done
echo "No Python found with certifi + yfinance + pandas installed." >&2
echo "Install them with:  python3 -m pip install certifi yfinance pandas" >&2
exit 1
