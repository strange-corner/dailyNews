import datetime
import tomllib
import unittest
import sys

import feedparser

sys.path.append("..")
from src import feed, myrequests, articles
from pathlib import Path


TEST_DIR = Path(__file__).parent
TESTDATA_DIR = TEST_DIR / "testdata"


def download_test_data(url):
    data = myrequests.get(url).content
    with open(TESTDATA_DIR / "feed_summary_admin_ch.txt", "wb") as f:
        f.write(data)


class FeedTest(unittest.TestCase):

    def html_from_file(self, filename)-> str:
        with open(filename, "r", encoding='latin-1') as f:
            summary_html = f.read()
        return summary_html


    def summary_from_file(self, filename, expected_content_lines: int):

        parts = feed._parts_from_feed_summary(self.html_from_file((filename)))

        for part in parts:
            print(part)

        self.assertEqual(expected_content_lines, len(parts[1].splitlines()))
        print("****************************************")
        return parts

    def test_has_all_parts(self):
        parts = self.summary_from_file(TESTDATA_DIR / "feed_article_Stapo_mit_br_im_Lead.txt", 4)
        self.assertTrue(all(part is not None for part in parts))

    def test_filter_screenreader_only_parts(self):
        parts = feed._parts_from_feed_summary(self.html_from_file((TESTDATA_DIR / "feed_sg_ch_2612.txt")))
        for part in parts:
            self.assertFalse("neues Fenster" in part)


    def test_all(self):
        """ Einfach mal durchlaufen lassen, und es soll nix crashen"""
        self.summary_from_file(TESTDATA_DIR / "feed_summary_testdata.txt", 72)  # Erfahrungswert
        self.summary_from_file(TESTDATA_DIR / "feed_summary_testdata2.txt", 72)
        self.summary_from_file(TESTDATA_DIR / "feed_a_Kanton_St29.txt", 38)
        self.summary_from_file(TESTDATA_DIR / "feed_sg_ch_2612.txt", 16)

    def test_admin_ch_directory(self):
        with open(TESTDATA_DIR / "feed_summary_admin_ch.txt", "rb") as f:
            feedo = feedparser.parse(f)
        articles_dict = feed.articles_from_feed_entries(feedo, {"url": "https://www.newsd.admin.ch/newsd/en/home.html",
                                                                  "quelle": "News Service Bund"})
        self.assertEqual(499, len(articles_dict))
        filtered_articles = articles.filter_articles_published_after(articles_dict, datetime.datetime(2026, 11, 1))
        self.assertEqual(121, len(filtered_articles))
        match = ['Öffentliche Warnung', 'Brandgefahr', '(?s)^(?=.*ruft)(?=.*zurück)']
        selected_articles = articles.select_articles_admin_ch(filtered_articles, match)
        self.assertEqual(3, len(selected_articles))
        print(filtered_articles[0]["article_url_to_fetch_from"])

    def test_optional_title_patterns(self):
        items = [{"title": "Brandgefahr"}, {"title": "Update 42"}]
        self.assertEqual(items, articles.select_articles_admin_ch(items), "no match list should deliver all articles")
        self.assertEqual(items, articles.select_articles_admin_ch(items, []))
        self.assertEqual(items[1:], articles.select_articles_admin_ch(items, ["Notice", r"\d+$"]))


if __name__ == '__main__':
    download_test_data("https://www.newsd.admin.ch/newsd/feeds/rss?lang=de&org-nr=1")
