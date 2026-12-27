from __future__ import annotations

import logging
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import ttk, messagebox

from tkcalendar import DateEntry

import ui_stuff
from viewmodel import AppViewModel, ArticleFormData


class AppView:
    def __init__(self, vm: AppViewModel) -> None:
        self.vm = vm
        logging.basicConfig(level=logging.INFO)

        self.root = tk.Tk()
        self.root.title("Zeitungs-Generator mit Wetter & Datum")

        # Scrollbarer Hauptbereich
        self.main_frame = tk.Frame(self.root)
        self.main_frame.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(self.main_frame)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scrollbar = ttk.Scrollbar(self.main_frame, orient="vertical", command=self.canvas.yview)
        self.scrollbar.pack(side="right", fill="y")

        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        self.scrollable_frame = tk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")

        # Mouse wheel handling
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)
        self.root.bind_all("<Button-4>", self._on_mousewheel)
        self.root.bind_all("<Button-5>", self._on_mousewheel)

        # Date selection
        date_frame = tk.Frame(self.scrollable_frame)
        date_frame.pack(padx=10, pady=5)
        tk.Label(date_frame, text="Nr.:").pack(side="left")
        self.nr_entry = tk.Entry(date_frame)
        self.nr_entry.insert(tk.END, "0")
        self.nr_entry.pack(side="left")
        tk.Label(date_frame, text="Datum:").pack(side="left")
        self.date_entry = DateEntry(date_frame, date_pattern="dd.mm.yyyy")
        self.date_entry.set_date(datetime.now() + timedelta(hours=12))
        self.date_entry.pack(side="left")
        self.date_entry.bind("<<DateEntrySelected>>", lambda d: self.on_date_selected())

        # Article form
        artf = tk.LabelFrame(self.scrollable_frame, text="Artikel", padx=5, pady=5)
        artf.pack(fill="both", expand=True, padx=10, pady=5)
        tk.Label(artf, text="Titel:").pack(anchor="w")
        self.article_title = tk.Entry(artf, width=80)
        self.article_title.pack(fill="x", padx=5, pady=2)
        tk.Label(artf, text="Lead:").pack(anchor="w")
        self.article_lead = tk.Text(artf, height=3)
        self.article_lead.pack(fill="x", padx=5, pady=2)
        tk.Label(artf, text="Inhalt:").pack(anchor="w")
        self.article_content = tk.Text(artf, height=6)
        self.article_content.pack(fill="x", padx=5, pady=2)
        tk.Label(artf, text="URL (optional):").pack(anchor="w")
        self.article_url = tk.Entry(artf, width=80)
        self.article_url.pack(fill="x", padx=5, pady=2)
        tk.Label(artf, text="Image-URL (optional):").pack(anchor="w")
        self.image_url_entry = tk.Entry(artf, width=80)
        self.image_url_entry.pack(fill="x", padx=5, pady=2)

        quell_frame = tk.Frame(artf)
        quell_frame.pack(fill="x")
        tk.Label(quell_frame, text="Angezeigte Quelle / URL:").pack(anchor="w")
        self.quelle_entry = tk.Entry(quell_frame)
        self.quelle_entry.pack(side="left", fill="x", expand=True, padx=5, pady=2)
        self.comboQuellArt = ttk.Combobox(quell_frame, state="readonly", values=list(self.vm.quellenarten.values()))
        self.comboQuellArt.set(self.vm.quellenarten["quelle"])
        self.comboQuellArt.pack(side="right", padx=5, pady=5)

        tk.Button(artf, text="Artikel speichern", command=self.on_save_article).pack(pady=5, side="left")
        tk.Button(artf, text="Fetch cross teaser", command=self.on_fetch_crossteaser).pack(pady=5, side="left")
        tk.Button(artf, text="Copy online article", command=self.on_copy_online_article).pack(pady=5, side="left")
        tk.Button(artf, text="Infobox einfügen", command=lambda: ui_stuff.open_infobox_popup(self.root, self.insert_infobox_into_article, self.vm.infobox_content)).pack(pady=5, side="left")
        tk.Button(artf, text="Felder löschen", command=self.clear_fields).pack(pady=5)

        l2rFrame = tk.Frame(self.scrollable_frame)
        l2rFrame.pack()
        rf = tk.LabelFrame(l2rFrame, text="Bausteine", padx=5, pady=5)
        rf.pack(side="left", padx=10, pady=5)
        self.combobox_category = ttk.Combobox(rf)
        self.combobox_category.pack(side="left", pady=5)
        self.combobox_category["values"] = ["Meldungen", "Meinungen", "Spaltenumbruch"]
        tk.Button(rf, text="Baustein einfügen", command=self.on_add_category).pack(pady=5)

        wf = tk.LabelFrame(l2rFrame, text="Wetter (wird automatisch geladen)", padx=5, pady=5)
        wf.pack(side="left", padx=10, pady=5)
        tk.Button(wf, text="Wetter für Datum speichern", command=self.on_save_weather_block).pack()

        af = tk.LabelFrame(l2rFrame, text="Agenda", padx=5, pady=5)
        af.pack(side="left", padx=10, pady=5)
        tk.Button(af, text="Agenda erstellen", command=self.on_save_agenda_block).pack()

        btn_sudoku = tk.Button(l2rFrame, text="Sudoku generieren", command=self.vm.gen_sudoku)
        btn_sudoku.pack(pady=5)

        # Selection and ordering
        lf = tk.LabelFrame(self.scrollable_frame, text="Artikel für Tagesausgabe", padx=5, pady=5)
        lf.pack(fill="both", expand=True, padx=10, pady=5)
        self.article_listbox = tk.Listbox(lf, selectmode=tk.MULTIPLE, width=60, height=8)
        self.article_listbox.pack(side="left", fill="both", expand=True)
        self.article_listbox.bind("<<ListboxSelect>>", lambda e: self.on_article_selected())
        self.article_listbox.bind("<Delete>", self.on_delete_selected)
        btnf = tk.Frame(lf)
        btnf.pack(side="right", fill="y")
        tk.Button(btnf, text="↑", command=self.on_move_up).pack(fill="x")
        tk.Button(btnf, text="↓", command=self.on_move_down).pack(fill="x")
        tk.Button(btnf, text="Tagesausgabe erzeugen", command=self.on_generate_today).pack(pady=10)
        tk.Button(btnf, text="Tagesausgabe hochladen", command=self.on_upload_today).pack(pady=10)

        # RSS
        rss_frame = tk.LabelFrame(self.scrollable_frame, text="RSS-Feeds", padx=5, pady=5)
        rss_frame.pack(fill="both", padx=10, pady=5)
        self.rss_url_entry = tk.Entry(rss_frame, width=60)
        self.rss_url_entry.insert(0, "https://www.sg.ch/sicherheit/kantonspolizei/_jcr_content/NewsPar.RssFeed.qualident__item0.rdf")
        self.rss_url_entry.pack(side="left", padx=5)
        tk.Button(rss_frame, text="RSS laden", command=self.on_load_rss_clicked).pack(side="left")
        self.rss_listbox = tk.Listbox(self.scrollable_frame, height=8, width=90)
        self.rss_listbox.pack(fill="x", padx=10, pady=5)
        tk.Button(self.scrollable_frame, text="Artikel übernehmen", command=self.on_import_rss_article).pack(pady=5)

        # Initialize
        self.previous_selection = set()
        self.refresh_articles()

        self._adapt_window_size()
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

    # UI helpers
    def _is_descendant(self, w, ancestor) -> bool:
        while w is not None:
            if w == ancestor:
                return True
            w = getattr(w, "master", None)
        return False

    def _on_mousewheel(self, event):
        try:
            wclass = event.widget.winfo_class()
        except Exception:
            wclass = ""
        if wclass in ("Text", "Listbox", "TCombobox", "Treeview"):
            return
        if not (self._is_descendant(event.widget, self.scrollable_frame) or event.widget == self.canvas):
            return
        if hasattr(event, "delta") and event.delta:
            self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
        elif hasattr(event, "num"):
            if event.num == 4:
                self.canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                self.canvas.yview_scroll(1, "units")

    def _adapt_window_size(self):
        self.root.update_idletasks()
        content_w = self.scrollable_frame.winfo_reqwidth()
        content_h = self.scrollable_frame.winfo_reqheight()
        scrollbar_w = self.scrollbar.winfo_reqwidth()
        total_w = content_w + scrollbar_w + 30
        total_h = content_h + 30
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        win_w = min(total_w, screen_w - 50)
        win_h = min(total_h, screen_h - 80)
        x = max((screen_w - win_w) // 2, 0)
        y = max((screen_h - win_h) // 2, 0)
        self.root.geometry(f"{win_w}x{win_h}+{x}+{y}")

    # Data sync
    def refresh_articles(self):
        idents = self.vm.refresh_articles(self.date_entry.get_date())
        self.article_listbox.delete(0, tk.END)
        for ident in idents:
            self.article_listbox.insert(tk.END, ident)

    def clear_fields(self):
        self.article_title.delete(0, "end")
        self.article_lead.delete(1.0, tk.END)
        self.article_content.delete(1.0, tk.END)
        self.article_url.delete(0, "end")
        self.image_url_entry.delete(0, "end")
        self.quelle_entry.delete(0, "end")
        self.vm.insert_infobox_content(None)

    def populate_form(self, data: ArticleFormData):
        self.clear_fields()
        if data.title:
            self.article_title.insert(0, data.title)
        if data.lead:
            self.article_lead.insert(1.0, data.lead)
        if data.content:
            self.article_content.insert(1.0, data.content)
        if data.image_url:
            self.image_url_entry.insert(0, data.image_url)
        if data.url:
            self.article_url.insert(0, data.url)
        if data.quelle:
            self.quelle_entry.insert(0, data.quelle)
        self.vm.insert_infobox_content(data.infobox)

    # Event handlers
    def on_date_selected(self):
        self.vm.save_current_pageflow()
        d = self.date_entry.get_date()
        self.vm.set_issue_date(d)
        self.refresh_articles()

    def on_save_article(self):
        form = ArticleFormData(
            title=self.article_title.get().strip(),
            lead=self.article_lead.get("1.0", "end").strip(),
            content=self.article_content.get("1.0", "end").strip(),
            url=self.article_url.get().strip(),
            image_url=self.image_url_entry.get().strip(),
            quelle=self.quelle_entry.get().strip(),
            quellenArt=self.comboQuellArt.get(),
            infobox=self.vm.infobox_content,
        )
        if not form.title:
            messagebox.showwarning("Warnung", "Titel fehlt.")
        if not form.quelle:
            messagebox.showwarning("Warnung", "Quellenangabe fehlt")
        error, idents = self.vm.save_article(form, self.date_entry.get_date())
        if error:
            messagebox.showerror("Fehler", error)
            return
        self.article_listbox.delete(0, tk.END)
        for ident in idents:
            self.article_listbox.insert(tk.END, ident)
        self.clear_fields()

    def on_add_category(self):
        selected_text = self.combobox_category.get()
        sel = self.article_listbox.curselection()
        insert_index = min(sel) if sel else None
        idents, new_sel = self.vm.add_category(selected_text, insert_index, sel)
        self.article_listbox.delete(0, tk.END)
        for ident in idents:
            self.article_listbox.insert(tk.END, ident)
        if new_sel:
            self.article_listbox.selection_clear(0, tk.END)
            for i in new_sel:
                self.article_listbox.selection_set(i)

    def on_save_weather_block(self):
        fn = self.vm.save_weather_block(self.date_entry.get_date())
        messagebox.showinfo("Wetter gespeichert", fn)

    def on_save_agenda_block(self):
        fn, idents = self.vm.save_agenda_block(self.date_entry.get_date())
        messagebox.showinfo("Agenda gespeichert.", fn)
        self.article_listbox.delete(0, tk.END)
        for ident in idents:
            self.article_listbox.insert(tk.END, ident)

    def on_fetch_crossteaser(self):
        url = self.article_url.get().strip()
        form, qart = self.vm.fetch_crossteaser(url)
        self.populate_form(form)
        self.comboQuellArt.set(qart)

    def on_copy_online_article(self):
        url = self.article_url.get().strip()
        form, qart = self.vm.copy_online_article(url)
        self.populate_form(form)
        self.comboQuellArt.set(qart)

    def on_move_up(self):
        sel = self.article_listbox.curselection()
        idents, new_sel = self.vm.move_up(sel)
        self.article_listbox.delete(0, tk.END)
        for ident in idents:
            self.article_listbox.insert(tk.END, ident)
        if new_sel:
            self.article_listbox.selection_set(min(new_sel), max(new_sel))

    def on_move_down(self):
        sel = self.article_listbox.curselection()
        idents, new_sel = self.vm.move_down(sel)
        self.article_listbox.delete(0, tk.END)
        for ident in idents:
            self.article_listbox.insert(tk.END, ident)
        if new_sel:
            self.article_listbox.selection_set(min(new_sel), max(new_sel))

    def on_generate_today(self):
        sel = self.article_listbox.curselection()
        if not sel:
            sel = tuple(range(self.article_listbox.size()))
        self.vm.generate_today(self.date_entry.get_date(), self.nr_entry.get(), sel)

    def on_upload_today(self):
        try:
            url = self.vm.upload_today()
        except Exception as e:
            messagebox.showerror("Fehler", str(e))
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(url)
        messagebox.showinfo("Copied to clipboard", url)

    def on_article_selected(self):
        selected_items = set(self.article_listbox.curselection())
        new_selection = selected_items - getattr(self, "previous_selection", set())
        if len(new_selection) > 0:
            selection = sorted(new_selection)[0]
            # find element type by filename only for Article elements: viewmodel returns populated form if possible
            # we optimistically try to load by filename (works because identifiers for Article is filename)
            try:
                data = self.vm.populate_form_by_filename(self.vm.pageflow.elements()[selection].ident(), self.date_entry.get_date())
                self.populate_form(data)
            except Exception as e:
                logging.error(e.message)
                pass
        self.previous_selection = selected_items

    def on_delete_selected(self, event=None):
        sel = self.article_listbox.curselection()
        idents = self.vm.delete_selected(sel)
        self.article_listbox.delete(0, tk.END)
        for ident in idents:
            self.article_listbox.insert(tk.END, ident)

    def on_load_rss_clicked(self):
        lst = self.vm.load_rss(self.rss_url_entry.get())
        self.rss_listbox.delete(0, tk.END)
        for line in lst:
            self.rss_listbox.insert(tk.END, line)

    def on_import_rss_article(self):
        sel = self.rss_listbox.curselection()
        if not sel:
            return
        data = self.vm.import_rss_article(sel[0])
        self.populate_form(data)
        self.comboQuellArt.set(self.vm.quellenarten["quelle"])

    def insert_infobox_into_article(self, content):
        self.vm.insert_infobox_content(content)

    def _on_closing(self):
        self.vm.save_current_pageflow()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
