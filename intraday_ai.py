import yfinance as yf
import time

def fetch_stock_data(ticker, period="1d", interval="1m"):
    """
    Fetch real-time stock data for a given ticker.
    """
    stock = yf.Ticker(ticker)
    data = stock.history(period=period, interval=interval)
    return data

def analyze_intraday(data):
    """
    Analyze stock data for intraday trading using AI logic.
    """
    data['SMA_5'] = data['Close'].rolling(window=5).mean()  # 5-period Simple Moving Average
    data['SMA_20'] = data['Close'].rolling(window=20).mean()  # 20-period Simple Moving Average

    # AI-based decision-making logic
    if data['SMA_5'].iloc[-1] > data['SMA_20'].iloc[-1]:
        return "Buy"
    elif data['SMA_5'].iloc[-1] < data['SMA_20'].iloc[-1]:
        return "Sell"
    else:
        return "Hold"

def filter_stocks(stock_list):
    """
    Filter stocks dynamically based on AI analysis.
    """
    selected_stocks = []
    for stock in stock_list:
        print(f"Filtering {stock}...")
        try:
            data = fetch_stock_data(stock)
            if data.empty:
                print(f"No data found for {stock}. Skipping...")
                continue

            # Analyze stock and decide action
            action = analyze_intraday(data)
            if action in ["Buy", "Sell"]:
                selected_stocks.append((stock, action))
        except Exception as e:
            print(f"Error filtering {stock}: {e}")
    return selected_stocks

def place_order(api, ticker, action, quantity, stop_loss):
    """
    Place an order using the broker's API.
    """
    try:
        if action == "Buy":
            print(f"Placing Buy order for {ticker} with quantity {quantity} and stop-loss {stop_loss}")
            # Replace with broker API call to place a buy order
            # api.place_order(symbol=ticker, side="buy", quantity=quantity, stop_loss=stop_loss)
        elif action == "Sell":
            print(f"Placing Sell order for {ticker} with quantity {quantity} and stop-loss {stop_loss}")
            # Replace with broker API call to place a sell order
            # api.place_order(symbol=ticker, side="sell", quantity=quantity, stop_loss=stop_loss)
    except Exception as e:
        print(f"Error placing order for {ticker}: {e}")

def intraday_trading_bot(stock_list, budget, api):
    """
    AI-based intraday trading bot.
    """
    print("Filtering stocks for intraday trading...")
    selected_stocks = filter_stocks(stock_list)

    for stock, action in selected_stocks:
        print(f"Analyzing {stock} for intraday trading...")
        try:
            data = fetch_stock_data(stock)
            if data.empty:
                print(f"No data found for {stock}. Skipping...")
                continue

            current_price = data['Close'].iloc[-1]
            quantity = int(budget // current_price)  # Calculate how many shares can be bought
            stop_loss = round(current_price * 0.98, 2)  # Set stop-loss at 2% below current price

            if quantity > 0:
                place_order(api, stock, action, quantity, stop_loss)
            else:
                print(f"Insufficient budget for {stock}.")
        except Exception as e:
            print(f"Error analyzing {stock}: {e}")

if __name__ == "__main__":
    # List of Indian stocks to analyze (NSE tickers)
    stock_list = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS"]

    # Budget in INR
    budget = 5000

    # Simulated API object (replace with actual broker API)
    api = None  # Replace with your broker's API client object

    # Start intraday trading bot
    print("Starting AI-based Intraday Trading Bot...\n")
    intraday_trading_bot(stock_list, budget, api)