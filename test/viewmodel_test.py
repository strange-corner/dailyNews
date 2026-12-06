import unittest
from datetime import datetime

from src.viewmodel import AppViewModel, ArticleFormData


class MyTestCase(unittest.TestCase):
    def test_saveArticle_ifSameisSavedTwice_itsOnlyOnceInPageflow(self):
        testee = AppViewModel()
        articleData = ArticleFormData(title="Test")

        testee.save_article(articleData, datetime.now())
        _, ident = testee.save_article(articleData, datetime.now())

        self.assertEqual(1, len(ident))  # add assertion here


if __name__ == '__main__':
    unittest.main()
