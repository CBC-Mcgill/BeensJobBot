import html
import re
from typing import List
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ..models import Job
from .base import ParserStrategy

TAG_RE = re.compile(r"<[^>]+>")
DROP_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "ref"}


def strip_tags(value: str) -> str:
    return html.unescape(TAG_RE.sub("", value)).strip()


def _strip_tracking(url: str) -> str:
    parts = urlsplit(url)
    q = [
        (key, val)
        for (key, val) in parse_qsl(parts.query, keep_blank_values=True)
        if key not in DROP_PARAMS
    ]
    new_query = urlencode(q, doseq=True)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, parts.fragment))


def extract_apply_url(app_cell_html: str) -> str:
    for match in re.finditer(
        r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        app_cell_html,
        flags=re.I | re.S,
    ):
        href, inner = match.group(1), match.group(2)
        if re.search(r'alt\s*=\s*["\']Apply["\']', inner, flags=re.I):
            return _strip_tracking(href)

    match = re.search(r'<a\b[^>]*href="([^"]+)"', app_cell_html, flags=re.I)
    return _strip_tracking(match.group(1)) if match else ""


class SimplifyMarkdownParser(ParserStrategy):
    def parse(self, payload: str) -> List[Job]:
        lines = payload.splitlines()
        jobs: List[Job] = []

        current_category = "Unknown"
        last_company = ""

        in_table = False
        in_tbody = False
        collecting_tr = False
        tr_buf: List[str] = []

        i = 0
        while i < len(lines):
            line = lines[i].strip()

            if line.startswith("## "):
                current_category = strip_tags(line.lstrip("#").strip())
                i += 1
                continue

            if line.lower().startswith("<table"):
                in_table = True
                in_tbody = False
                i += 1
                continue
            if in_table and line.lower().startswith("</table"):
                in_table = False
                in_tbody = False
                i += 1
                continue

            if not in_table:
                i += 1
                continue

            if line.lower().startswith("<tbody"):
                in_tbody = True
                i += 1
                continue
            if line.lower().startswith("</tbody"):
                in_tbody = False
                i += 1
                continue
            if not in_tbody:
                i += 1
                continue

            if line.lower().startswith("<tr"):
                collecting_tr = True
                tr_buf = [line]
                i += 1
                continue

            if collecting_tr:
                tr_buf.append(line)
                if line.lower().startswith("</tr"):
                    collecting_tr = False
                    row_html = "\n".join(tr_buf)

                    if re.search(r"<th\b", row_html, flags=re.I):
                        i += 1
                        continue

                    tds = re.findall(r"<td\b[^>]*>(.*?)</td>", row_html, flags=re.I | re.S)
                    if len(tds) >= 5:
                        company_cell, role_cell, loc_cell, app_cell, age_cell = tds[:5]

                        age_text = strip_tags(age_cell).lower().replace(" ", "")
                        if age_text and not age_text.startswith("0d"):
                            return jobs

                        company_text = strip_tags(company_cell)
                        if company_text == "↳":
                            company = last_company
                        else:
                            company = company_text
                            if company:
                                last_company = company

                        role = strip_tags(role_cell)
                        location = strip_tags(loc_cell)
                        apply_url = extract_apply_url(app_cell)

                        if company and role and location and apply_url:
                            jobs.append(
                                Job(
                                    company=company,
                                    role=role,
                                    location=location,
                                    apply_url=apply_url,
                                    category=current_category,
                                )
                            )

                    i += 1
                    continue

            i += 1

        return jobs
