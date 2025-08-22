import requests
from sec_api import QueryApi, FullTextSearchApi, RenderApi, XbrlApi
from bs4 import BeautifulSoup
import re
import pandas as pd


class SECDataExtractor:
    def __init__(self, api_key: str, tickers_df: pd.DataFrame):
        self.query_api = QueryApi(api_key=api_key)
        self.full_text_api = FullTextSearchApi(api_key=api_key)
        self.render_api = RenderApi(api_key=api_key)
        self.xbrl_api = XbrlApi(api_key=api_key)
        self.tickers_df = tickers_df


    def get_latest_filings(self, ticker: str, form_types=None, size=5):
        """return last fillings depends on form type """
        form_query = ""
        if form_types:
            form_str = " OR ".join([f'formType:"{ft}"' for ft in form_types])
            form_query = f" AND ({form_str})"

        query = {
            "query": f"ticker:{ticker}{form_query}",
            "from": "0",
            "size": str(size),
            "sort": [{"filedAt": {"order": "desc"}}]
        }
        response = self.query_api.get_filings(query)
        return response.get("filings", [])

    def search_text_in_filings(self, ticker: str, keywords: str, form_types=None,
                               start_date=None, end_date=None, size=5):
        """Keywords search in the filings"""
        params = {
            "query": keywords,
            "page": "1",
            "size": str(size)
        }
        if form_types:
            params["formTypes"] = form_types
        if start_date:
            params["startDate"] = start_date
        if end_date:
            params["endDate"] = end_date

        response = self.full_text_api.get_filings(params)
        return response.get("filings", [])

    def get_xbrl_facts(self, url: str):
        xbrl_json = self.xbrl_api.xbrl_to_json(
            htm_url=url
        )
        return xbrl_json

    def process(self):
        edgar_data = []
        for i in self.tickers_df.to_dict(orient='records')[0:20]:
            ticker = i['ticker']
            # last 10-K and 10-Q
            filings = extractor.get_latest_filings(ticker, form_types=["10-K", "10-Q"])

            xbrl_facts = extractor.get_xbrl_facts(url=filings[0]['linkToFilingDetails'])
            for subrow in xbrl_facts['StatementsOfIncome'].get('GrossProfit', []):
                if subrow.get('period', {}).get('instant'):
                    subrow['period']['startDate'] = subrow['period']['instant']
                    subrow['period']['endDate'] = subrow['period']['instant']
                edgar_data.append({'ticker': ticker, 'metric_type': 'GrossProfit', 'value': subrow['value'], 'startDate': subrow['period']['startDate'], 'endValue': subrow['period']['endDate']})
            for subrow in xbrl_facts['StatementsOfIncome'].get('ResearchAndDevelopmentExpense', []):
                if subrow.get('period', {}).get('instant'):
                    subrow['period']['startDate'] = subrow['period']['instant']
                    subrow['period']['endDate'] = subrow['period']['instant']
                edgar_data.append({'ticker': ticker, 'metric_type': 'ResearchAndDevelopmentExpense', 'value': subrow['value'], 'startDate': subrow['period']['startDate'], 'endValue': subrow['period']['endDate']})
            for subrow in xbrl_facts['BalanceSheets'].get('CashAndCashEquivalentsAtCarryingValue', {}):
                if subrow.get('period', {}).get('instant'):
                    subrow['period']['startDate'] = subrow['period']['instant']
                    subrow['period']['endDate'] = subrow['period']['instant']
                edgar_data.append({'ticker': ticker, 'metric_type': 'CashAndCashEquivalentsAtCarryingValue', 'value': subrow['value'], 'startDate': subrow['period']['startDate'], 'endValue': subrow['period']['endDate']})
            for subrow in xbrl_facts['StatementsOfCashFlows'].get('NetIncomeLoss', []):
                if subrow.get('period', {}).get('instant'):
                    subrow['period']['startDate'] = subrow['period']['instant']
                    subrow['period']['endDate'] = subrow['period']['instant']
                edgar_data.append({'ticker': ticker, 'metric_type': 'NetIncomeLoss', 'value': subrow['value'], 'startDate': subrow['period']['startDate'], 'endValue': subrow['period']['endDate']})
            for subrow in xbrl_facts['StatementsOfCashFlows'].get('ShareBasedCompensation', []):
                if subrow.get('period', {}).get('instant'):
                    subrow['period']['startDate'] = subrow['period']['instant']
                    subrow['period']['endDate'] = subrow['period']['instant']
                edgar_data.append({'ticker': ticker, 'metric_type': 'ShareBasedCompensation', 'value': subrow['value'], 'startDate': subrow['period']['startDate'], 'endValue': subrow['period']['endDate']})
            for subrow in xbrl_facts['StatementsOfCashFlows'].get('CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents', []):
                if subrow.get('period', {}).get('instant'):
                    subrow['period']['startDate'] = subrow['period']['instant']
                    subrow['period']['endDate'] = subrow['period']['instant']
                edgar_data.append({'ticker': ticker, 'metric_type': 'ShareBasedCompensation', 'value': subrow['value'], 'startDate': subrow['period']['startDate'], 'endValue': subrow['period']['endDate']})

        edgar_data_df = pd.DataFrame(edgar_data)
        return edgar_data_df

