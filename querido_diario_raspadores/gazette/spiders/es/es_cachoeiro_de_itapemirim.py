import datetime

import scrapy

from gazette.spiders.base.diario_index import BaseDiarioIndexSpider
from gazette.utils.dates import yearly_sequence


class EsCachoeiroDeItapemirimSpider(BaseDiarioIndexSpider):
    TERRITORY_ID = "3201209"
    name = "es_cachoeiro_de_itapemirim"
    allowed_domains = ["diario.cachoeiro.es.gov.br"]
    start_date = datetime.date(2000, 2, 2)
    BASE_URL = "https://diario.cachoeiro.es.gov.br/dio/home/diario_oficial"

    async def start(self):
        # Este site não filtra por data, só por ano
        for year in yearly_sequence(self.start_date, self.end_date):
            yield scrapy.FormRequest(
                self.BASE_URL, method="GET", formdata={"ano": str(year)}
            )
