# Codiert einen Artikel zu einer Tex-Datei
import os
import re
if not os.getenv("GITHUB_ACTIONS"):
    import qrcode


def _encode_special_chars(text: str):
    text = text.replace("%", "\\%")
    text = text.replace("&", "\\&")
    text = text.replace("_", "\\_")
    text = _replace_unwanted_unicode_characters(text)
    return text


def _replace_unwanted_unicode_characters(text: str) -> str:
    text = text.replace("\u2005", " ")  # spezielles Leerzeichen Four-Per-Em Space (verwendet auf admin.ch für Zahlen: 10 000)
    text = text.replace("\u0080", "")  # Lückenfüller-Zeichen. gesehen auf sg.ch; https://www.sg.ch/news/sgch_kantonspolizei/2025/12/wald-schoenengrund--verkehrsunfall-zwischen-bagger-und-auto---au.html
    text = text.replace("\u200B", "")  # Zero Width Space (ZWSP). Kommt oft vor bei Stadtpolizei St.Gallen
    return text


def _strip_scheme(url: str) -> str:
    return re.sub(r'(?i)^(?:[a-z][a-z0-9+.\-]*://)', "", url)


def _shorten_visible_links(text: str, max_visible_len: int = 20) -> str:
    """
    Shorten visible link text in content:
    - For \\href{url}{text}, replace text with [link] if url length > max_visible_len.
    - For plain URLs, replace the visible URL with [link] if its length > max_visible_len.
      (We do not wrap plain URLs into \\href to keep escaping consistent after earlier encoding.)
    """
    if not text:
        return text

    url_re = re.compile(r'(?i)\b(?:https?://|www\.)\S+')

    out: list[str] = []
    last_end = 0

    for m_url in url_re.finditer(text):
        # append text before the match
        out.append(text[last_end:m_url.start()])

        url_full = m_url.group(0)
        core = url_full.rstrip('.,);:!?]\'"')
        if len(_strip_scheme(core)) > max_visible_len:
            out.append("\\href{" + url_full + "}{link}")
        else:
            out.append(url_full)

        last_end = m_url.end()

    # append the remainder after the last match
    out.append(text[last_end:])

    return "".join(out)


def encode(filepath, article: dict, f):
    for part in article:
        if article[part]:
            article[part] = _encode_special_chars(article[part])
    if 'title' in article and article['title']:  # nicht vorh. in Agenda
        f.write(f"\\subsection*{{{article['title']}}}\n")
    if article.get('infobox'):
        f.write("\\begin{infobox}\n")
        f.write(f"{article['infobox']}\n")
        f.write("\\end{infobox}\n")
    if article.get('lead'):
        f.write(f"\\textbf{{{article['lead']}}}\n\n")
    if "image" in article and article["image"]:
        f.write(f"\\begin{{minipage}}{{\\columnwidth}}\n\\includegraphics[width =\\columnwidth]{{{article['image']}}}\n\\end{{minipage}}\n\n")
    content = _shorten_visible_links(article['content'])
    f.write(content + "\n")
    if article.get('quelle'):
        if 'url' in article and article['url']:
            qr_path = f"{filepath}_qr.png"
            href_begin = f"\\href{{https://{article['url']}}}{{"
            # QR-Code erzeugen TODO auslagern aus codec
            if not os.getenv("GITHUB_ACTIONS"):
                qr = qrcode.make(article['url'], border=0)
                qr.save(qr_path)
            # QR in Tex einbinden
            f.write("\\begin{flushright}\n")
            f.write(f"{href_begin}\\includegraphics[width=0.9cm]{{")
            f.write(f"{os.path.basename(qr_path)}")
            f.write("}}\n")  # href_end
            f.write("\\end{flushright}")
            f.write("\\vspace{-1.2cm}\n")
            f.write("\n")
        else:
            href_begin = "{"  # ohne Link
        f.write(f"{article['quellenArt']}:")
        if 'url' in article and article['url']:
            f.write("\\\\")  # wenn QR vorhanden, nutzen wir 2 Zeilen
        else:
            f.write(" ")
        f.write(f"\n{href_begin}{article['quelle']}")
        f.write("}\n")  # href_end
        f.write("\\\\\n\n")  # neue Zeile \\ und neue Zeilen im Quellcode \n


def articleFileStemFromTitle(titlefull: str) -> str:
    """ Mangles a file stem (filename without extenstion) from a title"""
    N_CHARACTERS = 20
    title = titlefull[:(N_CHARACTERS - 1)]
    title = _replace_unwanted_unicode_characters(title)
    title = title.replace('"', '_')
    title = title.replace('[', '_')
    title = title.replace(']', '_')
    title = title.replace('<', '_')
    title = title.replace('>', '_')
    title = title.replace(':', '_')
    title = title.replace('/', '_')
    title = title.replace('\\', '_')
    title = title.replace('|', '_')
    title = title.replace('?', '_')
    title = title.replace('*', '_')
    return f"a_{title.replace(' ', '_')}{len(titlefull)-N_CHARACTERS}"
