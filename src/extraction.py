# --- STEP 1:  Collecting 5 Years of Global News ---



# Configuration
METADATA_FILE = 'dim_ticker_metadata.csv'
OUTPUT_FILE = 'fact_news_sentiment.csv'
START_DATE = "2020-01-01"
END_DATE = "2025-12-28"

# 1. Initialize GDELT
gd = GdeltDoc()

# 2. Load the ticker list
dim_metadata = pd.read_csv(METADATA_FILE)

# 3. Check for existing progress (Checkpointing)
processed_tickers = []
if os.path.exists(OUTPUT_FILE):
    existing_df = pd.read_csv(OUTPUT_FILE, usecols=['ticker'])
    processed_tickers = existing_df['ticker'].unique().tolist()
    print(f"Resume mode: {len(processed_tickers)} tickers already processed. Skipping...")

# 4. Generate monthly intervals
date_range = pd.date_range(start=START_DATE, end=END_DATE, freq='MS')
months = [(d.strftime('%Y-%m-%d'), (d + pd.offsets.MonthEnd(0)).strftime('%Y-%m-%d')) for d in date_range]

# 5. Main Loop
for index, row in dim_metadata.iterrows():
    ticker = row['ticker']
    keyword = row['full_name']
    
    # Skip if already in the file
    if ticker in processed_tickers:
        continue
        
    print(f"\n>>> Fetching data for: {ticker} ({keyword})")
    
    for start, end in months:
        # Define filters for English news
        f = Filters(
            keyword=keyword,
            start_date=start,
            end_date=end,
            language="english"
        )
        
        try:
            # Search articles
            articles = gd.article_search(f)
            
            if not articles.empty:
                # Data Transformation
                articles['ticker'] = ticker
                articles['date'] = pd.to_datetime(articles['seendate']).dt.date
                
                # Selecting required columns
                df_to_save = articles[['ticker', 'date', 'title', 'url', 'sourcecountry']]
                
                # Append Mode logic
                file_exists = os.path.isfile(OUTPUT_FILE)
                df_to_save.to_csv(OUTPUT_FILE, mode='a', index=False, header=not file_exists)
                
                print(f"  [OK] {start} to {end}: {len(articles)} articles added.")
            else:
                print(f"  [Empty] No news for {start}")
                
            # Rate limiting to prevent API bans
            time.sleep(3.5)
            
        except Exception as e:
            print(f"  [Error] Failed at {start} for {ticker}: {e}")
            # If rate limited, sleep longer
            if "429" in str(e):
                print("Rate limit reached. Cooling down for 60 seconds...")
                time.sleep(60)
            continue

print(f"\nMission Accomplished! Data saved to {OUTPUT_FILE}")