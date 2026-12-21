from abc import ABC, abstractmethod
from collections.abc import Iterable

from app.models import Listing


class MarketplaceProvider(ABC):
    @abstractmethod
    def listings(self) -> Iterable[Listing]:
        """Yield validated listings without mutating persistent state."""
