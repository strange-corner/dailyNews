import os
import shutil
import subprocess
from datetime import datetime
from tkinter import messagebox

from astro import astro_tex
from pageflow import PageFlow, Article, CategoryMarker, Universal, ColumnBreak


class PdfToday(object):
    """ Repräsentiert eine PDF-Tagesasgabe"""

    def __init__(self, day_folder: str, datum: datetime, nr: str):
        """
        :param day_folder: Datums-Monats-Ordner in der Form 2512. Muss existieren
        :param nr: Ausgabe-Nr
        """
        self.day_folder = day_folder
        self.nr = nr
        self.datum = datum
        self.pdf_path = None
        self.pdf_filename = None


    def generate_pdf(self, outname: str):
        for filename in ("template.tex", "impressum.tex"):
            src_template = os.path.join("template", filename)
            tgt_template = os.path.join(self.day_folder, filename)
            shutil.copy(src_template, tgt_template)
        if shutil.which("pdflatex") is None:
            messagebox.showwarning("Fehler", "pdflatex wurde nicht gefunden. Bitte installieren Sie LaTeX "
                                             "(pdflatex) und stellen Sie sicher, dass es im PATH verfügbar ist."
                                             "https://www.tug.org/texlive/windows.html")
            return
        subprocess.run(["pdflatex", f"-jobname={outname}", "template.tex"], cwd=self.day_folder)

    def _write_pdfMeta(self):
        with open(os.path.join(self.day_folder, "pdfMeta.tex"), "w", encoding="utf-8") as f:
            date_str = self.datum.strftime("%#d. %b. %Y")
            f.write(f"\\newcommand{{\\NewspaperDate}}{{{date_str}}}\n")

    def generate_today(self, pageflow: PageFlow, selected_indices: list):
        self._write_pdfMeta()
        today_path = os.path.join(self.day_folder, "today.tex")

        with open(today_path, "w", encoding="utf-8") as f:
            # Nr. Datum
            if self.nr == "":
                messagebox.showwarning("Fehler", "Bitte Nr eingeben .")
                return
            date_str = self.datum.strftime("%a. %#d. %B %Y, KW ") + str(self.datum.isocalendar()[1])
            f.write(f"\\FirstPageOverlay{{{date_str}}}{{Nr. {self.nr}}}\n")
            # Wetter
            if os.path.isfile(os.path.join(self.day_folder, "wetter.tex")):
                f.write("\\input{wetter.tex}\n")
            f.write(astro_tex(self.datum))
            # Artikel
            elements = pageflow.elements()
            for i in selected_indices:
                ele = elements[i]
                if type(ele) in (Article, Universal):
                    f.write("\\input{" + ele.filename + "}\n")
                elif type(ele) == ColumnBreak:
                    f.write("\\columnbreak\n")
                elif type(ele) == CategoryMarker:
                    f.write("\\section{" + ele.ident() + "}\n")  # \section* wäre unnumbered section; nicht im TOC
        ausgabe_name = f"Guebsensee_Journal_{self.day_folder}_Nr{self.nr}"
        self.generate_pdf(ausgabe_name)
        self.pdf_filename = f"{ausgabe_name}.pdf"
        ## PDF zur Anzeige aufrufen:
        self.pdf_path = os.path.join(self.day_folder, self.pdf_filename)
        os.system(self.pdf_path)
