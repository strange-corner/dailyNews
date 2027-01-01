import unittest
from src.pageflow import *


class Test(unittest.TestCase):

    def test1(self):
        testee = PageFlow(".")
        testee.add(CategoryMarker("0"))
        testee.add(CategoryMarker("1"))
        testee.add(CategoryMarker("2"))
        testee.move_dn([0])
        self.assertEqual("1", testee.elements()[0].ident())
        self.assertEqual("0", testee.elements()[1].ident())
        self.assertEqual("2", testee.elements()[2].ident())

    def test2(self):
        testee = PageFlow(".")
        testee.add(CategoryMarker("0"))
        testee.add(CategoryMarker("1"))
        testee.add(CategoryMarker("2"))
        testee.move_dn([0, 1])
        self.assertEqual("2", testee.elements()[0].ident())
        self.assertEqual("0", testee.elements()[1].ident())
        self.assertEqual("1", testee.elements()[2].ident())

    def test_when_article_exists_add_again(self):
        testee = PageFlow(".")
        testee.add(Article("a_article1"))
        testee.add(Article("a_article2"))

        testee.add(Article("a_article1"))

        self.assertEqual(3, len(testee.elements()), "Anzahl bleibt stabil")
        self.assertEqual("a_article1", testee.elements()[0].ident(), "Wird an Ort und Stelle ersetzt")

    def test_Columnbreak_more_than_one_possible(self):
        testee = PageFlow(".")

        testee.add(ColumnBreak())
        testee.add(ColumnBreak())

        self.assertEqual(2, len(testee.elements()), "Mehrere möglich")

    def test_ident_filename(self):
        testee = Article("article.tex")

        self.assertEqual("article", testee.ident())

    def test_ident_notsameas_filename(self):
        testee1 = Article("article.tex")
        testee2 = CategoryMarker("article")

        self.assertNotEqual(testee1, testee2)