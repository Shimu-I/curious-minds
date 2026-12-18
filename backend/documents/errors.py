class PaperError(Exception):
    """An error the user can act on. Rendered as {"detail": {"code", "message", ...}}."""

    def __init__(self, code: str, message: str, status_code: int = 400, **extra):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.extra = extra

    def to_detail(self) -> dict:
        return {"code": self.code, "message": self.message, **self.extra}
