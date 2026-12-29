import datetime
import re

import scrapy
from scrapy.exceptions import NotConfigured

from gazette.items import Gazette
from gazette.spiders.base import BaseGazetteSpider


class BaseDiarioIndexSpider(BaseGazetteSpider):
    """
    Base para sites de prefeitura que listam os diários do mais novo para o mais
    antigo, 10 por página, com o número da página no fim do endereço
    (`/diario_oficial/index/10`, `/diario_oficial/index/20`...).

    Cada diário tem um título no formato "Diário Oficial n° 1234 de 31/12/2026" e o
    link do PDF.
    """

    power = "executive"

    def __init__(self, *args, **kwargs):
        if not hasattr(self, "BASE_URL"):
            raise NotConfigured("Please set a value for `BASE_URL`")

        super().__init__(*args, **kwargs)

    async def start(self):
        yield scrapy.FormRequest(
            self.BASE_URL,
            method="GET",
            formdata={
                "data1": self.start_date.strftime("%d/%m/%Y"),
                "data2": self.end_date.strftime("%d/%m/%Y"),
            },
        )

    def parse(self, response):
        dates = []

        for title in response.xpath(
            "//strong[starts-with(normalize-space(), 'Diário Oficial n°')]"
        ):
            title_text = title.xpath("string()").get()
            match = re.search(r"n°(.*)\sde\s+(\d{2}/\d{2}/\d{4})", title_text, re.S)
            try:
                date = datetime.datetime.strptime(match[2], "%d/%m/%Y").date()
            except (TypeError, ValueError):
                self.logger.warning(f"Título sem data válida: {title_text.strip()}")
                continue

            dates.append(date)
            if not self.start_date <= date <= self.end_date:
                continue

            edition = title.xpath("(ancestor::table | ancestor::li)[last()]")
            file_url = edition.xpath(".//a/@href[re:test(., '[.]pdf$', 'i')]").get()
            if not file_url:
                self.logger.warning(f"Sem arquivo no site: {title_text.strip()}")
                continue

            # Alguns números têm letra ("5977/A", "3128-V") e outros vêm com o nome
            # do arquivo ("diario_julho_2010")
            edition_number = re.search(
                r"(?<![\d_])\d[\d.]*(\s?[-/]?[a-z]{1,3}\b)?", match[1], re.I
            )
            # Cachoeiro numera as extras com "/A". O resumo pode citar "extrato de
            # contrato", "lei complementar" e "DIÁRIO OFICIAL DO ES/EDIÇÃO EXTRA", por
            # isso fora do título só vale o que vem logo depois de "edição" ou de
            # "Diário Oficial", como em "DIÁRIO OFICIAL - Complementar"
            is_extra_edition = re.search(
                r"extra|especial|suplemento|\d/A\b", title_text, re.I
            ) or re.search(
                r"(?<!/)\b(ed(ição|icao)?|oficial( do dia \S+)?)[\s-]+"
                r"(extra(?!t)|especial|complementa)",
                " ".join(edition.xpath(".//text()").getall()),
                re.I,
            )

            yield Gazette(
                date=date,
                edition_number=(
                    edition_number.group().replace(".", "") if edition_number else ""
                ),
                # O site de Cachoeiro recusa os endereços antigos, com "/../"
                file_urls=[response.urljoin(file_url).replace("/../", "/")],
                is_extra_edition=is_extra_edition is not None,
                power=self.power,
            )

        next_page = response.css("ul.pagination a[rel=next]::attr(href)").get()
        if next_page and max(dates, default=self.start_date) >= self.start_date:
            yield response.follow(next_page)
