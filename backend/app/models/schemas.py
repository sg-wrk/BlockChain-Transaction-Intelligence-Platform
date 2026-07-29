from pydantic import BaseModel


class NarrativeRequest(BaseModel):
    tx_hash: str
    audience: str
