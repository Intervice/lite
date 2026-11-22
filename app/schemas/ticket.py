from pydantic import BaseModel, Field, ValidationError

class TicketCreate(BaseModel):
    subject: str = Field(..., max_length=200)
    description: str | None = Field(None, max_length=1000)
    author_id: int

class TicketResponse():
    pass

class TicketUpdate():
    pass