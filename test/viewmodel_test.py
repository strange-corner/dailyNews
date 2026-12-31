import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src.viewmodel import AppViewModel, ArticleFormData, article_dict_by_ident


class MyTestCase(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        folders = patch("src.viewmodel.get_existing_folder_from_date", return_value=temp.name)
        folders.start()
        self.addCleanup(folders.stop)

    def test_title_change_keeps_files_and_position(self):
        vm = AppViewModel()
        day = datetime.now().date()
        _, (stem,) = vm.save_article(ArticleFormData(title="Alt"), day)
        _, before = vm.save_article(ArticleFormData(title="Zweiter"), day)
        files = set(self.folder.iterdir())
        form = article_dict_by_ident(stem)
        vm.current_article_path = form.source_path
        form.title = "Neuer Titel"
        self.assertEqual((None, before), vm.save_article(form, day))
        self.assertEqual(files, set(self.folder.iterdir()))
        self.assertEqual(form.title, article_dict_by_ident(stem).title)
        self.assertIn(form.title, (self.folder / f"{stem}.tex").read_text(encoding="utf-8"))

    def test_saveArticle_ifSameisSavedTwice_itsOnlyOnceInPageflow(self):
        testee = AppViewModel()
        articleData = ArticleFormData(title="Test")

        testee.save_article(articleData, datetime.now())
        _, ident = testee.save_article(articleData, datetime.now())

        self.assertEqual(1, len(ident))  # add assertion here


if __name__ == '__main__':
    unittest.main()
