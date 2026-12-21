class ApiError(Exception):
    """An expected error. The browser translates `code` to Arabic/English."""

    def __init__(self, code, status=400, field=None):
        super().__init__(code)
        self.code, self.status, self.field = code, status, field
