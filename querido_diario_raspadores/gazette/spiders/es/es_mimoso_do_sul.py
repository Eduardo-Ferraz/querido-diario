from datetime import date

from gazette.spiders.base.doem import BaseDoemSpider


class EsMimosoDoSulSpider(BaseDoemSpider):
    TERRITORY_ID = "3203403"
    name = "es_mimoso_do_sul"
    state_city_url_part = "es/mimosodosul"
    start_date = date(2023, 12, 7)
