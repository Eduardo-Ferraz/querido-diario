import asyncio
from datetime import date

import pytest
from scrapy.http import HtmlResponse

from gazette.spiders.base.diario_index import BaseDiarioIndexSpider

URL = "https://prefeitura.example/diario_oficial"


class ExampleSpider(BaseDiarioIndexSpider):
    TERRITORY_ID = "3200706"
    name = "es_exemplo"
    allowed_domains = ["prefeitura.example"]
    start_date = date(2015, 1, 1)
    BASE_URL = URL


def table_edition(title, summary="", href="/uploads/diario.pdf"):
    link = f'<a href="{href}">Visualizar</a>' if href else ""
    return (
        '<table class="tabeladocumento"><tr><td><strong> Diário Oficial n&deg; '
        f"{title}</strong></td></tr><tr><td>Resumo:</td><td>{summary}</td>"
        f"<td>{link}</td></tr></table>"
    )


def list_edition(title, note="", href="/uploads/diario.pdf"):
    return (
        f'<li><div><a href="{href}"><strong>Diário Oficial n&deg; {title}</strong>'
        f"<small>{note}</small></a></div>"
        '<div><a href="/diario_detalhes/1">Visualizar os atos</a></div></li>'
    )


def parse(*editions, next_page=None, start="2026-12-01", end="2026-12-31"):
    pagination = (
        f'<ul class="pagination"><li><a href="{next_page}" rel="next">&gt;</a></li></ul>'
        if next_page
        else ""
    )
    response = HtmlResponse(URL, body="".join(editions) + pagination, encoding="utf-8")
    return list(ExampleSpider(start=start, end=end).parse(response))


@pytest.mark.parametrize("make_edition", [table_edition, list_edition])
def test_reads_an_edition_in_both_layouts(make_edition):
    (gazette,) = parse(make_edition("1128 de\n   28/12/2026"))

    assert gazette["date"] == date(2026, 12, 28)
    assert gazette["edition_number"] == "1128"
    assert gazette["file_urls"] == ["https://prefeitura.example/uploads/diario.pdf"]
    assert gazette["is_extra_edition"] is False


@pytest.mark.parametrize(
    "raw_number, expected",
    [
        ("5977/A - Edição Extraordinária", "5977/A"),
        ("1.001", "1001"),
        ("Diário4280-28", "4280"),
        ("diario_julho_2010", ""),
        ("3128-V", "3128-V"),
        ("3310a", "3310a"),
        ("3067 EC", "3067 EC"),
        ("6073 Edição Especial", "6073"),
        ("Edição Especial", ""),
    ],
)
def test_edition_number(raw_number, expected):
    (gazette,) = parse(list_edition(f"{raw_number} de 28/12/2026"))

    assert gazette["edition_number"] == expected


@pytest.mark.parametrize(
    "edition, expected",
    [
        (list_edition("5977/A - Edição Extraordinéria de 28/12/2026"), True),
        (list_edition("7752 de 28/12/2026", note="Edição Extra"), True),
        (list_edition("5977/A de 28/12/2026"), True),
        (table_edition("146 - Suplemento de 28/12/2026"), True),
        (
            table_edition("1 de 28/12/2026", "DIÁRIO OFICIAL - EDIÇÃO COMPLEMENTAR"),
            True,
        ),
        (table_edition("1 de 28/12/2026", "DIÁRIO OFICIAL DO ES/EDIÇÃO EXTRA"), False),
        (table_edition("1 de 28/12/2026", "DIÁRIO OFICIAL - Complementar"), True),
        (
            table_edition(
                "1 de 09/12/2026", "Diário Oficial do dia 09/12/2026 - Complementação"
            ),
            True,
        ),
        (table_edition("1 de 28/12/2026", "DIÁRIO OFICIAL EXTRATO DE ATA"), False),
        (table_edition("1 de 28/12/2026", "LEI COMPLEMENTAR Nº 1"), False),
        (table_edition("1 de 28/12/2026", "EXTRATO DE CONTRATO"), False),
        (table_edition("1 de 28/12/2026", "CRÉDITO EXTRAORDINÁRIO"), False),
        (table_edition("1 de 28/12/2026", "CRÉDITO SUPLEMENTAR"), False),
    ],
)
def test_extra_edition(edition, expected):
    (gazette,) = parse(edition)

    assert gazette["is_extra_edition"] is expected


def test_accepts_the_file_extension_in_upper_case():
    (gazette,) = parse(list_edition("4648 de 28/12/2026", href="/uploads/D4648.PDF"))

    assert gazette["file_urls"] == ["https://prefeitura.example/uploads/D4648.PDF"]


def test_removes_the_parent_folder_from_the_file_url():
    (gazette,) = parse(
        list_edition(
            "3552 de 28/12/2026",
            href="https://prefeitura.example/../uploads/2009/D3552.pdf",
        )
    )

    assert gazette["file_urls"] == ["https://prefeitura.example/uploads/2009/D3552.pdf"]


@pytest.mark.parametrize("title", ["8", "8 de 00/00/0000"])
def test_a_title_without_a_date_does_not_stop_the_page(title):
    page = f"{URL}/index/10"
    gazette, request = parse(
        table_edition(title), table_edition("7 de 28/12/2026"), next_page=page
    )

    assert gazette["edition_number"] == "7"
    assert request.url == page


def test_skips_entries_without_a_file():
    gazettes = parse(
        table_edition("de 28/12/2026", href=None), table_edition("7 de 28/12/2026")
    )

    assert [gazette["edition_number"] for gazette in gazettes] == ["7"]


def test_ignores_another_edition_named_in_the_summary():
    gazettes = parse(
        table_edition(
            "1128 de 28/12/2026",
            "<strong>Errata do Diário Oficial n° 1127</strong>",
        )
    )

    assert [gazette["edition_number"] for gazette in gazettes] == ["1128"]


def test_reads_older_pages_until_the_start_date():
    page = f"{URL}/index/10"

    *_, request = parse(table_edition("3 de 02/12/2026"), next_page=page)
    assert request.url == page

    # Uma edição fora de ordem não encerra a coleta
    *_, request = parse(
        table_edition("2 de 30/11/2026"),
        table_edition("3 de 01/12/2026"),
        next_page=page,
    )
    assert request.url == page

    assert parse(table_edition("2 de 30/11/2026"), next_page=page) == []


def test_asks_the_site_for_the_period():
    async def collect(spider):
        return [request async for request in spider.start()]

    (request,) = asyncio.run(
        collect(ExampleSpider(start="2026-12-01", end="2026-12-28"))
    )

    assert request.url == f"{URL}?data1=01%2F12%2F2026&data2=28%2F12%2F2026"
