#!/bin/sh
# Rebuild everything from scratch. Run it with the virtual environment active. Needs network access, the keys in .env, and about three minutes of price downloads.
# The language model step costs a few dollars, so it is left out unless you pass --llm.
set -e
python -m scripts.universe
python -m scripts.prices
python -m scripts.exposure
python -m scripts.abnormal
python -m scripts.placebo
python -m scripts.compare
python -m scripts.regress
python -m scripts.checks
if [ "$1" = "--llm" ]; then
  python -m scripts.business_text
  python -m scripts.llm_rating
fi
python -m scripts.llm_tests
jupyter nbconvert --to notebook --execute --inplace analysis.ipynb
(cd paper && tectonic paper.tex)
python -m scripts.make_site
