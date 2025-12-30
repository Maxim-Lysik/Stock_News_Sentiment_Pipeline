
# --- DATA ANALYSIS ---


# 1. Load your final dataset
file_path = r'E:\programming_projects\Data_engineering_project1\FINAL_MASTER_DATA_ALL_TICKERS.csv'
df = pd.read_csv(file_path)

# 2. Calculate Daily Returns for each ticker
# We need to see how PRICE CHANGE correlates with sentiment
df['price_return'] = df.groupby('ticker')['close_price'].pct_change()

# 3. Filter out rows with 0 news (to see the impact of active news days)
df_active = df[df['news_volume'] > 0].copy()

# 4. Calculate correlation for each ticker
correlations = []
for ticker in df_active['ticker'].unique():
    ticker_data = df_active[df_active['ticker'] == ticker]
    if len(ticker_data) > 10:  # Only if we have enough data points
        corr = ticker_data['avg_sentiment'].corr(ticker_data['price_return'])
        correlations.append({'ticker': ticker, 'correlation': corr})

# 5. Convert to DataFrame and sort
corr_df = pd.DataFrame(correlations).sort_values(by='correlation', ascending=False)

print("Top 10 Tickers with POSITIVE Correlation (Price goes up with Good News):")
print(corr_df.head(10))

print("\nTop 10 Tickers with NEGATIVE Correlation (Price drops despite Good News - Anomalies):")
print(corr_df.tail(10))

# 6. Visualize the overall correlation matrix for the whole dataset
plt.figure(figsize=(10, 8))
correlation_matrix = df_active[['price_return', 'avg_sentiment', 'news_volume', 'trading_volume']].corr()
sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', fmt=".2f")
plt.title('Overall Market Correlation: Sentiment vs Market Metrics')
plt.show()


# --- PREDICTIVE TEST ---

# 1. Load the finalized dataset
file_path = r'E:\programming_projects\Data_engineering_project1\FINAL_MASTER_DATA_ALL_TICKERS.csv'
df = pd.read_csv(file_path)

# 2. Calculate daily returns and lagged sentiment per ticker
# Compute percentage change in closing price
df['price_return'] = df.groupby('ticker')['close_price'].pct_change()

# Shift sentiment score by 1 day: 'sentiment_lag1' represents YESTERDAY'S news
df['sentiment_lag1'] = df.groupby('ticker')['avg_sentiment'].shift(1)

# 3. Data Filtering
# Keep only days where news existed yesterday and remove rows with missing values (NaN)
df_lag = df[df['sentiment_lag1'] != 0].dropna(subset=['price_return', 'sentiment_lag1'])

# 4. Calculate Lagged Correlation: "Yesterday's Sentiment -> Today's Price Movement"
lag_correlations = []

for ticker in df_lag['ticker'].unique():
    ticker_data = df_lag[df_lag['ticker'] == ticker]
    # Ensure there are enough data points (at least 20) for statistical significance
    if len(ticker_data) > 20:
        corr = ticker_data['sentiment_lag1'].corr(ticker_data['price_return'])
        lag_correlations.append({'ticker': ticker, 'lag_correlation': corr})

# 5. Convert results to DataFrame and sort by correlation strength
lag_corr_df = pd.DataFrame(lag_correlations).sort_values(by='lag_correlation', ascending=False)

# Display Top 10 tickers where yesterday's news has the strongest impact on today's price
print("Top 10 Tickers: News YESTERDAY -> Price TODAY:")
print(lag_corr_df.head(10))



# --- Sector Intelligence & Market Sensitivity ---


# 1. Load data
file_path = r'E:\programming_projects\Data_engineering_project1\FINAL_MASTER_DATA_ALL_TICKERS.csv'
df = pd.read_csv(file_path)

# 2. Filter for Technology Sector only
tech_tickers = ['AAPL', 'MSFT', 'NVDA', 'GOOGL', 'CRM', 'INTC']
df_tech = df[df['ticker'].isin(tech_tickers)].copy()

# 3. Prepare Strategy: Use YESTERDAY'S sentiment to trade TODAY
df_tech['prev_sentiment'] = df_tech.groupby('ticker')['avg_sentiment'].shift(1)
# Daily return from Open to Close (Intraday trading)
df_tech['day_return'] = (df_tech['close_price'] - df_tech['open_price']) / df_tech['open_price']

# 4. Define Trading Rule: 
# If prev_sentiment > 0.2 (Optimism) -> Buy
# If prev_sentiment < -0.2 (Pessimism) -> Sell (Short)
def trade_logic(s):
    if s > 0.2: return 1   # Long position
    elif s < -0.2: return -1 # Short position
    else: return 0         # Stay in cash

df_tech['signal'] = df_tech['prev_sentiment'].apply(trade_logic)
df_tech['strategy_return'] = df_tech['signal'] * df_tech['day_return']

# 5. Calculate Cumulative Growth
# We group by date to see the performance of a 'Tech Portfolio'
daily_perf = df_tech.groupby('trading_date')['strategy_return'].mean()
cumulative_growth = (1 + daily_perf).cumprod()

# 6. Plot the results
plt.figure(figsize=(12, 6))
cumulative_growth.plot(color='green', linewidth=2)
plt.axhline(y=1, color='red', linestyle='--') # Baseline (No profit/loss)
plt.title('Sentiment-Driven Strategy: Cumulative Returns (Tech Sector)')
plt.xlabel('Date')
plt.ylabel('Growth Multiplier (1.0 = Start)')
plt.grid(True)
plt.show()

print(f"Final Return: {round((cumulative_growth.iloc[-1] - 1) * 100, 2)}%")
