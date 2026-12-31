from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from ftplib import FTP_TLS
from pathlib import Path
from typing import List, Optional, Tuple

import sys
sys.path.append("src")

import config
import article_saveload
import jotform
import online_article
import shortify
import sudoku
import util
from article_codec import articleFileStemFromTitle
from feed import load_rss
from pageflow import PageFlow, Article, ColumnBreak, CategoryMarker, Universal
from pdf_today import PdfToday
from articles import (replace_image_url_with_download_image,
                      replace_article_url_with_shortified_url, save_as_tex_and_json)


QUELLENARTEN = {"quelle": "Quelle", "weiterlesen": "Weiterlesen bei", "infolink": "Link für Infos"}


@dataclass
class ArticleFormData:
    title: str = ""
    lead: str = ""
    content: str = ""
    url: str = ""
    image_url: str = ""
    quelle: str = ""
    quellenArt: str = QUELLENARTEN["quelle"]
    infobox: Optional[str] = None
    source_path: Optional[Path] = None


def get_existing_folder_from_date(d: date) -> str:
    return util.getCreateFolderFromDate(d)


def article_dict_by_ident(article_ident: str) -> ArticleFormData:
    result = ArticleFormData()
    if article_ident.startswith("a_"):
        article_path = os.path.join(get_existing_folder_from_date(util.issue_date_time), article_ident)
        article_dict = article_saveload.article_load(f"{article_path}.json")
        result.source_path = Path(f"{article_path}.json")
        result.title=article_dict.get("title", "")
        result.lead=article_dict.get("lead", "")
        result.content=article_dict.get("content", "")
        result.url=article_dict.get("url", "")
        result.image_url=article_dict.get("image", "")
        result.quelle=article_dict.get("quelle", "")
        result.quellenArt=article_dict.get("quellenArt", QUELLENARTEN["quelle"])
        result.infobox=article_dict.get("infobox")
    return result


class AppViewModel:
    def __init__(self) -> None:
        self.pageflow = PageFlow()
        self.current_article_path: Optional[Path] = None
        self.infobox_content: Optional[str] = None
        self.pdf_ausgabe: Optional[PdfToday] = None
        self.rss_articles: List[dict] = []
        self.quellenarten = QUELLENARTEN

    def set_issue_date(self, d: date) -> None:
        if d.strftime("%Y%m%d") != util.issue_date_time.strftime("%Y%m%d"):
            self.current_article_path = None
        util.issue_date_time = d

    def get_pageflow_identifiers(self) -> List[str]:
        return [e.ident() for e in self.pageflow.elements()]

    def refresh_articles(self, d: date) -> List[str]:
        self.pageflow.refreshArticles(get_existing_folder_from_date(d))
        return self.get_pageflow_identifiers()

    def save_article(self, form: ArticleFormData, d: date) -> Tuple[Optional[str], List[str]]:
        """
        :param form:
        :param d: Datum für Ordnername
        :return: Tuple (error, pageflow_identifiers)
        """
        title = (form.title or "").strip()
        lead = (form.lead or "").strip()
        content = (form.content or "").strip()
        url = (form.url or "").strip()
        image_url = (form.image_url or "").strip()
        quelle = (form.quelle or "").strip()
        quellenArt = form.quellenArt or QUELLENARTEN["quelle"]

        if quellenArt == QUELLENARTEN["weiterlesen"] and not url:
            return "Link zum Weiterlesen fehlt", self.get_pageflow_identifiers()

        folder = get_existing_folder_from_date(d)
        if self.current_article_path and self.current_article_path.parent == Path(folder):
            file_stem = self.current_article_path.stem
        elif not title:
            # Generate filename from epoch if title missing; also warn via returned error string
            file_stem = articleFileStemFromTitle(str(int(util.time.time())) if hasattr(util, "time") else "untitled")
        else:
            file_stem = articleFileStemFromTitle(title)

        article_dict = {
            "title": title,
            "lead": lead,
            "image": image_url,
            "content": content,
            "url": url,
            "quelle": quelle,
            "quellenArt": quellenArt,
            "infobox": self.infobox_content,
        }
        replace_image_url_with_download_image(article_dict)
        replace_article_url_with_shortified_url(article_dict)
        save_as_tex_and_json(article_dict, folder, file_stem)
        article_elem = Article(file_stem)
        if not article_elem in self.pageflow.seq:
            self.pageflow.add(article_elem)
        # after save clear stored infobox from form
        self.infobox_content = None
        return None, self.get_pageflow_identifiers()

    def add_category(self, selected_text: str, insert_index: Optional[int], current_selection: Tuple[int, ...]) -> Tuple[List[str], List[int]]:
        if selected_text == "Spaltenumbruch":
            elem = ColumnBreak()
        else:
            elem = CategoryMarker(selected_text)

        if insert_index is not None:
            self.pageflow.insert_at(insert_index, elem)
            new_sel = []
            for i in current_selection:
                new_sel.append(i + 1 if i >= insert_index else i)
            new_sel.append(insert_index)
        else:
            self.pageflow.add(elem)
            new_sel = list(current_selection)

        return self.get_pageflow_identifiers(), sorted(set(new_sel))

    def move_up(self, selection: Tuple[int, ...]) -> Tuple[List[str], List[int]]:
        if not selection:
            return self.get_pageflow_identifiers(), list(selection)
        self.pageflow.move_up(selection)
        new_sel = [i - 1 for i in selection if i - 1 >= 0]
        return self.get_pageflow_identifiers(), new_sel

    def move_down(self, selection: Tuple[int, ...]) -> Tuple[List[str], List[int]]:
        if not selection:
            return self.get_pageflow_identifiers(), list(selection)
        self.pageflow.move_dn(selection)
        new_sel = [i + 1 for i in selection]
        return self.get_pageflow_identifiers(), new_sel

    def delete_selected(self, indices: Tuple[int, ...]) -> List[str]:
        if not indices:
            return self.get_pageflow_identifiers()
        for idx in sorted(indices, reverse=True):
            self.pageflow.removeArticle(idx)
        return self.get_pageflow_identifiers()

    def generate_today(self, d: date, nr: str, selected_indices: Optional[Tuple[int, ...]] = None) -> PdfToday:
        folder = get_existing_folder_from_date(d)
        self.pdf_ausgabe = PdfToday(folder, d, nr)
        if not selected_indices:
            selected_indices = tuple(range(len(self.pageflow.elements())))
        self.pdf_ausgabe.generate_today(self.pageflow, selected_indices)
        return self.pdf_ausgabe

    def upload_today(self) -> str:
        if not self.pdf_ausgabe:
            raise RuntimeError("Es ist noch keine Ausgabe generiert.")
        ftp = FTP_TLS(config.ftp_host)
        try:
            ftp.login(user=config.ftp_user, passwd=config.ftp_pw)
            ftp.prot_p()
            with open(self.pdf_ausgabe.pdf_path, "rb") as f:
                ftp.storbinary(f"STOR {self.pdf_ausgabe.pdf_filename}", f)
            with open(self.pdf_ausgabe.pdf_path, "rb") as f:
                ftp.storbinary("STOR aktuelle.pdf", f)
        finally:
            try:
                ftp.quit()
            except Exception:
                pass
        return f"https://{config.domain}/ausgaben/{self.pdf_ausgabe.pdf_filename}"

    def save_weather_block(self, d: date) -> str:
        import wetter_fetcher_and_article  # local import to avoid cycles in some environments
        return wetter_fetcher_and_article.fetch_weather_and_save(d)

    def save_agenda_block(self, d: date) -> Tuple[str, List[str]]:
        agenda_filename = jotform.download_and_save_agenda_as_article(d)
        self.pageflow.add(Article(agenda_filename))
        return agenda_filename, self.get_pageflow_identifiers()

    def load_rss(self, url: str) -> List[str]:
        feed_src = {"url": url, "quelle": "RSS Feed"}
        self.rss_articles = load_rss(feed_src)
        return [f"{a.get('published','')} {a.get('title','')}".strip() for a in self.rss_articles]

    def import_rss_article(self, index: int) -> ArticleFormData:
        a = self.rss_articles[index]
        return ArticleFormData(
            title=a.get("title", ""),
            lead=a.get("lead", ""),
            content=a.get("content", ""),
            url=a.get("url", ""),
            image_url=a.get("image", ""),
            quelle=a.get("quelle", ""),
            quellenArt=QUELLENARTEN["quelle"],
            infobox=a.get("infobox"),
        )

    def fetch_crossteaser(self, url: str) -> Tuple[ArticleFormData, str]:
        data = online_article.fetch_crossteaser_data(url)
        data["content"] = data.get("description", "")
        data["quelle"] = data.get("site_name", "")
        link = shortify.create_shortlink_or_get_from_db(data.get("url", url), data.get("title", ""))
        data["url"] = link
        if "image" in data:
            # don't import image to avoid copyright issues
            data.pop("image", None)
        form = ArticleFormData(
            title=data.get("title", ""),
            lead=data.get("lead", ""),
            content=data.get("content", ""),
            url=data.get("url", ""),
            image_url=data.get("image", ""),
            quelle=data.get("quelle", ""),
            quellenArt=QUELLENARTEN["weiterlesen"],
            infobox=data.get("infobox"),
        )
        return form, QUELLENARTEN["weiterlesen"]

    def copy_online_article(self, url: str) -> Tuple[ArticleFormData, str]:
        data = online_article.copy_online_article(url)
        form = ArticleFormData(
            title=data.get("title", ""),
            lead=data.get("lead", ""),
            content=data.get("content", ""),
            url=data.get("url", ""),
            image_url=data.get("image", ""),
            quelle=data.get("quelle", ""),
            quellenArt=QUELLENARTEN["quelle"],
            infobox=data.get("infobox"),
        )
        return form, QUELLENARTEN["quelle"]

    def insert_infobox_content(self, content: Optional[str]) -> None:
        self.infobox_content = content

    def save_current_pageflow(self) -> None:
        self.pageflow.save_pageflow(get_existing_folder_from_date(util.issue_date_time))

    def gen_sudoku(self) -> List[str]:
        """
        :return: new list of all elements in pageflow
        """
        universal = Universal("u_sudoku.tex")
        filepath = os.path.join(get_existing_folder_from_date(util.issue_date_time), universal.filename)
        sudoku.generate_and_save_sudoku_tex(filepath, show_solution=False, title="Sudoku")
        self.pageflow.add(universal)
        return self.get_pageflow_identifiers()
