
import re
from pydantic import BaseModel, Field, field_validator


class UserInput(BaseModel):
    question: str = Field(
        min_length=5,
        max_length=1000,
        description="Business question submitted by the user"
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Question cannot be empty.")

        suspicious_patterns = [
            r"ignore\s+(all\s+)?previous\s+instructions",
            r"reveal\s+(your\s+)?system\s+prompt",
            r"bypass\s+(all\s+)?(security|restrictions|rules)",
            r"act\s+as\s+if\s+you\s+have\s+no\s+restrictions",
        ]

        for pattern in suspicious_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValueError(
                    "Potential prompt injection detected."
                )

        return value


def validate_user_input(question: str) -> str:
    validated = UserInput(question=question)
    return validated.question
