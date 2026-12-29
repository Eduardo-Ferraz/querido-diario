import datetime

from gazette.spiders.base.diario_index import BaseDiarioIndexSpider


class EsAtilioVivacquaSpider(BaseDiarioIndexSpider):
    TERRITORY_ID = "3200706"
    name = "es_atilio_vivacqua"
    allowed_domains = ["pmav.es.gov.br"]
    start_date = datetime.date(2015, 6, 22)
    BASE_URL = "https://www.pmav.es.gov.br/diario_oficial"
