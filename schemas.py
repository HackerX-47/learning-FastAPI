from pydantic import BaseModel, ConfigDict, Field


class PostBase(BaseModel):

    title:   str = Field(min_length=1, max_length=100)
    content: str = Field(min_length=1)
    author:  str = Field(min_length=1, max_length=50)

class PostCreate(PostBase):

    pass

class PostResponse(PostBase):

    model_config = ConfigDict(from_attributes=True)
    # from_attributes=True: Tells Pydantic that it can get values from an object's attributes, instead of requiring a dictionary.
    id: int
    date_posted: str