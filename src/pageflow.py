# Pageflow holds the sequence of page elements
# Pageflow can be saved in a Textfile
import abc
import os
import logging

logger = logging.getLogger(__name__)

class SeqElem:

    @abc.abstractmethod
    def ident(self) -> str:
        """ Representation in the page flow UI and in pageflow.txt"""
        raise NotImplementedError

    def __eq__(self, other):
        return self.ident() == other.ident() and type(self) is type(other)


class Article(SeqElem):

    def __init__(self, filename):
        self.filename = filename

    def ident(self) -> str:
        return self.filename.replace(".tex", "")


class CategoryMarker(SeqElem):

    def __init__(self, name):
        self.name = name

    def ident(self) -> str:
        return self.name


class ColumnBreak(SeqElem):
    """
    Repräsentiert einen Spaltenumbruch-Baustein
    """
    def __eq__(self, other):
        return self.ident() == other.ident()

    def ident(self) -> str:
        return "Spaltenumbruch"


class Universal(SeqElem):
    """
    Universelles Tex-File, das eingefügt werden kann, z.B. Sudoku
    """
    def __init__(self, filename):
        self.filename = filename
        if not filename.startswith("u_"):
            raise ValueError("Universal filename must start with u_")

    def __eq__(self, other):
        return self.ident() == other.ident()

    def ident(self) -> str:
        return self.filename


def _getListOfTexSeqElemFileStems(folder: str) -> set:
    filenameset = set()  # set, not list for efficiency, we don't need the order here
    if os.path.isdir(folder):
        for fname in os.listdir(folder):
            if fname.endswith(".tex") and fname[1] == "_":
                filenameset.add(fname.replace(".tex", ""))
    return filenameset


class PageFlow:
    """ Represents the Sequence of Elements (SeqElems) in the newspaper. SeqElems can be Articles, Category markers, etc."""

    def __init__(self, workdir: str):
        self.seq = []
        self.workdir = workdir
        self.pageflowfile = f"{workdir}/pageflow.txt"

    def elements(self) -> list[SeqElem]:
        return self.seq

    def add(self, elem: SeqElem):
        self.insert_at(None, elem)

    def insert_at(self, index: int, elem: SeqElem):
        """Insert element at given index (before current element at index); appends if index invalid."""
        if index is None or index < 0 or index > len(self.seq):
            self.seq.append(elem)
        else:
            self.seq.insert(index, elem)

    def refreshArticles(self):
        """ Reloads the articles from the folder and reorders them according to the pageflow.txt file """
        filenameset = _getListOfTexSeqElemFileStems(self.workdir)
        self.seq = []
        if os.path.exists(self.pageflowfile):
            with open(self.pageflowfile, "r", encoding="utf-8") as f:
                for stripline in (line.strip() for line in f):
                    if stripline in filenameset:
                        filenameset.remove(stripline)
                        if stripline.startswith("a_"):
                            logger.info("adding Article %s", stripline)
                            self.seq.append(Article(stripline + ".tex"))
                        else:
                            logger.info("adding Universal %s", stripline)
                            self.seq.append(Universal(stripline))
                    else:
                        if stripline == "Spaltenumbruch":
                            self.seq.append(ColumnBreak())
                        else:
                            self.seq.append(CategoryMarker(stripline))
        for neue in filenameset:  # falls es neue hat, die noch nicht im pageflow.txt sind
            logger.info("adding %s from file", neue)
            self.seq.append(Article(neue))

    def removeArticle(self, index: int):
        self.seq = self.seq[:index] + self.seq[index+1:]

    def move_up(self, eleset: list[int]):
        for idx in eleset:
            if idx > 0:
                self.seq.insert(idx - 1, self.seq.pop(idx))

    def move_dn(self, eleset: list[int]):
        eleset = list(eleset)
        eleset.reverse()
        for idx in eleset:
            if idx < len(self.seq):
                self.seq.insert(idx + 1, self.seq.pop(idx))

    def save_pageflow(self):
        """ saves the order of elements of the pageflow in a file pageflow.txt """
        with open(self.pageflowfile, "w", encoding="utf-8") as f:
            for elem in self.seq:
                ident = elem.ident()
                logger.info("saving %s", ident)
                f.write(ident)
                f.write("\n")