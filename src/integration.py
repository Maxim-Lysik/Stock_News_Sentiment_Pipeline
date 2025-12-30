
# --- Full-Scale Data Integration ---

# 2. Set your paths to the FULL files
folder_path = r'E:\programming_projects\Data_engineering_project1' # Adjust if folder changed
news_file = os.path.join(folder_path, 'fact_news_sentiment.csv')
prices_file = os.path.join(folder_path, 'fact_prices_top_100_cleaned.csv')
output_file = os.path.join(folder_path, 'FINAL_MASTER_DATA_ALL_TICKERS.csv')

print("Starting FULL SCALE processing...")

# 3. Load full data with encoding protection
def load_csv(path):
    try:
        return pd.read_csv(path, encoding='utf-8')
    except UnicodeDecodeError:
        print(f"UTF-8 failed for {os.path.basename(path)}, trying latin1...")
        return pd.read_csv(path, encoding='latin1')

df_news = load_csv(news_file)
df_prices = load_csv(prices_file)

# Clean column headers
df_news.columns = df_news.columns.str.strip()
df_prices.columns = df_prices.columns.str.strip()

# 4. Sentiment Analysis (Full scale)
sia = SentimentIntensityAnalyzer()
print(f"Analyzing sentiment for {len(df_news)} headlines. This will take some time...")

# Optimization: ensure 'title' is treated as string
df_news['sentiment_score'] = df_news['title'].astype(str).apply(lambda x: sia.polarity_scores(x)['compound'])

# 5. Date and Ticker Normalization
print("Normalizing dates...")
df_news['date'] = pd.to_datetime(df_news['date']).dt.date
df_prices['trading_date'] = pd.to_datetime(df_prices['trading_date']).dt.date

# 6. Daily Aggregation (The Core Step)
# This collapses thousands of headlines per month into daily ticker averages
print("Aggregating daily sentiment...")
daily_news = df_news.groupby(['ticker', 'date']).agg(
    avg_sentiment=('sentiment_score', 'mean'),
    news_volume=('title', 'count')
).reset_index()

# 7. Final Master Merge
print(f"Merging {len(df_prices)} price rows with aggregated sentiment data...")
master_table = df_prices.merge(
    daily_news, 
    left_on=['ticker', 'trading_date'], 
    right_on=['ticker', 'date'], 
    how='left'
)

# 8. Handling Gaps (Fill non-news days with 0)
master_table['avg_sentiment'] = master_table['avg_sentiment'].fillna(0)
master_table['news_volume'] = master_table['news_volume'].fillna(0)

# Cleanup redundant column
if 'date' in master_table.columns:
    master_table.drop(columns=['date'], inplace=True)

# 9. Save the huge result
print(f"Saving FINAL dataset to {output_file}...")
master_table.to_csv(output_file, index=False)

print("--- FULL PROCESSING COMPLETE ---")
print(f"Total rows in Master Table: {len(master_table)}")
print(master_table.head())


