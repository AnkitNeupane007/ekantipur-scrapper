from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import json
import re
import logging

logging.basicConfig(level=logging.INFO)

def scrape_top_k_news(url, k=5):
    """
    Scrape the Ekantipur Entertainment page and extract the top k news in original language
    with metadata and return them in a structured JSON response.

    Waits for page elements to load, uses robust selectors, and handles common missing element issues.

    Args:
        url (str): The URL of the Ekantipur entertainment page.
        k (int): Number of top news to return.

    Returns:
        dict: Dictionary with a "entertainment_news" key mapping to a list of news items, each containing title, image_url, category, author.
    """
    news_list = []
    with sync_playwright() as p:
        browser = None
        try:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            try:
                page.goto(url + "/entertainment", timeout=20000)
                # Wait for category/news items container to appear - increases reliability on dynamic sites
                page.wait_for_selector('div.category-inner-wrapper, div.category-list-wrapper, article, .block--main-news', timeout=10000)
            except PlaywrightTimeoutError:
                logging.error("Timeout navigating to the entertainment page.")
                return {"entertainment_news": news_list}

            # Extract actual category name from page
            category_name = None
            try:
                # Prefer semantic and stable selector, fallback if not found
                cat_name_elem = page.query_selector('[data-category-name], .category-name p a')
                if cat_name_elem:
                    category_name = cat_name_elem.inner_text().strip()
                else:
                    meta_title_elem = page.query_selector('meta[property="og:title"]')
                    if meta_title_elem:
                        category_name = meta_title_elem.get_attribute('content').strip()
            except Exception as e:
                logging.warning(f"Error extracting category name: {e}")

            # Make a reasonable ASCII key for data dict
            category_key = None
            if category_name:
                try:
                    category_key = re.sub(r'[^\w]', '_', category_name.strip()).lower()
                except Exception as e:
                    logging.warning(f"Error making category key: {e}")
                    category_key = None
            if not category_key or not category_key.strip("_"):
                category_key = "entertainment"

            # Try multiple selectors for robustness; avoid fragile XPaths
            try:
                # Prefer semantic/article selectors or data attributes if available
                news_items = page.query_selector_all('article[data-news-item], div.category-inner-wrapper, div.category-list-wrapper, .block--main-news')
                if not news_items or len(news_items) == 0:
                    logging.warning("No news items found on the entertainment page.")
                    news_items = []
            except Exception as e:
                logging.error(f"Failed to select news items: {e}")
                news_items = []

            # Go through top-k news items
            for item in news_items[:k]:
                # Extract title
                title = None
                try:
                    # Prefer [data-title], then heading links, then fallback
                    title_elem = (
                        item.query_selector('[data-title]') or
                        item.query_selector("h2 a") or
                        item.query_selector("h3 a") or
                        item.query_selector("a.title")
                    )
                    title = title_elem.inner_text().strip() if title_elem else None
                    if not title:
                        logging.warning("News item missing a title.")
                except Exception as e:
                    logging.warning(f"Error extracting news title: {e}")
                    title = None

                # Extract image URL
                image_url = None
                try:
                    # Prefer images with data-src for lazy loads, fallback to src
                    # Prefer [data-image-url] attribute if present.
                    img_elem = (
                        item.query_selector("img[data-image-url]") or
                        item.query_selector("img[data-src]") or
                        item.query_selector("img")
                    )
                    if img_elem:
                        image_url = (
                            img_elem.get_attribute("data-image-url")
                            or img_elem.get_attribute("data-src")
                            or img_elem.get_attribute("src")
                        )
                        if image_url and not image_url.startswith("http"):
                            image_url = "https://ekantipur.com" + image_url
                    if not image_url:
                        logging.warning("News item missing an image URL.")
                except Exception as e:
                    logging.warning(f"Error extracting image url: {e}")
                    image_url = None

                # Extract author
                author = None
                try:
                    # Prefer [data-author], then common semantic class names
                    author_elem = (
                        item.query_selector("[data-author]") or
                        item.query_selector(".author-name") or
                        item.query_selector(".post__byline a") or
                        item.query_selector("span.author") or
                        item.query_selector(".posted-by")
                    )
                    if author_elem:
                        author = author_elem.inner_text().strip()
                    if not author:
                        logging.info("News item missing an author.")
                except Exception as e:
                    logging.warning(f"Error extracting author: {e}")
                    author = None

                news_dict = {
                    "title": title,
                    "image_url": image_url,
                    "category": category_name,
                    "author": author if author else None
                }
                news_list.append(news_dict)
        except Exception as e:
            logging.error(f"Critical error in scrape_top_k_news: {e}")
        finally:
            if browser:
                browser.close()
    # Always use the resolved (and possibly dynamically detected) category key.
    return {f"entertainment_news": news_list}

def scrape_cartoon_of_the_day(url):
    """
    Scrape the cartoon of the day from Ekantipur's editorial cartoon section.

    Waits for page elements to load, uses robust selectors, and handles common missing element issues.

    Args:
        url (str): The URL of the Ekantipur base page.

    Returns:
        dict: Dictionary with cartoon_of_the_day info: title, image_url, author
    """
    cartoon = {
        "title": None,
        "image_url": None,
        "author": None,
    }
    with sync_playwright() as p:
        browser = None
        try:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            try:
                page.goto(url + "/cartoon", timeout=20000)
                # Wait for cartoon block/mains to be available
                page.wait_for_selector("div.cartoon-wrapper, section.cartoon-block, .block--cartoon, .cartoon-main-wrapper", timeout=10000)
            except PlaywrightTimeoutError:
                logging.error("Timeout or error loading cartoon page.")
                return {"cartoon_of_the_day": cartoon}

            try:
                # Prefer data attributes if the HTML has them, otherwise fallback to .cartoon-wrapper style selectors
                cartoon_elem = (
                    page.query_selector("[data-cartoon]") or
                    page.query_selector("div.cartoon-wrapper")
                )
                if not cartoon_elem:
                    cartoon_elem = (
                        page.query_selector("section.cartoon-block") or
                        page.query_selector(".block--cartoon") or
                        page.query_selector(".cartoon-main-wrapper")
                    )
                if cartoon_elem:
                    # Extract title (prefer data-title, fallback to semantic tags)
                    title = None
                    try:
                        title_elem = (
                            cartoon_elem.query_selector("[data-title]") or
                            cartoon_elem.query_selector(".cartoon-description p") or
                            cartoon_elem.query_selector("figcaption") or
                            cartoon_elem.query_selector(".caption") or
                            cartoon_elem.query_selector(".description")
                        )
                        title = title_elem.inner_text().strip() if title_elem else None
                        cartoon["title"] = title
                        if not title:
                            logging.warning("Cartoon missing title.")
                    except Exception as e:
                        cartoon["title"] = None
                        logging.warning(f"Error extracting cartoon title: {e}")

                    # Image: prefer data attributes, otherwise <img> src, or <a href>
                    try:
                        a_elem = (
                            cartoon_elem.query_selector("[data-image-url]") or
                            cartoon_elem.query_selector(".cartoon-image figure a") or
                            cartoon_elem.query_selector("figure a") or
                            cartoon_elem.query_selector("a")
                        )
                        if a_elem:
                            cartoon["image_url"] = a_elem.get_attribute("href") or a_elem.get_attribute("data-image-url")
                        else:
                            img_elem = (
                                cartoon_elem.query_selector("img[data-image-url]") or
                                cartoon_elem.query_selector("img[data-src]") or
                                cartoon_elem.query_selector("img")
                            )
                            if img_elem:
                                cartoon["image_url"] = (
                                    img_elem.get_attribute("data-image-url")
                                    or img_elem.get_attribute("data-src")
                                    or img_elem.get_attribute("src")
                                )
                        if cartoon["image_url"] and not cartoon["image_url"].startswith("http"):
                            cartoon["image_url"] = "https://ekantipur.com" + cartoon["image_url"]
                        if not cartoon["image_url"]:
                            logging.warning("Cartoon missing image_url.")
                    except Exception as e:
                        logging.warning(f"Error extracting cartoon image_url: {e}")

                    # Extract author from title (if in "title - author" format), else from [data-author], else None
                    if cartoon["title"]:
                        split_dash = cartoon["title"].split("-")
                        if len(split_dash) == 2:
                            cartoon["title"] = split_dash[0].strip()
                            cartoon["author"] = split_dash[1].strip() if split_dash[1].strip() else None
                        else:
                            cartoon["title"] = cartoon["title"].strip()
                            # Try dedicated author element if present
                            try:
                                author_elem = cartoon_elem.query_selector("[data-author], .author-name, .cartoon-author")
                                if author_elem:
                                    cartoon["author"] = author_elem.inner_text().strip()
                            except Exception as e:
                                cartoon["author"] = None
                                logging.warning(f"Error extracting cartoon author: {e}")
                    else:
                        cartoon["author"] = None
                else:
                    logging.warning("No cartoon block element found.")
            except Exception as e:
                logging.error(f"Error extracting cartoon details: {e}")
        except Exception as e:
            logging.error(f"Critical error in scrape_cartoon_of_the_day: {e}")
        finally:
            if browser:
                browser.close()
    return {"cartoon_of_the_day": cartoon}

# Main function:
if __name__ == "__main__":
    url = "https://ekantipur.com"
    top_k = 5

    try:
        result = scrape_top_k_news(url, k=top_k)
    except Exception as e:
        logging.error(f"Failed to fetch top_k_news: {e}")
        result = {"entertainment_news": []}

    try:
        cartoon = scrape_cartoon_of_the_day(url)
    except Exception as e:
        logging.error(f"Failed to fetch cartoon: {e}")
        cartoon = {"cartoon_of_the_day": {"title": None, "image_url": None, "author": None}}

    result.update(cartoon)

    try:
        with open("output.json", "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logging.error(f"Failed to write data.json: {e}")