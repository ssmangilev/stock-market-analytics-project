import numpy as np
import pandas as pd

#Fin Data Sources
from src.get_sec_data import SECDataExtractor
import yfinance as yf
import pandas_datareader as pdr

#Data viz
import plotly.graph_objs as go
import plotly.express as px

import time
from datetime import date
import os
import requests

from tqdm import tqdm

from get_talib_data import get_all_talib_data

SEC_API_KEY = os.getenv('SEC_API_KEY')

iwm_url = "https://www.ishares.com/us/products/239710/ishares-russell-2000-etf/1467271812596.ajax?fileType=csv&fileName=IWM_holdings&dataType=fund"


end = date.today()
print(f'Year = {end.year}; month= {end.month}; day={end.day}')

start = date(year=end.year-70, month=end.month, day=end.day)
print(f'Period for indexes: {start} to {end} ')


def get_growth_df(df:pd.DataFrame, prefix:str)->pd.DataFrame:
    for i in [1,3,7,30,90,365]:
        df['growth_'+prefix+'_'+str(i)+'d'] = df['Close'] / df['Close'].shift(i)
        GROWTH_KEYS = [k for k in df.keys() if k.startswith('growth')]
    return df[GROWTH_KEYS]



def get_ticker_yfinance_df_to_merge(ticker: str, prefix: str, get_growth: bool = True) -> pd.DataFrame:
    ticker_obj = yf.Ticker(ticker)
    ticker_daily = ticker_obj.history(period="max", interval="id")
    ticker_to_merge = get_growth_df(ticker_daily, prefix)
    return ticker_to_merge


def get_fred_data(indicator: str) -> pd.DataFrame:
    df = pdr.DataReader(indicator, 'fred', start)
    return df


def find_ticker(company_name, delay=1.0):
    url = "https://query1.finance.yahoo.com/v1/finance/search"
    params = {"q": company_name, "quotes_count": 1, "news_count": 0}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/115.0.0.0 Safari/537.36"
    }

    r = requests.get(url, params=params, headers=headers)
    time.sleep(delay)  # wait before the next request

    if r.status_code == 200:
        data = r.json()
        if data["quotes"]:
            return data["quotes"][0]["symbol"]
    else:
        print(f"HTTP {r.status_code} error for {company_name}")
    return None


def get_history_prices(tickers: pd.DataFrame) -> pd.DataFrame:
    stocks_df = pd.DataFrame({'A' : []})

    for i,el in tqdm(enumerate(tickers.to_dict(orient='records')[0:20])):
        ticker = el['ticker']
        if ticker is None:
            continue
        print(i,ticker)

  # Work with stock prices
        ticker_obj = yf.Ticker(ticker)

  # historyPrices = yf.download(tickers = ticker,
  #                    period = "max",
  #                    interval = "1d")
        historyPrices = ticker_obj.history(period = "max",
                                           interval = "1d")

  # generate features for historical prices, and what we want to predict
        historyPrices['Ticker'] = ticker
        if hasattr(historyPrices.index, 'year'):
            historyPrices['Year']= historyPrices.index.year
            historyPrices['Month'] = historyPrices.index.month
            historyPrices['Weekday'] = historyPrices.index.weekday
            historyPrices['Date'] = historyPrices.index.date
        else:
            continue

  # historical returns
        for i in [1,3,7,30,90,365]:
            historyPrices['growth_'+str(i)+'d'] = historyPrices['Close'] / historyPrices['Close'].shift(i)
        historyPrices['growth_future_30d'] = historyPrices['Close'].shift(-30) / historyPrices['Close']

  # Technical indicators
  # SimpleMovingAverage 10 days and 20 days
        historyPrices['SMA10']= historyPrices['Close'].rolling(10).mean()
        historyPrices['SMA20']= historyPrices['Close'].rolling(20).mean()
        historyPrices['growing_moving_average'] = np.where(historyPrices['SMA10'] > historyPrices['SMA20'], 1, 0)
        historyPrices['high_minus_low_relative'] = (historyPrices.High - historyPrices.Low) / historyPrices['Close']

  # 30d rolling volatility : https://ycharts.com/glossary/terms/rolling_vol_30
        historyPrices['volatility'] =   historyPrices['Close'].rolling(30).std() * np.sqrt(252)

  # what we want to predict
        historyPrices['is_positive_growth_30d_future'] = np.where(historyPrices['growth_future_30d'] > 1, 1, 0)

  # sleep 0.5 sec between downloads - not to overload the API server
        time.sleep(0.5)


        if stocks_df.empty:
            stocks_df = historyPrices
        else:
            stocks_df = pd.concat([stocks_df, historyPrices], ignore_index=True)
    return stocks_df


def process_tickers_data(ticker_names: list[str], tickers_df: pd.DataFrame):
    names_with_tickers = []
    for name in tqdm(ticker_names):
        ticker = find_ticker(name)
        names_with_tickers.append({'name': name, 'ticker': ticker})
    company_tickers_df = pd.DataFrame(names_with_tickers)
    company_tickers_df = company_tickers_df.dropna()
    stocks_df = get_history_prices(company_tickers_df)
    return stocks_df, names_with_tickers


def merge_two_dataframes(df1: pd.DataFrame, df2: pd.DataFrame,
                         how: str = 'left', left_on: str = 'Date',
                         right_index: bool = True, validate: str = "many_to_one",
                         df2_drop_tz: bool = True) -> pd.DataFrame:
    if df2_drop_tz:
        df2.index = df2.index.tz_localize(None)
    merged_df = df1.merge(df2, how=how, left_on=left_on, right_index=right_index, validate=validate)
    return merged_df
    
    


def main():
    dax_daily_to_merge = get_ticker_yfinance_df_to_merge('^GDAXI', 'dax')
    rut_to_merge = get_ticker_yfinance_df_to_merge("^RUT", 'rut')
    snp500_to_merge = get_ticker_yfinance_df_to_merge('^GSPC', 'snp500')
    dji_daily_to_merge = get_ticker_yfinance_df_to_merge('^DJI', 'dji')
    epi_etf_daily_to_merge = get_ticker_yfinance_df_to_merge('EPI', 'epi')
    vix_to_merge = get_ticker_yfinance_df_to_merge('^VIX', 'vix', get_growth=False)
    vix_to_merge = vix_to_merge['Close']
    gold_to_merge = get_ticker_yfinance_df_to_merge('GC=F', 'gold')
    crude_oil_to_merge = get_ticker_yfinance_df_to_merge('CL=F', 'wti_oil')
    brent_oil_to_merge = get_ticker_yfinance_df_to_merge('BZ=F', 'brent_oil')
    btc_usd_to_merge = get_ticker_yfinance_df_to_merge('BTC-USD', 'btc_usd')
    gdppot = get_fred_data("GDPPOT")
    gdppot['gdppot_us_yoy'] = gdppot.GDPPOT/gdppot.GDPPOT.shift(4)-1
    gdppot['gdppot_us_qoq'] = gdppot.GDPPOT/gdppot.GDPPOT.shift(1)-1
    gdppot_to_merge = gdppot[['gdppot_us_yoy','gdppot_us_qoq']]
    cpilfesl = get_fred_data("CPILFESL")
    cpilfesl['cpi_core_yoy'] = cpilfesl.CPILFESL/cpilfesl.CPILFESL.shift(12)-1
    cpilfesl['cpi_core_mom'] = cpilfesl.CPILFESL/cpilfesl.CPILFESL.shift(1)-1
    cpilfesl_to_merge = cpilfesl[['cpi_core_yoy','cpi_core_mom']]
    fedfunds = get_fred_data("FEDFUNDS")
    dgs1 = get_fred_data("DGS1")    
    dgs5 = get_fred_data("DGS5")
    dgs10 = get_fred_data("DGS10")
    df_tickers = pd.read_csv(iwm_url, skiprows=9)  # Skip metadata rows
    rut_company_names = list(df_tickers['Name'])
    stocks_df, rut_company_names_with_tickers = process_tickers_data(rut_company_names, df_tickers)
    rut_company_tickers_df = pd.DataFrame(rut_company_names_with_tickers)
    merged_df_with_tech_ind = get_all_talib_data(stocks_df)
    extractor = SECDataExtractor(SEC_API_KEY, rut_company_tickers_df)
    edgar_data_df = extractor.process()
    merged_df_with_tech_ind['Date'] = pd.to_datetime(merged_df_with_tech_ind['Date']).dt.tz_localize(None)
    dax_daily_to_merge.index = dax_daily_to_merge.index.tz_localize(None)
    m2 = pd.merge(merged_df_with_tech_ind,
        dax_daily_to_merge,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )
    snp500_to_merge.index = snp500_to_merge.index.tz_localize(None)
    m3 = pd.merge(m2,
        snp500_to_merge,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )
    dji_daily_to_merge.index = dji_daily_to_merge.index.tz_localize(None)
    m4 = pd.merge(m3,
        dji_daily_to_merge,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )
    epi_etf_daily_to_merge.index = epi_etf_daily_to_merge.index.tz_localize(None)

    m5 = pd.merge(
        m4,
        epi_etf_daily_to_merge,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )
    m5['Quarter'] = m5['Date'].dt.to_period('Q').dt.to_timestamp()
    m6 = pd.merge(m5,
        gdppot_to_merge,
        how='left',
        left_on='Quarter',
        right_index=True,
        validate = "many_to_one"
    )
    m6['Month'] = m6['Date'].dt.to_period('M').dt.to_timestamp()

    m7 = pd.merge(m6,
        cpilfesl_to_merge,
        how='left',
        left_on='Month',
        right_index=True,
        validate = "many_to_one"
    )

    fields_to_fill = ['cpi_core_yoy',	'cpi_core_mom']
    # Fill missing values in selected fields with the last defined value
    for field in fields_to_fill:
        m7[field] = m7[field].ffill()
    m8 = pd.merge(m7,
        fedfunds,
        how='left',
        left_on='Month',
        right_index=True,
        validate = "many_to_one"
    )
    fields_to_fill = ['FEDFUNDS']
    # Fill missing values in selected fields with the last defined value
    for field in fields_to_fill:
        m8[field] = m8[field].ffill()
    m9 = pd.merge(m8,
        dgs1,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )
    m10 = pd.merge(m9,
        dgs5,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )
    m11 = pd.merge(m10,
        dgs10,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )
    vix_to_merge.index = vix_to_merge.index.tz_localize(None)
    m12 = pd.merge(m11,
        vix_to_merge,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )

    gold_to_merge.index = gold_to_merge.index.tz_localize(None)

    m13 = pd.merge(m12,
        gold_to_merge,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )
    crude_oil_to_merge.index = crude_oil_to_merge.index.tz_localize(None)

    m14 = pd.merge(m13,
        crude_oil_to_merge,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )

    brent_oil_to_merge.index = brent_oil_to_merge.index.tz_localize(None)
    m15 = pd.merge(m14,
        brent_oil_to_merge,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )
    btc_usd_to_merge.index = btc_usd_to_merge.index.tz_localize(None)
    m16 = pd.merge(m15,
        btc_usd_to_merge,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )
    rut_to_merge.index = rut_to_merge.index.tz_localize(None)
    merged_df_with_tech_ind['Date'] = merged_df_with_tech_ind['Date'].dt.tz_localize(None)
    m17 = pd.merge(m16,
        rut_to_merge,
        how='left',
        left_on='Date',
        right_index=True,
        validate = "many_to_one"
    )
    m18 = m17.merge(edgar_data_df, how='left', left_on='Ticker', right_on='ticker')
    df_full = m18
    return df_full

