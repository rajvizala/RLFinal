# Synthetic fixture

From the repository root, run `python3 -B -m reproduction.fixture OUTPUT_DIR` to generate `prices.csv` and `news.csv`. Use a fresh output directory. The generator uses integer arithmetic and the protocol calendar, with no external inputs or packages.

Prices include a synthetic asset and a separately generated synthetic index on every weekday session. The close occurs at 21:00 UTC. Invented headlines are published before, exactly at, and after the close so later feature tests can exercise availability boundaries. Apply the protocol's strict before-close rule when joining news to decisions.

Open the UTF-8 CSVs with `newline=""` and call `read_prices` and `read_news` from `reproduction.fixture`. Price ingestion requires the complete ordered calendar, exact close timestamps and finite positive prices. News ingestion requires canonical UTC timestamps on fixture sessions, chronological order and unique IDs. The fixture models no real market or news source.
