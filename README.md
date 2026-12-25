# Economic data tracker

Commodity prices and US, EU/euro area and UK statistics from official sources, as a static website.

- `pipeline/catalog.py`: the list of series. Add a line to add an indicator.
- `pipeline/sources.py`: one download function per publisher. No API keys are needed.
- `pipeline/build.py`: downloads everything and writes `site/data/*.json`.
- `site/`: the website, plain HTML, CSS and JavaScript with no build step.
- `.github/workflows/update.yml`: refreshes the data three times each weekday and publishes to GitHub Pages.

## Run it

    pip install -r pipeline/requirements.txt
    python pipeline/build.py
    python -m http.server -d site 8000

Then open http://localhost:8000. If a source is down, its series keep their last good figures.

## Put it online

In the repository settings, under Pages, set the source to "GitHub Actions", then run the workflow once.

## Terms

University of Michigan sentiment and Freddie Mac mortgage rates are copyrighted by their owners and
come through FRED. Check the owners' terms before using the site commercially.
