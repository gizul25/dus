class InvalidAPIResponseException(Exception):
    def __init__(self, res, expected_status_code):
        super().__init__(
            f"Invalid API response. Expected {expected_status_code}, received {res.status_code}. URL: {res.url}. Response text: {res.text}"
        )
        self.res = res
        self.expected_status_code = expected_status_code
