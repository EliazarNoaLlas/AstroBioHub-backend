import xml.etree.ElementTree as Et
from typing import Optional, List


def extract_pmcid_from_url(url: str) -> Optional[str]:
    """Extrae PMCID de URL de PMC"""
    import re
    if 'pmc/articles/PMC' in url:
        match = re.search(r'PMC(\d+)', url)
        if match:
            return f"PMC{match.group(1)}"
    return None


def parse_article_extended(xml_text: str) -> dict:
    """
    Parsea XML de PMC y devuelve datos extendidos:
    - título, journal, año, doi, autores
    - abstract
    - secciones principales
    """
    root = Et.fromstring(xml_text)
    article_meta = root.find(".//article-meta")

    # Datos básicos
    title_el = article_meta.find(".//title-group/article-title")
    title = "".join(title_el.itertext()).strip() if title_el is not None else None

    journal_el = root.find(".//journal-title")
    journal = journal_el.text if journal_el is not None else None

    year_el = article_meta.find(".//pub-date/year")
    year = year_el.text if year_el is not None else None

    doi_el = article_meta.find(".//article-id[@pub-id-type='doi']")
    doi = doi_el.text if doi_el is not None else None

    # Autores
    authors = []
    for contrib in article_meta.findall(".//contrib[@contrib-type='author']"):
        surname = contrib.find("name/surname")
        given_names = contrib.find("name/given-names")
        author_name = ""
        if given_names is not None:
            author_name += given_names.text + " "
        if surname is not None:
            author_name += surname.text
        if author_name.strip():
            authors.append(author_name.strip())

    # Abstract
    abstract_el = article_meta.find(".//abstract")
    abstract = " ".join(abstract_el.itertext()).strip() if abstract_el is not None else None

    # Secciones principales
    sections = {}
    for sec in root.findall(".//body/sec"):
        title_el = sec.find("title")
        if title_el is not None:
            sec_title = "".join(title_el.itertext()).strip()
        else:
            continue

        paragraphs = []
        for p in sec.findall("p"):
            paragraphs.append(" ".join(p.itertext()).strip())
        sec_text = "\n".join(paragraphs)

        sections[sec_title] = sec_text

    return {
        "title": title,
        "journal": journal,
        "year": year,
        "doi": doi,
        "authors": authors,
        "abstract": abstract,
        "sections": sections
    }


def get_introduction(xml_text: str) -> Optional[str]:
    """Extrae la sección Introduction"""
    root = Et.fromstring(xml_text)

    for sec in root.findall(".//body/sec"):
        title_el = sec.find("title")
        if title_el is not None:
            sec_title = "".join(title_el.itertext()).strip().lower()
            if "introduction" in sec_title:
                paragraphs = []
                for p in sec.findall("p"):
                    paragraphs.append(" ".join(p.itertext()).strip())
                return "\n".join(paragraphs)

    return None


def get_materials_and_methods(xml_text: str) -> Optional[dict]:
    """Extrae la sección Materials and Methods"""
    root = Et.fromstring(xml_text)

    for sec in root.findall(".//body/sec"):
        title_el = sec.find("title")
        if title_el is not None:
            sec_title = "".join(title_el.itertext()).strip().lower()
            if ("materials" in sec_title and "methods" in sec_title) or sec_title == "methods":
                result = {
                    "title": sec_title,
                    "paragraphs": [],
                    "subsections": []
                }

                for p in sec.findall("p"):
                    result["paragraphs"].append(" ".join(p.itertext()).strip())

                for subsec in sec.findall("sec"):
                    sub_title_el = subsec.find("title")
                    subtitle = "".join(sub_title_el.itertext()).strip() if sub_title_el is not None else "Untitled"

                    sub_paragraphs = []
                    for p in subsec.findall(".//p"):
                        sub_paragraphs.append(" ".join(p.itertext()).strip())

                    result["subsections"].append({
                        "subtitle": subtitle,
                        "paragraphs": sub_paragraphs
                    })

                return result

    return None


def get_results_section(xml_text: str) -> Optional[str]:
    """Extrae la sección de Results"""
    root = Et.fromstring(xml_text)

    for sec in root.findall(".//body/sec"):
        title_el = sec.find("title")
        if title_el is not None:
            sec_title = "".join(title_el.itertext()).strip().lower()
            if "result" in sec_title:
                paragraphs = []
                for p in sec.findall(".//p"):
                    paragraphs.append(" ".join(p.itertext()).strip())
                return "\n".join(paragraphs)

    return None


def get_conclusions(xml_text: str) -> Optional[str]:
    """Extrae la sección de Conclusions/Discussion"""
    root = Et.fromstring(xml_text)

    for sec in root.findall(".//body/sec"):
        title_el = sec.find("title")
        if title_el is not None:
            sec_title = "".join(title_el.itertext()).strip().lower()
            if "conclusion" in sec_title or "discussion" in sec_title:
                paragraphs = []
                for p in sec.findall(".//p"):
                    paragraphs.append(" ".join(p.itertext()).strip())
                return "\n".join(paragraphs)

    return None


def extract_figures_with_links(xml_text: str, pmcid: str) -> List[dict]:
    """Extrae figuras con sus enlaces"""
    root = Et.fromstring(xml_text)
    figuras = []

    for fig in root.findall(".//fig"):
        fig_id = fig.get("id", "sin_id")
        label = (fig.findtext("label") or "").strip()
        caption_title = (fig.findtext("caption/title") or "").strip()
        caption_p = (fig.findtext("caption/p") or "").strip()

        fig_url = f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/figure/{fig_id}/"

        figuras.append({
            "id": fig_id,
            "label": label,
            "title": caption_title,
            "description": caption_p,
            "url": fig_url
        })

    return figuras