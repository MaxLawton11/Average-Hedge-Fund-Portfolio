from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import pandas as pd
import time
from tqdm import tqdm

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)  # headless=False if you want to see the browser
    page = browser.new_page()
    
    URL = "https://whalewisdom.com"  # replace with the actual URL
    num_of_results = 150

    page.goto(URL)

    time.sleep(2)

    data = []

    for _ in tqdm(range(0, num_of_results, 50)) :
        time.sleep(2)
    
        page.wait_for_selector("table tbody tr")  # waits until table rows exist

        for row in page.query_selector_all("table tbody tr") :

            data.append(
                [
                    row.text_content().replace('  ', '').split('\n')[1],
                    URL+BeautifulSoup(row.inner_html(), "html.parser").find("a")["href"]
                ]
            )

        page.get_by_label('Next page').click()

    
    browser.close()

df = pd.DataFrame(data, columns=['Name','Url'])
df.to_csv('list_of_hedge_funds.csv')

print(df.head(), '\n', df.shape)