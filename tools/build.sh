#!/bin/sh
# build/harmattan-black_<version>_all.deb
set -eu
cd "$(dirname "$0")/.."
cp schwarz.py packaging/opt/harmattan-black/schwarz.py
mkdir -p build
V=$(sed -n 's/^Version: //p' packaging/DEBIAN/control)
python3 -I tools/mkdeb.py packaging "build/harmattan-black_${V}_all.deb"
