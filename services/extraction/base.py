from abc import ABC,abstractmethod
from schemas.extraction import ExtractedDocument

class BaseExtractor(ABC):

    @abstractmethod
    def extract(self, content : bytes, filename : str) -> ExtractedDocument:
        pass
    
