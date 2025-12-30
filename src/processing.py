# --- STEP 1: FUNCTION TO FETCH ALL S&P 500 TICKERS ---



def get_all_sp500_tickers():
    print("1/3 Collecting S&P 500 base list...")
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    headers = {"User-Agent": "Mozilla/5.0"}
    
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, 'html.parser')
    table = soup.find('table', {'id': 'constituents'})
    
    tickers = []
    for row in table.find_all('tr')[1:]:
        cols = row.find_all('td')
        if len(cols) > 0:
            # Extract ticker from the first column and format for Yahoo Finance
            ticker = cols[0].text.strip().replace('.', '-')
            tickers.append(ticker)
    return tickers

# --- STEP 1.2: FUNCTION TO SELECT TOP 100 BY MARKET CAP ---
def get_top_100_by_cap(full_list):
    print(f"2/3 Checking market cap for {len(full_list)} companies. This will take a few minutes...")
    caps = []
    
    for t in full_list:
        try:
            ticker_obj = yf.Ticker(t)
            # Retrieve the Market Capitalization
            m_cap = ticker_obj.info.get('marketCap', 0)
            caps.append({'ticker': t, 'marketCap': m_cap})
        except:
            # Skip tickers that return errors
            continue
            
    # Convert to DataFrame, sort descending, and take the top 100
    df_caps = pd.DataFrame(caps)
    top_100_df = df_caps.sort_values(by='marketCap', ascending=False).head(100)
    return top_100_df['ticker'].tolist()

# --- STEP 1.3: RUN PIPELINE ---
try:
    # 1. Fetch the raw list of all constituents
    raw_list = get_all_sp500_tickers()
    
    # 2. Filter to get the 100 largest companies by market cap
    top_100_tickers = get_top_100_by_cap(raw_list)
    
    # 3. Output the final result
    print("\n--- RESULT: TOP 100 LARGEST TICKERS ---")
    print(top_100_tickers)
    
    # Save the list to a file for persistence
    with open('top_100_heavy_tickers.txt', 'w') as f:
        f.write('\n'.join(top_100_tickers))
    print("\nList successfully saved to 'top_100_heavy_tickers.txt'")

except Exception as e:
    print(f"An error occurred: {e}")





# --- STEP 2: LOAD TICKERS FROM FILE ---





file_path = 'top_100_heavy_tickers.txt'

if os.path.exists(file_path):
    with open(file_path, 'r') as f:
        # Load tickers, strip whitespace, and ignore empty lines
        top_100_list = [line.strip() for line in f if line.strip()]
    print(f"Loaded {len(top_100_list)} tickers.")
else:
    print(f"Error: File {file_path} not found!")
    top_100_list = []

# --- STEP 2.1: DATA DOWNLOAD LOOP WITH RENAMING ---
all_data = []
batch_size = 10 

if top_100_list:
    print(f"Starting download for {len(top_100_list)} companies...")

    for i in range(0, len(top_100_list), batch_size):
        batch = top_100_list[i : i + batch_size]
        print(f"Downloading batch: {batch}")
        
        try:
            # Download data (actions=True is kept for dividends data)
            raw_data = yf.download(batch, start="2020-01-01", end="2025-12-28", group_by='ticker', actions=True, progress=False)
            
            for ticker in batch:
                if ticker in raw_data.columns.get_level_values(0):
                    df_t = raw_data[ticker].copy()
                    
                    # 1. Remove stock_splits column if it exists
                    if 'Stock Splits' in df_t.columns:
                        df_t = df_t.drop(columns=['Stock Splits'])
                    
                    # 2. Mapping names (Old Name -> Readable Name)
                    # Using Adj Close as the primary price reference
                    name_map = {
                        'Open': 'open_price',
                        'High': 'highest_price',
                        'Low': 'lowest_price',
                        'Close': 'close_price',
                        'Adj Close': 'adj_close_price',
                        'Volume': 'trading_volume',
                        'Dividends': 'dividends_paid'
                    }
                    
                    # Rename only columns that are actually present in the data
                    existing_map = {k: v for k, v in name_map.items() if k in df_t.columns}
                    df_t = df_t.rename(columns=existing_map)
                    
                    # 3. Final cleanup and formatting
                    df_t = df_t.reset_index()
                    df_t.columns = [c.lower() for c in df_t.columns] # Convert all to lowercase for database compatibility
                    df_t['ticker'] = ticker
                    
                    all_data.append(df_t)
                    
        except Exception as e:
            print(f"Error in batch {batch}: {e}")
        
        # Throttling to respect API limits
        time.sleep(1.5)

    # --- STEP 2.3: CONSOLIDATION ---
    if all_data:
        fact_prices_final = pd.concat(all_data, ignore_index=True)
        
        # Rename the system date column to a more descriptive name
        if 'date' in fact_prices_final.columns:
            fact_prices_final = fact_prices_final.rename(columns={'date': 'trading_date'})
            
        print(f"Successfully collected {len(fact_prices_final)} rows!")
        print(f"New columns: {list(fact_prices_final.columns)}")
        
        # Save the final cleaned Fact Table
        fact_prices_final.to_csv('fact_prices_top_100.csv', index=False)
    else:
        print("No data collected.")




# --- STEP 3: ETL CLEANING PROCESS ---


        # Load the file (ensure it is in the same directory)
        fact_prices_final = pd.read_csv('fact_prices_top_100.csv')


        # 1. Convert date to the correct datetime format
        fact_prices_final['trading_date'] = pd.to_datetime(fact_prices_final['trading_date'])

        # 2. Sort data (alphabetically by ticker, then chronologically by date)
        fact_prices_final = fact_prices_final.sort_values(by=['ticker', 'trading_date'])

        # 3. Fill missing dividend values with zeros
        fact_prices_final['dividends_paid'] = fact_prices_final['dividends_paid'].fillna(0.0)

        # 4. Remove rows without price data (weekends and holidays)
        fact_prices_final = fact_prices_final.dropna(subset=['close_price'])

        # 5. Optimize data types for memory management
        fact_prices_final = fact_prices_final.astype({
            'ticker': 'category',
            'open_price': 'float32',
            'highest_price': 'float32',
            'lowest_price': 'float32',
            'close_price': 'float32',
            'trading_volume': 'int64'
        })

        # --- EXPORT TO A SEPARATE TABLE ---
        output_filename = 'fact_prices_top_100_cleaned.csv'
        fact_prices_final.to_csv(output_filename, index=False)

        print(f"Cleaning complete!")
        print(f"Processed data saved to: {output_filename}")
        print(f"Total rows: {len(fact_prices_final)}")




# --- STEP 4: TICKER METADATA---

    def create_ticker_metadata(tickers_subset):
        print("Fetching metadata from Wikipedia...")
        url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
        headers = {"User-Agent": "Mozilla/5.0"}
        
        response = requests.get(url, headers=headers)
        soup = BeautifulSoup(response.text, 'html.parser')
        table = soup.find('table', {'id': 'constituents'})
        
        metadata = []
        
        # Parse the table: extract Ticker and Company Name
        for row in table.find_all('tr')[1:]:
            cols = row.find_all('td')
            if len(cols) > 0:
                ticker = cols[0].text.strip().replace('.', '-')
                full_name = cols[1].text.strip()
                
                # Keep only the companies present in our Top 100 list
                if ticker in tickers_subset:
                    # Generate keywords for news/social media scraping
                    # Clean the name by removing "Inc.", "Corp.", etc., for better search results
                    clean_name = full_name.replace('Inc.', '').replace('Corp.', '').replace(', Inc.', '').strip()
                    keywords = f"{ticker}, {clean_name}, {ticker} stock"
                    
                    metadata.append({
                        'ticker': ticker,
                        'full_name': full_name,
                        'search_keywords': keywords
                    })
        
        return pd.DataFrame(metadata)

    # --- EXECUTION ---
    # Load your tickers from the file created previously
    with open('top_100_heavy_tickers.txt', 'r') as f:
        my_top_100 = [line.strip() for line in f if line.strip()]

    # Create the dimension table (Metadata)
    dim_ticker = create_ticker_metadata(my_top_100)

    # Save as a separate metadata/dimension table
    dim_ticker.to_csv('dim_ticker_metadata.csv', index=False)
    print("Metadata table 'dim_ticker_metadata.csv' created successfully!")
    print(dim_ticker.head())