from connectors.base import BaseConnector
from connectors.databricks import DatabricksConnector
from connectors.file_upload import FileUploadConnector
from connectors.rest import RestConnector

CONNECTOR_REGISTRY: dict[str, BaseConnector] = {
    "databricks": DatabricksConnector(),
    "rest": RestConnector(),
    "file_upload": FileUploadConnector(),
}


def get_connector(name: str) -> BaseConnector:
    if name not in CONNECTOR_REGISTRY:
        raise KeyError(f"Connector '{name}' not found")
    return CONNECTOR_REGISTRY[name]
