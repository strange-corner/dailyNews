import pathlib
from typing import Any
import tomllib  # requires Python 3.11

import email_fetcher
import email_maintenance
from article_codec import *
from articles import *
import pageflow
from web_directoryParser import *
from urllib.parse import urlparse
from multiprocessing import Process
import online_article


import wetter_fetcher_and_article, jotform
from email_article import parse_email_to_article
from util import *
from feed import *

def parseConfig(toml_file) -> dict[str, Any]:
    with open(toml_file, "rb") as f:
        config = tomllib.load(f)
    return config

def fetch_feed_articles(feed: RssFeed) -> list[dict]:
    articles = load_rss(feed)
    articles = filter_articles_published_after(articles, getSinceDate())
    if feed["url"].startswith("https://www.newsd.admin.ch"):
        articles = select_articles_admin_ch(articles, feed.get("match"))
        for article in articles:
            article.update(online_article.copy_online_article(article["article_url_to_fetch_from"]))
    for article in articles:
        replace_image_url_with_download_image(article)
        replace_article_url_with_shortified_url(article)
        save_article(article)
        print(article)


def fetch_web_articles(webfeed: dict[str, str]):
    url = webfeed["url"]
    htmltext = myrequests.get(url).text
    articles = parse_article_directory(htmltext)
    n_articles = len(articles)
    sinceDate = getSinceDate()
    articles = filter_articles_published_after(articles, sinceDate)
    n_articles_filtered = len(articles)
    logging.info(f"Selected {n_articles_filtered} article(s) since {sinceDate} out of {n_articles}")

    parsed_uri = urlparse(url)
    netloc = '{uri.scheme}://{uri.netloc}'.format(uri=parsed_uri)

    for article in articles:

        # is full URL? or only relative path?
        if urlparse(article["article_url_to_fetch_from"]).scheme in ("http", "https"):
            article_full_url = article["article_url_to_fetch_from"]
        else:
            article_full_url = netloc + article["article_url_to_fetch_from"]
        logging.info("Fetching article from " + article_full_url)
        article_content = online_article.copy_online_article(article_full_url)
        article.update(article_content)
        article["quellenArt"] = "Quelle"
        if "image" in article:
            try:
                replace_image_url_with_download_image(article)
            except Exception as e:
                logging.error(e)
                logging.error("Fehler beim Download von " + article["image"])
                logging.error("Artikel-URL: " + article_full_url)
                article["image"] = ""
        replace_article_url_with_shortified_url(article)
        save_article(article)


def create_articles_from_mail():
    secret = parseConfig("config/secret.toml")
    since = getSinceDate()
    emails = email_fetcher.fetch_emails_imap(secret["imap"]["server"], secret["imap"]["user"], secret["imap"]["password"],
                                             since=since)
    for email in emails:
        article = parse_email_to_article(email)
        if not article.zumAussortieren():
            save_article(article.to_dict())

    # Alte Mails löschen
    deleted = email_maintenance.delete_emails_older_than_days_imap(secret["imap"]["server"], secret["imap"]["user"], secret["imap"]["password"])
    logging.log(logging.INFO, "Deleted %d emails", deleted)


def getSinceDate() -> datetime:
    """
    Gibt das datetime (0 Uhr) zurück, ab dem Artikel selektiert werden sollen
    """
    days_back = 1 if issue_date_time.weekday() == 0 else 2  # Montagsausgabe nur 1 Tag zurückschauen
    since = issue_date_time - timedelta(days=days_back)
    return since.replace(hour=0, minute=0, second=0, microsecond=0)


def save_article(article: dict[str, str]):
    file_stem = articleFileStemFromTitle(article["title"])
    folder = getCreateFolderFromDate()
    save_as_tex_and_json(article, folder, file_stem)



def generate_initial_pageflow(agenda_filename):
    pageflow_ = pageflow.PageFlow(workdir)
    if not os.path.exists(pageflow_.pageflowfile):
        pageflow_.add(pageflow.Article(agenda_filename))
        pageflow_.add(pageflow.CategoryMarker("Meldungen"))
        pageflow_.save_pageflow()
    pageflow_.refreshArticles()
    pageflow_.save_pageflow()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Hello Daily Newspaper.")
    workdir = getCreateFolderFromDate()
    print("Working directory is: " + workdir)
    config = parseConfig("config/config.toml")

    wetter_process = Process(target=wetter_fetcher_and_article.fetch_weather_and_save)
    wetter_process.start()

    agenda_path = jotform.download_and_save_agenda_as_article(issue_date_time.date())

    create_articles_from_mail()

    web_article_directories = config["Feeds"]["web"]
    for web_article_directory_url in web_article_directories:
        fetch_web_articles(web_article_directory_url)

    feeds = config["Feeds"]["rss"]
    for rssfeed1 in feeds:
        print("rssfeed1 is: " + str(rssfeed1))
        fetch_feed_articles(rssfeed1)

    wetter_process.join()

    generate_initial_pageflow(pathlib.Path(agenda_path).name)
