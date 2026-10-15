class FolioBirumen:
    def __init__(self, folio):
        self.folio = folio

    def to_dict(self):
        return{
            "folio" : self.folio
        }