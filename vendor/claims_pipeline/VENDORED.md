# Vendored copy of the claims pipeline

This folder is a copy of `pipeline/` and `contracts/` from the sibling repository
[etl-elt-data-pipeline-testing](https://github.com/K11-Software-Solutions/etl-elt-data-pipeline-testing)
(branch `feature/etl-elt-testing-learning-path`, commit `0fea90f`), copied without changes.

Why a copy and not a dependency: the sibling repo is not a published package, and a copy keeps this
lab runnable offline and in CI with `pip install -r requirements.txt` only.

This lab always builds the warehouse in **clean** mode (no pipeline defects). The planted defects
in this repository are in the AI application (`app/`), not in the data pipeline.
