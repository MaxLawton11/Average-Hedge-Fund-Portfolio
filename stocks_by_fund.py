from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import pandas as pd
import time
from tqdm import tqdm


with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context()
    context.clear_cookies()

    def getHoldings(name, url) :
        page=context.new_page()
        page.goto(url)

        time.sleep(2)

        page.get_by_role("tab", name="Holdings", exact=True).click()


        time.sleep(2)


        # Parse HTML
        soup = BeautifulSoup(page.query_selector_all("tbody")[-1].inner_html(), "html.parser")

        # Extract rows
        rows = []
        for tr in soup.find_all("tr"):
            cells = [td.get_text(strip=True) for td in tr.find_all("td")]
            rows.append(cells)

        # Make DataFrame
        df = pd.DataFrame(rows, columns=['Stock', 'rm0', 'Sector', 'Shares Held', 'Market Value', '% of Portfolio', 'Previous % of Portfolio', 'Rank', 'Change in Shares', '% Change', '% Ownership', 'Qtr 1st Owned', 'Est. Avg Price', 'Qtr End Price', 'rm', 'rm2', 'rm3', 'rm4', 'Source Date', 'Date Reported'])

        df = df.drop( columns=['rm0', 'rm', 'rm2', 'rm3', 'rm4'])
        df.to_csv(f"hedge_fund_data/{name}_data.csv")

        page.close()


    data = pd.read_csv('list_of_hedge_funds.csv')

    for i, fund in tqdm(data.iterrows(), total=len(data)) :
        try:
            getHoldings(fund['name'], fund['url'])
        except: 
            print("Error:", fund['name'])