from abc import ABC, abstractmethod
from logtool.models import AggregationResult


class BaseReporter(ABC):
    @abstractmethod
    def report(self, result: AggregationResult) -> str:
        pass
