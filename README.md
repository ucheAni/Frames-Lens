# Frames & Lens — Eyewear Data Unifier

## Project Overview

Frames & Lens is a data engineering project designed to consolidate eyewear product data from two online retailers, FramesDirect and EyeBuyDirect, into a single, consistent dataset.

The project addresses inconsistencies in retailer data through an automated data cleaning and transformation pipeline, enabling product discovery, pricing analysis and cross-retailer comparisons through an interactive Streamlit dashboard.

## Project Objectives

- Extract eyewear product data from multiple retailers.
- Standardise inconsistent data formats.
- Handle missing values, invalid records and duplicate listings.
- Identify products available across multiple retailers.
- Generate an analysis-ready dataset.
- Visualise product and pricing information through an interactive dashboard.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Data processing and automation |
| Pandas | Data cleaning and transformation |
| Selenium | Web scraping |
| BeautifulSoup | HTML parsing |
| Streamlit | Interactive dashboard |
| CSV | Data storage and exchange |
| Git & GitHub | Version control |

## Data Pipeline

```text
FramesDirect       EyeBuyDirect
      |                  |
      v                  v
   Raw CSV            Raw CSV
      |                  |
      +--------+---------+
               |
               v
           unify.py
               |
       Data Cleaning
       Standardisation
       Deduplication
       Product Matching
       Data Enrichment
               |
               v
      unified_eyewear.csv
               |
               v
      Streamlit Dashboard
```

## Project Structure

```text
frames-lens/
├── frames.py
├── eyebuy.py
├── unify.py
├── app.py
├── requirements.txt
├── .gitignore
├── README.md
└── extracted_data/
    ├── framesdirect_data.csv
    ├── eyebuydirect_data.csv
    └── unified_eyewear.csv
```

## Data Sources

- [FramesDirect](https://www.framesdirect.com/)
- [EyeBuyDirect](https://www.eyebuydirect.com/)

During data collection, EyeBuyDirect restricted automated browser access. An alternative CSV dataset provided by the course instructor was used to complete the pipeline.

The original scraper scripts and dashboard application remain unchanged.

## Data Cleaning and Transformation

The `unify.py` script performs the following operations:

- Automatically discovers and loads retailer CSV files.
- Validates the input schema.
- Repairs missing retailer source information.
- Standardises text and numeric values.
- Removes records with invalid current prices, missing product names or invalid product links.
- Removes duplicate listings within each retailer.
- Identifies potential cross-retailer matches using normalised brand and product names.
- Standardises matched product labels for consistent dashboard comparisons.
- Calculates additional pricing and product metrics.
- Exports the cleaned dataset to `unified_eyewear.csv`.

## Derived Columns

| Column | Description |
|---|---|
| `discount_pct` | Product discount expressed as a percentage |
| `savings` | Difference between the former and current price for discounted products |
| `on_sale` | Indicates whether the product is currently discounted |
| `sold_by_n_sites` | Number of distinct retailers offering the matched product |
| `scraped_at` | Date the unified dataset was generated |

## Data Quality

The pipeline generates a terminal-based quality summary covering:

- Record counts by retailer.
- Duplicate records removed.
- Missing value percentages.
- Current price statistics.
- Percentage of products on sale.
- Cross-retailer product matches.

Validation checks are also performed to ensure the output conforms to the expected schema and contains usable product records.

## Dashboard

The Streamlit dashboard provides four main sections:

- **Browse:** Explore and filter eyewear products.
- **Cross-retailer:** Compare prices for matched products.
- **Charts:** Analyse pricing and product distributions.
- **Sources:** Explore retailer-level data summaries.

## Installation and Usage

### 1. Create a virtual environment

```bash
python -m venv venv
```

Activate the environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Collect retailer data

Where automated access is permitted, run:

```bash
python frames.py
python eyebuy.py
```

Alternatively, place the supplied retailer CSV files in the `extracted_data` directory.

### 4. Run the data unification pipeline

```bash
python unify.py
```

### 5. Launch the dashboard

```bash
streamlit run app.py
```

## Limitations

- Retailer website changes and access restrictions may affect automated data collection.
- Product matching is based on normalised brand and model names rather than universal product identifiers.
- Prices and discounts represent a snapshot and may change over time.
- The `scraped_at` field records the unification date rather than the original collection timestamp.

## Conclusion

This project demonstrates an end-to-end data engineering workflow, transforming inconsistent retailer datasets into a structured, analysis-ready dataset that supports product exploration and cross-retailer pricing analysis.

---


