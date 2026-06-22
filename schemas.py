from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AuthLoginAttempts(BaseModel):
    user_id: Optional[Union[int, float]]=None
    attempt_ip: Optional[str]=None
    attempt_success: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadAuthLoginAttempts(BaseModel):
    user_id: Optional[Union[int, float]]=None
    attempt_ip: Optional[str]=None
    attempt_success: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class AuthPersistentTokens(BaseModel):
    user_id: Optional[Union[int, float]]=None
    token_selector: str
    token_hash: str
    expires_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadAuthPersistentTokens(BaseModel):
    user_id: Optional[Union[int, float]]=None
    token_selector: str
    token_hash: str
    expires_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class PasswordResets(BaseModel):
    user_id: Optional[Union[int, float]]=None
    reset_token: str
    created_at_dt: Optional[Any]=None


class ReadPasswordResets(BaseModel):
    user_id: Optional[Union[int, float]]=None
    reset_token: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    full_name: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadUserProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    full_name: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPasswordResets(BaseModel):
    user_id: Optional[int]=None
    reset_token: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutPasswordResetsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[int]=None
    reset_token: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserProfiles(BaseModel):
    user_id: Optional[int]=None
    full_name: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[int]=None
    full_name: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAuthLoginAttempts(BaseModel):
    user_id: Optional[int]=None
    attempt_ip: Optional[str]=None
    attempt_success: Optional[int]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAuthLoginAttemptsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[int]=None
    attempt_ip: Optional[str]=None
    attempt_success: Optional[int]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAuthPersistentTokens(BaseModel):
    user_id: Optional[Union[int, float]]=None
    token_selector: str = Field(..., max_length=255)
    token_hash: str = Field(..., max_length=255)
    expires_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAuthPersistentTokensId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    token_selector: str = Field(..., max_length=255)
    token_hash: str = Field(..., max_length=255)
    expires_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetPasswordResetsIdQueryParams(BaseModel):
    """Query parameter validation for get_password_resets_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAuthLoginAttemptsIdQueryParams(BaseModel):
    """Query parameter validation for get_auth_login_attempts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAuthLoginAttemptsIdQueryParams(BaseModel):
    """Query parameter validation for delete_auth_login_attempts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAuthPersistentTokensIdQueryParams(BaseModel):
    """Query parameter validation for get_auth_persistent_tokens_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAuthPersistentTokensIdQueryParams(BaseModel):
    """Query parameter validation for delete_auth_persistent_tokens_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeletePasswordResetsIdQueryParams(BaseModel):
    """Query parameter validation for delete_password_resets_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
