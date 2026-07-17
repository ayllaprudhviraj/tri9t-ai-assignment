class DocumentSystemException(Exception):
    """Base exception class for the Document System."""
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message

class DuplicateVersionException(DocumentSystemException):
    """Raised when trying to upload a version that already exists."""
    pass

class NodeNotFoundException(DocumentSystemException):
    """Raised when a document node is not found."""
    pass

class SelectionNotFoundException(DocumentSystemException):
    """Raised when a selection is not found."""
    pass

class LLMGenerationException(DocumentSystemException):
    """Raised when LLM testcase generation fails or remains malformed after retries."""
    pass
