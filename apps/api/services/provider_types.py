from dataclasses import dataclass


@dataclass
class ModelResult:
    html: str
    model: str


class ModelProviderError(Exception):
    pass
