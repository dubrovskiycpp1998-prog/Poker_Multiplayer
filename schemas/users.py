from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length = 2, max_length = 50)

class UserResponse(BaseModel):
    id: int
    username: str
    balance: int

    model_config = ConfigDict(from_attributes = True)

