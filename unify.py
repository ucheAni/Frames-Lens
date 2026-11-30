"""Unify FramesDirect and EyeBuyDirect scraper CSVs for the Streamlit dashboard."""
from pathlib import Path
from datetime import date
import re
import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / 'extracted_data'
OUTPUT = DATA_DIR / 'unified_eyewear.csv'
INPUT_COLUMNS = ['source','brand','name','former_price','current_price','discount','product_link','page']
OUTPUT_COLUMNS = INPUT_COLUMNS + ['discount_pct','savings','on_sale','sold_by_n_sites','scraped_at']
KNOWN_SOURCES = {'framesdirect_data.csv':'framesdirect', 'eyebuydirect_data.csv':'eyebuydirect'}


def clean_text(series):
    return (series.astype('string').str.replace(r'\s+', ' ', regex=True)
            .str.strip().replace('', pd.NA))


def clean_prices(series):
    # Scrapers normally output numeric strings, but tolerate $ and comma formatting.
    values = clean_text(series).str.replace(r'[$,]', '', regex=True)
    return pd.to_numeric(values, errors='coerce').replace([np.inf, -np.inf], np.nan)


def normalise_model(brand, name):
    """Conservative exact-match key: case/space/punctuation and brand-prefix cleanup."""
    b = re.sub(r'[^a-z0-9]', '', str(brand).casefold())
    n = re.sub(r'[^a-z0-9]', '', str(name).casefold())
    if b and n.startswith(b) and len(n) > len(b):
        n = n[len(b):]
    return b + '|' + n


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in DATA_DIR.glob('*_data.csv') if p.name != OUTPUT.name)
    print(f'[discover] Found {len(files)} candidate CSV file(s)')
    frames = []
    for path in files:
        try:
            frame = pd.read_csv(path, dtype={'source':'string','brand':'string','name':'string',
                                             'discount':'string','product_link':'string'})
        except (OSError, UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
            print(f'[skip] {path.name}: cannot read CSV ({exc})')
            continue
        missing = [col for col in INPUT_COLUMNS if col not in frame.columns]
        if missing:
            print(f'[skip] {path.name}: missing columns {missing}')
            continue
        print(f'[load] {path.name}: {len(frame)} row(s)')
        frame = frame[INPUT_COLUMNS].copy()
        for col in ('source','brand','name','discount','product_link'):
            frame[col] = clean_text(frame[col])
        expected_source = KNOWN_SOURCES.get(path.name)
        if expected_source:
            missing_source = frame['source'].isna().sum()
            if missing_source:
                print(f'[repair] {path.name}: filled {missing_source} blank source(s) from filename')
                frame['source'] = frame['source'].fillna(expected_source)
        frame['source'] = frame['source'].str.lower()
        bad_source = frame['source'].isna() | ~frame['source'].isin(['framesdirect','eyebuydirect'])
        if expected_source:
            bad_source |= frame['source'].ne(expected_source).fillna(True)
        if bad_source.any():
            print(f'[filter] {path.name}: removed {bad_source.sum()} unknown/invalid source(s)')
            frame = frame.loc[~bad_source].copy()
        frame['brand'] = frame['brand'].fillna('Unbranded')
        frame['current_price'] = clean_prices(frame['current_price'])
        frame['former_price'] = clean_prices(frame['former_price'])
        page = pd.to_numeric(frame['page'], errors='coerce')
        frame['page'] = page.where(np.isfinite(page) & (page >= 1) & (page % 1 == 0)).astype('Int64')
        missing_name = frame['name'].isna()
        print(f'[filter] {path.name}: dropped {missing_name.sum()} missing-name row(s)')
        frame = frame.loc[~missing_name].copy()
        bad_current = frame['current_price'].isna() | (frame['current_price'] <= 0)
        print(f'[filter] {path.name}: dropped {bad_current.sum()} invalid-current-price row(s)')
        frame = frame.loc[~bad_current].copy()
        frame['product_link'] = frame['product_link'].str.strip()
        missing_link = frame['product_link'].isna() | ~frame['product_link'].str.match(r'^https?://', na=False)
        print(f'[filter] {path.name}: dropped {missing_link.sum()} missing/non-absolute product URL(s)')
        frame = frame.loc[~missing_link].copy()
        frames.append(frame)
    if not frames:
        print('[stop] No valid input data; output not overwritten')
        return 1
    df = pd.concat(frames, ignore_index=True)
    # URLs are the natural key *within* each retailer, not across retailers.
    before = len(df)
    df = df.drop_duplicates(subset=['source','product_link'], keep='first').copy()
    print(f'[dedupe] Removed {before-len(df)} repeated source/URL row(s)')
    if df.empty:
        print('[stop] No usable records; output not overwritten')
        return 1
    # Percentage strings such as "30%" or "30% off".
    discount_text = df['discount'].str.extract(r'(?i)(\d+(?:\.\d+)?)\s*%', expand=False)
    df['discount_pct'] = pd.to_numeric(discount_text, errors='coerce')
    df.loc[~df['discount_pct'].between(0,100), 'discount_pct'] = float('nan')
    bad_former = df['former_price'].notna() & (df['former_price'] <= df['current_price'])
    print(f'[quality] {bad_former.sum()} former price(s) <= current price (flagged in log; not sales)')
    df['on_sale'] = df['former_price'].gt(df['current_price']).fillna(False)
    df['savings'] = (df['former_price'] - df['current_price']).where(df['on_sale']).round(2)
    # When a valid former/current pair exists, use the actual mathematical discount.
    calculated_pct = (100 * df['savings'] / df['former_price']).round(2)
    df['discount_pct'] = calculated_pct.combine_first(df['discount_pct'])
    # Invalid former/current pairs should not inherit misleading discount labels.
    df.loc[bad_former, 'discount_pct'] = float('nan')
    df['match_key'] = [normalise_model(b,n) for b,n in zip(df['brand'],df['name'])]
    df.loc[df['brand'].eq('Unbranded'), 'match_key'] += '|' + df['source'] + '|' + df['product_link']
    df['sold_by_n_sites'] = df.groupby('match_key')['source'].transform('nunique').astype(int)
    # Use one deterministic display label for each matched product, so the
    # unchanged dashboard can pivot on brand and name.
    matched = df['sold_by_n_sites'] > 1
    labels = (df.loc[matched].assign(name_length=lambda x: x['name'].str.len())
              .sort_values(['name_length', 'brand', 'name', 'source'])
              .drop_duplicates('match_key').set_index('match_key'))
    for col in ['brand', 'name']:
        df.loc[matched, col] = df.loc[matched, 'match_key'].map(labels[col])
    df['scraped_at'] = date.today().isoformat()
    df = df[OUTPUT_COLUMNS].sort_values(['source','brand','name','product_link']).reset_index(drop=True)
    df.to_csv(OUTPUT, index=False)
    print(f'[write] {len(df)} row(s), {len(df.columns)} columns -> {OUTPUT}')
    print('[report] Rows per source:')
    print(df['source'].value_counts().to_string())
    print('[report] Null rate by column (%):')
    print((df.isna().mean()*100).round(1).to_string())
    print('[report] Current-price summary:')
    print(df['current_price'].describe().round(2).to_string())
    print(f"[report] On sale: {df['on_sale'].mean()*100:.1f}%")
    print(f"[report] Cross-retailer matched rows: {(df['sold_by_n_sites']>1).sum()}")
    assert df.columns.tolist() == OUTPUT_COLUMNS
    assert df['current_price'].notna().all() and df['name'].notna().all()
    assert not df.duplicated(['source','product_link']).any()
    print('[validate] Output contract and key checks passed')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
