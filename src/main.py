import time
import tkinter as tk
from tkinter import ttk, messagebox

import config
from tkcalendar import DateEntry
import locale
from ftplib import FTP_TLS

import jotform
from feed import load_rss

# --- Konstanten / Konfiguration ---
from articles import *
import article_saveload
import online_article
import shortify
from article_codec import articleFilenameFromTitle
from pageflow import *
from pdf_today import PdfToday
import ui_stuff
import wetter_fetcher_and_article
import util

import sudoku

pageflow = PageFlow()
infobox_content = None # Zwischenspeicher, da Editor in anderem Fenster stattfindet.

QUELLENARTEN = {"quelle": "Quelle",
                "weiterlesen": "Weiterlesen bei",
                "infolink": "Link für Infos"}

def getExistingFolderFromDate():
    return getCreateFolderFromDate(date_entry.get_date())

# --- GUI-Funktionen ---

def save_article():
    title = article_title.get().strip()
    lead = article_lead.get("1.0", "end").strip()
    content = article_content.get("1.0", "end").strip()
    url = article_url.get().strip()
    image_url = image_url_entry.get().strip()
    quelle = quelle_entry.get().strip()
    quellenArt = comboQuellArt.get()

    if title:
        fname = articleFilenameFromTitle(title)
    else:
        messagebox.showwarning("Warnung", "Titel fehlt.")
        fname = articleFilenameFromTitle(str(int(time.time())))
    if not quelle:
        messagebox.showwarning("Warnung", "Quellenangabe fehlt")
    if quellenArt == QUELLENARTEN['weiterlesen'] and not url:
        messagebox.showwarning("Fehler", "Link zum Weiterlesen fehlt")
        return

    # Dateiname sicher machen
    folder = getExistingFolderFromDate()
    article_filename = os.path.join(folder, fname)
    article_dict = {"title": title, "lead": lead, "image": image_url, "content": content, "url": url,
                    "quelle": quelle, "quellenArt": quellenArt, "infobox": infobox_content}
    replace_image_url_with_download_image(article_dict)
    replace_article_url_with_shortified_url(article_dict)
    save_as_tex_and_json(article_dict, article_filename)
    pageflow.add(Article(fname))
    refresh_article_ui()
    felder_loeschen()


def add_category():
    selected_text = combobox.get()
    # Baustein erstellen
    if selected_text == "Spaltenumbruch":
        elem = ColumnBreak()
    else:
        elem = CategoryMarker(selected_text)

    # Vor dem ersten ausgewählten Element einfügen; ohne Auswahl ans Ende
    sel = article_listbox.curselection()
    insert_index = min(sel) if sel else None
    if insert_index is not None:
        pageflow.insert_at(insert_index, elem)
    else:
        pageflow.add(elem)

    # UI aktualisieren und Auswahl beibehalten/erweitern
    refresh_article_ui()
    if insert_index is not None:
        # Vorherige Auswahl um +1 ab insert_index verschieben und neu eingefügtes Element selektieren
        article_listbox.selection_clear(0, tk.END)
        for i in sel:
            article_listbox.selection_set(i + 1 if i >= insert_index else i)
        article_listbox.selection_set(insert_index)


def felder_loeschen():
    global infobox_content
    article_title.delete(0, "end")
    article_lead.delete(1.0, tk.END)
    article_content.delete(1.0, tk.END)
    article_url.delete(0, "end")
    image_url_entry.delete(0, "end")
    quelle_entry.delete(0, "end")
    infobox_content = None


def save_weather_block():
    date = date_entry.get_date()
    weather_filename = wetter_fetcher_and_article.fetch_weather_and_save(date)
    messagebox.showinfo("Wetter gespeichert", weather_filename)


def save_agenda_block():
    date = date_entry.get_date()

    # fetch data
    agenda_filename = jotform.download_and_save_agenda_as_article(date)

    messagebox.showinfo("Agenda gespeichert.", agenda_filename)
    pageflow.add(Article(agenda_filename))
    refresh_articles()

def refresh_article_ui():
    article_listbox.delete(0, tk.END)
    for elem in pageflow.elements():
        identifier = elem.ident()
        article_listbox.insert(tk.END, identifier)


def dateSelected():
    selected_date = date_entry.get_date()
    getCreateFolderFromDate()
    util.issue_date_time = selected_date
    refresh_articles()

def refresh_articles():
    pageflow.refreshArticles(getCreateFolderFromDate(util.issue_date_time))
    refresh_article_ui()


def populate_form_from_dict(article_dict: dict):
    global infobox_content
    felder_loeschen()
    if "title" in article_dict:
        article_title.insert(0, article_dict["title"])
    if "lead" in article_dict:
        article_lead.insert(1.0, article_dict["lead"])
    article_content.insert(1.0, article_dict["content"])
    if "image" in article_dict and article_dict["image"]:
        image_url_entry.insert(0, article_dict["image"])
    if "url" in article_dict:
        article_url.insert(0, article_dict["url"])
    if "quelle" in article_dict:
        quelle_entry.insert(0, article_dict["quelle"])
    if "infobox" in article_dict:
        infobox_content = article_dict["infobox"]


def populate_form(article_filename):
    article_path = os.path.join(getExistingFolderFromDate(), article_filename)
    article_dict = article_saveload.article_load(f"{article_path}.json")
    populate_form_from_dict(article_dict)


def fetch_crossTeaser():
    url = article_url.get().strip()
    article_data = online_article.fetch_crossteaser_data(url)
    for k in article_data:
        print(k, article_data[k])
    # Map to my fields
    article_data["content"] = article_data["description"]
    article_data["quelle"] = article_data["site_name"]
    link = shortify.create_shortlink_or_get_from_db(article_data["url"], article_data["title"])
    article_data["url"] = link
    if "image" in article_data:
        del(article_data["image"])  # um nicht gegen Copyright zu verstossen
    populate_form_from_dict(article_data)
    comboQuellArt.set(QUELLENARTEN['weiterlesen'])

def copy_online_article():
    url = article_url.get().strip()
    article_data = online_article.copy_online_article(url)
    populate_form_from_dict(article_data)
    comboQuellArt.set(QUELLENARTEN['quelle'])
    pass

def move_up():
    sel = article_listbox.curselection()
    if not sel:
        return
    pageflow.move_up(sel)
    refresh_article_ui()
    newSel = [i - 1 for i in sel]
    article_listbox.selection_set(min(newSel), max(newSel))


def move_down():
    sel = article_listbox.curselection()
    if not sel:
        return
    pageflow.move_dn(sel)
    refresh_article_ui()
    newSel = [i + 1 for i in sel]
    article_listbox.selection_set(min(newSel), max(newSel))

pdf_ausgabe: PdfToday = None

def generate_today():
    global pdf_ausgabe
    pdf_ausgabe = PdfToday(getExistingFolderFromDate(), date_entry.get_date(), nr_entry.get())
    selected_indices = article_listbox.curselection()
    if not selected_indices:
        selected_indices = range(article_listbox.size())
    pdf_ausgabe.generate_today(pageflow, selected_indices)


def upload_today_and_add_to_clipboard(pdfAusgabe: PdfToday, tk: tk.Tk):
    ftp = FTP_TLS(config.ftp_host)
    ftp.login(user=config.ftp_user, passwd=config.ftp_pw)
    # IMPORTANT: secure both control & data channels
    ftp.prot_p()

    with open(pdfAusgabe.pdf_path, "rb") as file:
        ftp.storbinary(f"STOR {pdfAusgabe.pdf_filename}", file)
    with open(pdfAusgabe.pdf_path, "rb") as file:
        ftp.storbinary(f"STOR aktuelle.pdf", file)

    ftp.quit()
    print(f"Updloaded file {pdfAusgabe.pdf_path}")
    # Clipboard
    tk.clipboard_clear()
    tk.clipboard_append(f"https://{config.domain}/ausgaben/{pdfAusgabe.pdf_filename}")
    messagebox.showinfo("Copied to clipboard", tk.clipboard_get())


previous_selection = set()


def article_selected():
    global previous_selection
    selected_items = set(article_listbox.curselection())
    new_selection = selected_items - previous_selection
    if len(new_selection) > 0:

        selection = new_selection.pop()
        element = pageflow.elements()[selection]
        if type(element) == Article:
            populate_form(element.filename)
    previous_selection = selected_items


def delete_selected(event=None):
    selected = list(article_listbox.curselection())
    if not selected:
        return
    # Wichtig: rückwärts löschen!
    for index in reversed(selected):
        pageflow.removeArticle(index)
        article_listbox.delete(index)

rss_articles: list[dict] = []

def load_rss_clicked():
    global rss_articles
    feed_src = {"url": rss_url_entry.get(), "quelle": "RSS Feed"}
    rss_articles = load_rss(feed_src)
    rss_listbox.delete(0, tk.END)
    for a in rss_articles:
        rss_listbox.insert(tk.END, a["published"] + " " + a["title"])


def import_rss_article():
    sel: list[int] = rss_listbox.curselection()
    if not sel:
        return

    x: int = sel[0]
    article: dict = rss_articles[x]

    populate_form_from_dict(article)
    comboQuellArt.set(QUELLENARTEN['quelle'])

def insert_infobox_into_article(content):
    global infobox_content
    infobox_content = content

def on_closing():
    pageflow.save_pageflow(getExistingFolderFromDate())
    root.destroy()

def gen_sudoku():
    universal_pageflow_element = Universal("u_sudoku.tex")
    filepath = os.path.join(getExistingFolderFromDate(), universal_pageflow_element.filename)
    sudoku.generate_and_save_sudoku_tex(filepath, show_solution=False, title="Sudoku")
    pageflow.add(universal_pageflow_element)
    refresh_article_ui()

logging.basicConfig(level=logging.INFO)

locale.setlocale(locale.LC_TIME, "de_CH")

# Mausrad-Scroll-Unterstützung
def _is_descendant(w, ancestor):
    while w is not None:
        if w == ancestor:
            return True
        w = getattr(w, "master", None)
    return False


def _on_mousewheel(event):
    # Nur scrollen, wenn der Cursor über dem scrollbaren Bereich ist und das Ziel-Widget
    # nicht selbst per Mausrad scrollt (z.B. Text, Listbox, Combobox, Treeview).
    try:
        wclass = event.widget.winfo_class()
    except Exception:
        wclass = ""
    if wclass in ("Text", "Listbox", "TCombobox", "Treeview"):
        return
    if not (_is_descendant(event.widget, scrollable_frame) or event.widget == canvas):
        return

    if hasattr(event, "delta") and event.delta:
        # Windows/macOS
        canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
    elif hasattr(event, "num"):
        # Linux (Button-4 = up, Button-5 = down)
        if event.num == 4:
            canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            canvas.yview_scroll(1, "units")

# --- GUI Setup ---
root = tk.Tk()
root.title("Zeitungs-Generator mit Wetter & Datum")

# Scrollbarer Hauptbereich
main_frame = tk.Frame(root)
main_frame.pack(fill="both", expand=True)

canvas = tk.Canvas(main_frame)
canvas.pack(side="left", fill="both", expand=True)

scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
scrollbar.pack(side="right", fill="y")

canvas.configure(yscrollcommand=scrollbar.set)
canvas.bind(
    "<Configure>",
    lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
)

scrollable_frame = tk.Frame(canvas)
canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")

# Mausrad-Events für das Scrollen des Canvas global binden (plattformübergreifend)
root.bind_all("<MouseWheel>", _on_mousewheel)  # Windows/macOS
root.bind_all("<Button-4>", _on_mousewheel)    # Linux scroll up
root.bind_all("<Button-5>", _on_mousewheel)    # Linux scroll down

# Datumsauswahl
date_frame = tk.Frame(scrollable_frame)
date_frame.pack(padx=10, pady=5)
tk.Label(date_frame, text="Nr.:").pack(side="left")
nr_entry = tk.Entry(date_frame)
nr_entry.insert(tk.END, "0")
nr_entry.pack(side="left")
tk.Label(date_frame, text="Datum:").pack(side="left")
date_entry = DateEntry(date_frame, date_pattern="dd.mm.yyyy")
date_entry.set_date(datetime.now() + timedelta(hours=12))
date_entry.pack(side="left")
date_entry.bind("<<DateEntrySelected>>", lambda d: dateSelected())

# Artikelbereich
artf = tk.LabelFrame(scrollable_frame, text="Artikel", padx=5, pady=5)
artf.pack(fill="both", expand=True, padx=10, pady=5)
tk.Label(artf, text="Titel:").pack(anchor="w")
article_title = tk.Entry(artf, width=80)
article_title.pack(fill="x", padx=5, pady=2)
tk.Label(artf, text="Lead:").pack(anchor="w")
article_lead = tk.Text(artf, height=3)
article_lead.pack(fill="x", padx=5, pady=2)
tk.Label(artf, text="Inhalt:").pack(anchor="w")
article_content = tk.Text(artf, height=6)
article_content.pack(fill="x", padx=5, pady=2)
tk.Label(artf, text="URL (optional):").pack(anchor="w")
article_url = tk.Entry(artf, width=80)
article_url.pack(fill="x", padx=5, pady=2)
tk.Label(artf, text="Image-URL (optional):").pack(anchor="w")
image_url_entry = tk.Entry(artf, width=80)
image_url_entry.pack(fill="x", padx=5, pady=2)

# Quellen / Links / Weiterlesen
quellFrame = tk.Frame(artf)
quellFrame.pack(fill="x")
tk.Label(quellFrame, text="Angezeigte Quelle / URL:").pack(anchor="w")
quelle_entry = tk.Entry(quellFrame)
quelle_entry.pack(side="left", fill="x", expand=True, padx=5, pady=2)
comboQuellArt = ttk.Combobox(quellFrame, state="readonly", values=list(QUELLENARTEN.values()))
comboQuellArt.set("Quelle")
comboQuellArt.pack(side="right", padx=5, pady=5)

tk.Button(artf, text="Artikel speichern", command=save_article).pack(pady=5, side="left")
tk.Button(artf, text="Fetch cross teaser", command=fetch_crossTeaser).pack(pady=5, side="left")
tk.Button(artf, text="Copy online article", command=copy_online_article).pack(pady=5, side="left")
tk.Button(artf, text="Infobox einfügen", command=(lambda: ui_stuff.open_infobox_popup(root, insert_infobox_into_article, infobox_content))).pack(pady=5, side="left")
tk.Button(artf, text="Felder löschen", command=felder_loeschen).pack(pady=5)

l2rFrame = tk.Frame(scrollable_frame)
l2rFrame.pack()
rf = tk.LabelFrame(l2rFrame, text="Bausteine", padx=5, pady=5)
rf.pack(side="left", padx=10, pady=5)
combobox = ttk.Combobox(rf)
combobox.pack(side="left", pady=5)
combobox["values"] = ["Meldungen", "Meinungen", "Spaltenumbruch"]
tk.Button(rf, text="Baustein einfügen", command=add_category).pack(pady=5)

# Wetterbereich
wf = tk.LabelFrame(l2rFrame, text="Wetter (wird automatisch geladen)", padx=5, pady=5)
wf.pack(side="left", padx=10, pady=5)
tk.Button(wf, text="Wetter für Datum speichern", command=save_weather_block).pack()

# Agenda
af = tk.LabelFrame(l2rFrame, text="Agenda", padx=5, pady=5)
af.pack(side="left", padx=10, pady=5)
tk.Button(af, text="Agenda erstellen", command=save_agenda_block).pack()

btn_sudoku = tk.Button(l2rFrame, text="Sudoku generieren", command=gen_sudoku)
btn_sudoku.pack(pady=5)

# Auswahl und Reihenfolge der Artikel
self = tk.LabelFrame(scrollable_frame, text="Artikel für Tagesausgabe", padx=5, pady=5)
self.pack(fill="both", expand=True, padx=10, pady=5)
article_listbox = tk.Listbox(self, selectmode=tk.MULTIPLE, width=60, height=8)
article_listbox.pack(side="left", fill="both", expand=True)
article_listbox.bind("<<ListboxSelect>>", lambda e: article_selected())
article_listbox.bind("<Delete>", delete_selected)
btnf = tk.Frame(self)
btnf.pack(side="right", fill="y")
tk.Button(btnf, text="↑", command=move_up).pack(fill="x")
tk.Button(btnf, text="↓", command=move_down).pack(fill="x")
tk.Button(btnf, text="Tagesausgabe erzeugen", command=generate_today).pack(pady=10)
tk.Button(btnf, text="Tagesausgabe hochladen", command=lambda: upload_today_and_add_to_clipboard(pdf_ausgabe, root)).pack(pady=10)

# RSS Feed
rss_frame = tk.LabelFrame(scrollable_frame, text="RSS-Feeds", padx=5, pady=5)
rss_frame.pack(fill="both", padx=10, pady=5)

rss_url_entry = tk.Entry(rss_frame, width=60)
rss_url_entry.insert(0, "https://www.sg.ch/sicherheit/kantonspolizei/_jcr_content/NewsPar.RssFeed.qualident__item0.rdf")
rss_url_entry.pack(side="left", padx=5)

tk.Button(rss_frame, text="RSS laden", command=load_rss_clicked).pack(side="left")

rss_listbox = tk.Listbox(scrollable_frame, height=8, width=90)
rss_listbox.pack(fill="x", padx=10, pady=5)

tk.Button(scrollable_frame, text="Artikel übernehmen", command=import_rss_article).pack(pady=5)

# Beim Start vorhandene Artikel laden
refresh_articles()


def _adapt_window_size():
    # Fenstergrösse an Inhalte anpassen (und auf Bildschirmgrösse beschränken)
    root.update_idletasks()
    content_w = scrollable_frame.winfo_reqwidth()
    content_h = scrollable_frame.winfo_reqheight()
    scrollbar_w = scrollbar.winfo_reqwidth()
    total_w = content_w + scrollbar_w + 30
    total_h = content_h + 30
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    win_w = min(total_w, screen_w - 50)
    win_h = min(total_h, screen_h - 80)
    x = max((screen_w - win_w) // 2, 0)
    y = max((screen_h - win_h) // 2, 0)
    root.geometry(f"{win_w}x{win_h}+{x}+{y}")


_adapt_window_size()

root.protocol("WM_DELETE_WINDOW", on_closing)

root.mainloop()