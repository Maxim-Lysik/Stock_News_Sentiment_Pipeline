# Stock_News_Sentiment_Pipeline


An end-to-end Data Engineering pipeline designed to orchestrate the collection of unstructured financial news, perform NLP-driven sentiment transformation, and validate the results through quantitative backtesting across 100+ tickers. 

🛠 Technical Stack
* Language: Python 3.x
* Data Processing: Pandas, NumPy
* NLP & Sentiment: NLTK / VADER (Lexicon-based sentiment analysis)
* Visualization: Matplotlib, Seaborn
* Financial Analysis: Vectorized Backtesting, Statistics (Pearson Correlation)

🚀 Pipeline Architecture
1) Data Ingestion: Automated ingestion of historical news headlines and daily stock prices for S&P 100 components.
2) Transformation (ETL):
   * Text cleaning and preprocessing.Sentiment scoring (Negative/Neutral/Positive) per headline.
   * Aggregation of sentiment scores by trading date and ticker.
3) Cross-Sectional Analysis: Correlation mapping between news sentiment and price returns across different market sectors.
4) Strategy Validation: Long/Short backtesting simulation to quantify the economic utility of the processed data.

📊 Key Insights & Results
* Sector Intelligence: Identified Technology as the most news-sensitive sector ($r \approx 0.088$), while Energy showed near-zero correlation ($r \approx 0.001$).
* Alpha Generation: The sentiment-driven strategy achieved a +2.56% Final Return in the Tech sector simulation.
* Predictive Power: Statistical evidence confirmed that previous-day sentiment serves as a viable leading indicator for intraday price movements.

💡 Conclusion
This project demonstrates a robust engineering approach to handling unstructured data. It proves that a well-architected pipeline can transform "market noise" into structured, actionable financial signals.
