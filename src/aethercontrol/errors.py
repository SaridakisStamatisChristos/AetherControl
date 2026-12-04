from dataclasses import dataclass

@dataclass(frozen=True)
class Diagnostic:
    code: str
    path: str
    reason: str
    remedy: str = "Correct the indicated input."

class ControlError(ValueError):
    def __init__(self, reason, path="", code="VALIDATION_ERROR"):
        self.diagnostic = Diagnostic(code, path, reason)
        super().__init__(f"{code}: {path}: {reason}")
