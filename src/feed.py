from typing import NotRequired, TypedDict
import feedparser
from bs4 import BeautifulSoup
import logging

feedparser.USER_AGENT = "GuebsenseeJournal/1.0 (info@gbsn.ch)"


def _parts_from_feed_summary(artikel_html: str):
    soup = BeautifulSoup(artikel_html, "html.parser")

    paragraphs = soup.find_all(["p", "li"])

    if soup.strong:  # this is usually for sg.ch
        lead = soup.strong.text
        for tag in soup.select(".sr-only"):  # screen reader texts like "neues Fenster"
            tag.decompose()
    elif paragraphs:
        lead = paragraphs[0].text
    else:
        lead = None

    content = ""
    for paragraph in paragraphs[1:]:
        for br in paragraph.find_all("br"):
            br.replace_with("\n\n")
        content += (paragraph.text + '\n\n')

    if soup.img:
        imgsrc = soup.img["src"]
    else:
        imgsrc = None

    return  lead, content, imgsrc


class RssFeed(TypedDict):
    """
    Represents an RSS feed
    quelle: Quelle, that will be attributed at the end of an article
    match: Only articles that matches one of those in the title, are selected
    """
    url: str
    quelle: str
    match: NotRequired[list[str]]


def load_rss(feed_src: RssFeed) -> list[dict]:
    """
    :return: List of article dictionaries
    """
    feed = feedparser.parse(feed_src["url"])
    if feed.status != 200:
        logging.error("Status %d when fetching feed from url %s", feed.status, feed_src)
    articles = articles_from_feed_entries(feed, feed_src)
    return articles


def articles_from_feed_entries(feed,
                               feed_src: RssFeed) -> list:
    articles = []
    for entry in feed.entries:
        for key in entry:
            logging.debug("key: %s, value: %s", key, entry[key])

        entry_title = entry.get("title", "")
        # Im Feed von Kapo SG steht alles in der Summary; kompletter HTML Artikel inkl Bild
        artikel_inhalt_html = entry.get("summary")
        published = entry.get("published")

        # Dies liefert die 3 Teile bei Kapo SG
        lead, content, imgsrc = _parts_from_feed_summary(artikel_inhalt_html)
        # ansonsten (z.B. News Service Bund) übernehmen wir die Teile direkt.
        if lead is None:
            lead = artikel_inhalt_html
            content = entry.get("summary_detail")  # Überlappungen mit lead. Aber hier nur für das UI

        articles.append({
            "title": entry_title,
            "lead": lead,
            "content": content,
            "image": imgsrc,
            "published": published,
            "quellenArt": "Quelle",
            "quelle": feed_src["quelle"],
            "article_url_to_fetch_from": entry.get("link")  # für feeds, die nur das directory sind, url zum weiterarbeiten
            # url nicht befüllen, sonst wird ein QR erzeugt
        })
    return articles
