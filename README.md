# Economic data tracker

Commodity prices and US, EU/euro area, UK and China statistics from official sources, as a static website.

- `pipeline/catalog.py`: the list of series. Add a line to add an indicator.
- `pipeline/sources.py`: one download function per publisher. No API keys are needed.
- `pipeline/build.py`: downloads everything and writes `site/data/*.json`.
- `pipeline/moves.py`: lists US shares that moved 3% in a day, 6% in a week or 10% in a month. It needs a free
  Alpha Vantage key in the repository secret `ALPHAVANTAGE_KEY`. Edit `site/data/stocks.json` to change the shares.
  The free key allows 25 requests a day, one per share, so only the US groups are checked and they can hold 25 shares at most.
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

The stocks page uses TradingView's free widgets, whose attribution link must stay. They load in the
reader's browser; no share prices are stored here.

University of Michigan sentiment and Freddie Mac mortgage rates are copyrighted by their owners and
come through FRED. Check the owners' terms before using the site commercially.
