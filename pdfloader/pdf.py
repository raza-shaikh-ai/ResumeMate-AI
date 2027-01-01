from docling.document_converter import DocumentConverter
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import PdfFormatOption
from docling.datamodel.base_models import InputFormat
import fitz
import re
from urllib.parse import urlparse


def _extract_text_pymupdf(pdf: str) -> str:
    with fitz.open(pdf) as doc:
        return "\n\n".join(page.get_text() for page in doc)


def _is_domain(netloc: str, domain: str) -> bool:
    host = netloc.split(":", 1)[0].lower().rstrip(".")
    return host == domain or host.endswith(f".{domain}")


def pdf_to_text(pdf):
    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = False

    docling_text = ""
    try:
        converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
            }
        )
        result = converter.convert(pdf)
        docling_text = result.document.export_to_markdown() or ""
    except Exception as e:
        print(f"Docling conversion failed: {e}")

    clean_docling = docling_text.strip().replace("<!-- image -->", "").strip()
    if not clean_docling or len(clean_docling) < 50:
        print("Docling text is empty or too short. Falling back to PyMuPDF.")
        docling_text = _extract_text_pymupdf(pdf)

    all_uris = []
    with fitz.open(pdf) as pdf_doc:
        for page in pdf_doc:
            for link in page.get_links():
                if link.get("uri"):
                    all_uris.append(link["uri"])

    final_text = docling_text

    for uri in all_uris:
        escaped_uri = re.escape(uri)
        final_text = re.sub(
            r'(?<!\[)' + escaped_uri + r'(?!\]\()',
            lambda _m, u=uri: f'[{u}]({u})',
            final_text,
        )

    linkedin_uri = None
    github_uri = None
    for uri in all_uris:
        parsed = urlparse(uri)
        if _is_domain(parsed.netloc, "linkedin.com"):
            linkedin_uri = uri
        if _is_domain(parsed.netloc, "github.com"):
            github_uri = uri

    if linkedin_uri:
        final_text = re.sub(
            r'LinkedIn: ([^\s|]+)',
            lambda m, u=linkedin_uri: f'LinkedIn: [{m.group(1)}]({u})',
            final_text,
        )

    if github_uri:
        final_text = re.sub(
            r'GitHub: ([^\s|]+)',
            lambda m, u=github_uri: f'GitHub: [{m.group(1)}]({u})',
            final_text,
        )

    return final_text
