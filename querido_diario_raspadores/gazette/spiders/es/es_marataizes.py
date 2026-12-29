import datetime

from gazette.spiders.base.diario_index import BaseDiarioIndexSpider


class EsMarataizesSpider(BaseDiarioIndexSpider):
    TERRITORY_ID = "3203320"
    name = "es_marataizes"
    allowed_domains = ["marataizes.es.gov.br"]
    start_date = datetime.date(2007, 1, 2)
    BASE_URL = "https://www.marataizes.es.gov.br/diario_oficial"
