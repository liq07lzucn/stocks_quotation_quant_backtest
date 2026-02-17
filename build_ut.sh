#!/bin/bash

set -e

cd "$(dirname "$0")"

PYTHONPATH="${PYTHONPATH}:$(pwd)"
export PYTHONPATH

pip install --break-system-packages -q pytest pandas numpy

pytest tests/ -v --tb=short
