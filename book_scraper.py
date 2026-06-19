import argparse
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "http://books.toscrape.com/"


def fetch_html(url: str, timeout: int = 10) -> str:
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    return response.text


def parse_book(article, base_url: str) -> dict:
    title_element = article.select_one("h3 a")
    price_element = article.select_one(".price_color")
    availability_element = article.select_one(".availability")

    title = title_element["title"].strip() if title_element else ""
    relative_link = title_element["href"].strip() if title_element else ""
    link = urljoin(base_url, relative_link)
    price = price_element.text.strip() if price_element else ""
    availability = availability_element.text.strip() if availability_element else ""

    rating_classes = article.select_one(".star-rating")["class"] if article.select_one(".star-rating") else []
    rating = "" if not rating_classes else next((cls for cls in rating_classes if cls != "star-rating"), "")

    return {
        "title": title,
        "price": price,
        "availability": availability,
        "rating": rating,
        "link": link,
    }


def parse_page(html: str, base_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    articles = soup.select("article.product_pod")
    books = [parse_book(article, base_url) for article in articles]

    next_button = soup.select_one("li.next a")
    next_url = urljoin(base_url, next_button["href"]) if next_button else None
    return books, next_url


def scrape_books(start_url: str, max_pages: int = 5) -> list[dict]:
    url = start_url
    all_books: list[dict] = []

    for page_number in range(1, max_pages + 1):
        print(f"Scraping page {page_number}: {url}")
        html = fetch_html(url)
        books, next_url = parse_page(html, base_url=url)
        all_books.extend(books)

        if not next_url:
            break
        url = next_url

    return all_books


def save_books(books: list[dict], output_path: str) -> None:
    if not books:
        print("No books found to save.")
        return

    df = pd.DataFrame(books)
    df.to_csv(output_path, index=False)
    print(f"Saved {len(books)} books to {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape books from books.toscrape.com")
    parser.add_argument("--pages", type=int, default=3, help="Number of pages to scrape")
    parser.add_argument("--output", default="books.csv", help="CSV file path to save results")
    args = parser.parse_args()

    books = scrape_books(BASE_URL, max_pages=args.pages)
    save_books(books, args.output)


if __name__ == "__main__":
    main()
