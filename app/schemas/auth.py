from pydantic import BaseModel, EmailStr, Field, model_validator


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    confirm_password: str = Field(min_length=8)

    @model_validator(mode="after")
    def validate_passwords(self):
        if self.password != self.confirm_password:
            raise ValueError("Password and confirm password must match.")
        if not any(ch.isdigit() for ch in self.password):
            raise ValueError("Password must contain at least one number.")
        return self


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    new_password: str | None = Field(default=None, min_length=8)
    confirm_password: str | None = None

    @model_validator(mode="after")
    def validate_optional_passwords(self):
        if self.new_password is None:
            return self
        if self.new_password != self.confirm_password:
            raise ValueError("New password and confirm password must match.")
        if not any(ch.isdigit() for ch in self.new_password):
            raise ValueError("New password must contain at least one number.")
        return self
