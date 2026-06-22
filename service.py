from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """_Bf4UMAoaOVtaJKszOuSyGqfYdm2NF104DBLR9ybSwg="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJ0YW1pbXRlY2h6b25lQGdtYWlsLmNvbSIsICJ1c2VyX2lkIjogImNlMmUxMmIyOTE3MDQxYWQ5ZDE3NDljN2YzOWI5NTllIiwgIm9yZ19pZCI6ICJOQSIsICJzdGF0ZSI6ICJzaWdudXAiLCAicm9sZV9uYW1lIjogIk5BIiwgInJvbGVfaWQiOiAiTkEiLCAicGxhbl9pZCI6ICIxMTQiLCAiYWNjb3VudF92ZXJpZmllZCI6ICIxIiwgImFjY291bnRfc3RhdHVzIjogIjAiLCAidXNlcl9uYW1lIjogIlRhbWltVGVjaFpvbmUiLCAic2lnbnVwX3F1ZXN0aW9uIjogMywgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODI3MDY0MDQsICJleHBpcnlfdGltZSI6IDE3ODI3MDY0MDR9H8rr34MBc_9qXhpPDh3DobOfb1lZEf-fKKMyyCArQwUTxX6CUF7xoCjrV5dtmubB3C0ccf3gF53uR67H3CPnDg",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_34f15b95d9d644f0bba3b62aed795d4a",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_password_resets(
    request: Request,
    db: Session,
):

    query = db.query(models.PasswordResets)

    password_resets_all = query.all()
    password_resets_all = (
        [new_data.to_dict() for new_data in password_resets_all]
        if password_resets_all
        else password_resets_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"password_resets_all": password_resets_all},
    }
    return res


async def get_user_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.UserProfiles)

    user_profiles_all = query.all()
    user_profiles_all = (
        [new_data.to_dict() for new_data in user_profiles_all]
        if user_profiles_all
        else user_profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_all": user_profiles_all},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """_Bf4UMAoaOVtaJKszOuSyGqfYdm2NF104DBLR9ybSwg="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_password_resets_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PasswordResets)
    query = query.filter(and_(models.PasswordResets.id == id))

    password_resets_one = query.first()

    password_resets_one = (
        (
            password_resets_one.to_dict()
            if hasattr(password_resets_one, "to_dict")
            else vars(password_resets_one)
        )
        if password_resets_one
        else password_resets_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"password_resets_one": password_resets_one},
    }
    return res


async def get_auth_login_attempts(
    request: Request,
    db: Session,
):

    query = db.query(models.AuthLoginAttempts)

    auth_login_attempts_all = query.all()
    auth_login_attempts_all = (
        [new_data.to_dict() for new_data in auth_login_attempts_all]
        if auth_login_attempts_all
        else auth_login_attempts_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"auth_login_attempts_all": auth_login_attempts_all},
    }
    return res


async def get_auth_persistent_tokens(
    request: Request,
    db: Session,
):

    query = db.query(models.AuthPersistentTokens)

    auth_persistent_tokens_all = query.all()
    auth_persistent_tokens_all = (
        [new_data.to_dict() for new_data in auth_persistent_tokens_all]
        if auth_persistent_tokens_all
        else auth_persistent_tokens_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"auth_persistent_tokens_all": auth_persistent_tokens_all},
    }
    return res


async def post_password_resets(
    request: Request,
    db: Session,
    raw_data: schemas.PostPasswordResets,
):
    user_id: Union[int, float] = raw_data.user_id
    reset_token: str = raw_data.reset_token
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "reset_token": reset_token,
        "created_at_dt": created_at_dt,
    }
    new_password_resets = models.PasswordResets(**record_to_be_added)
    db.add(new_password_resets)
    db.commit()
    db.refresh(new_password_resets)
    password_resets_inserted_record = new_password_resets.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"password_resets_inserted_record": password_resets_inserted_record},
    }
    return res


async def put_password_resets_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutPasswordResetsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    reset_token: str = raw_data.reset_token
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.PasswordResets)
    query = query.filter(and_(models.PasswordResets.id == id))
    password_resets_edited_record = query.first()

    if password_resets_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "reset_token": reset_token,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(password_resets_edited_record, key, value)

        db.commit()

        db.refresh(password_resets_edited_record)

        password_resets_edited_record = (
            password_resets_edited_record.to_dict()
            if hasattr(password_resets_edited_record, "to_dict")
            else vars(password_resets_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"password_resets_edited_record": password_resets_edited_record},
    }
    return res


async def get_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    user_profiles_one = query.first()

    user_profiles_one = (
        (
            user_profiles_one.to_dict()
            if hasattr(user_profiles_one, "to_dict")
            else vars(user_profiles_one)
        )
        if user_profiles_one
        else user_profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_one": user_profiles_one},
    }
    return res


async def post_user_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    full_name: str = raw_data.full_name
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "full_name": full_name,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
    }
    new_user_profiles = models.UserProfiles(**record_to_be_added)
    db.add(new_user_profiles)
    db.commit()
    db.refresh(new_user_profiles)
    user_profiles_inserted_record = new_user_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_inserted_record": user_profiles_inserted_record},
    }
    return res


async def put_user_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    full_name: str = raw_data.full_name
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))
    user_profiles_edited_record = query.first()

    if user_profiles_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "full_name": full_name,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(user_profiles_edited_record, key, value)

        db.commit()

        db.refresh(user_profiles_edited_record)

        user_profiles_edited_record = (
            user_profiles_edited_record.to_dict()
            if hasattr(user_profiles_edited_record, "to_dict")
            else vars(user_profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_edited_record": user_profiles_edited_record},
    }
    return res


async def delete_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_profiles_deleted = record_to_delete.to_dict()
    else:
        user_profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_deleted": user_profiles_deleted},
    }
    return res


async def get_auth_login_attempts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AuthLoginAttempts)
    query = query.filter(and_(models.AuthLoginAttempts.id == id))

    auth_login_attempts_one = query.first()

    auth_login_attempts_one = (
        (
            auth_login_attempts_one.to_dict()
            if hasattr(auth_login_attempts_one, "to_dict")
            else vars(auth_login_attempts_one)
        )
        if auth_login_attempts_one
        else auth_login_attempts_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"auth_login_attempts_one": auth_login_attempts_one},
    }
    return res


async def post_auth_login_attempts(
    request: Request,
    db: Session,
    raw_data: schemas.PostAuthLoginAttempts,
):
    user_id: Union[int, float] = raw_data.user_id
    attempt_ip: str = raw_data.attempt_ip
    attempt_success: Union[int, float] = raw_data.attempt_success
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "attempt_ip": attempt_ip,
        "created_at_dt": created_at_dt,
        "attempt_success": attempt_success,
    }
    new_auth_login_attempts = models.AuthLoginAttempts(**record_to_be_added)
    db.add(new_auth_login_attempts)
    db.commit()
    db.refresh(new_auth_login_attempts)
    auth_login_attempts_inserted_record = new_auth_login_attempts.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "auth_login_attempts_inserted_record": auth_login_attempts_inserted_record
        },
    }
    return res


async def put_auth_login_attempts_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAuthLoginAttemptsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    attempt_ip: str = raw_data.attempt_ip
    attempt_success: Union[int, float] = raw_data.attempt_success
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.AuthLoginAttempts)
    query = query.filter(and_(models.AuthLoginAttempts.id == id))
    auth_login_attempts_edited_record = query.first()

    if auth_login_attempts_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "attempt_ip": attempt_ip,
            "created_at_dt": created_at_dt,
            "attempt_success": attempt_success,
        }.items():
            setattr(auth_login_attempts_edited_record, key, value)

        db.commit()

        db.refresh(auth_login_attempts_edited_record)

        auth_login_attempts_edited_record = (
            auth_login_attempts_edited_record.to_dict()
            if hasattr(auth_login_attempts_edited_record, "to_dict")
            else vars(auth_login_attempts_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "auth_login_attempts_edited_record": auth_login_attempts_edited_record
        },
    }
    return res


async def delete_auth_login_attempts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AuthLoginAttempts)
    query = query.filter(and_(models.AuthLoginAttempts.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        auth_login_attempts_deleted = record_to_delete.to_dict()
    else:
        auth_login_attempts_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"auth_login_attempts_deleted": auth_login_attempts_deleted},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_auth_persistent_tokens_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AuthPersistentTokens)
    query = query.filter(and_(models.AuthPersistentTokens.id == id))

    auth_persistent_tokens_one = query.first()

    auth_persistent_tokens_one = (
        (
            auth_persistent_tokens_one.to_dict()
            if hasattr(auth_persistent_tokens_one, "to_dict")
            else vars(auth_persistent_tokens_one)
        )
        if auth_persistent_tokens_one
        else auth_persistent_tokens_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"auth_persistent_tokens_one": auth_persistent_tokens_one},
    }
    return res


async def post_auth_persistent_tokens(
    request: Request,
    db: Session,
    raw_data: schemas.PostAuthPersistentTokens,
):
    user_id: Union[int, float] = raw_data.user_id
    token_selector: str = raw_data.token_selector
    token_hash: str = raw_data.token_hash
    expires_at_dt: str = convert_to_datetime(raw_data.expires_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "token_hash": token_hash,
        "created_at_dt": created_at_dt,
        "expires_at_dt": expires_at_dt,
        "token_selector": token_selector,
    }
    new_auth_persistent_tokens = models.AuthPersistentTokens(**record_to_be_added)
    db.add(new_auth_persistent_tokens)
    db.commit()
    db.refresh(new_auth_persistent_tokens)
    auth_persistent_tokens_inserted_record = new_auth_persistent_tokens.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "auth_persistent_tokens_inserted_record": auth_persistent_tokens_inserted_record
        },
    }
    return res


async def put_auth_persistent_tokens_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAuthPersistentTokensId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    token_selector: str = raw_data.token_selector
    token_hash: str = raw_data.token_hash
    expires_at_dt: str = convert_to_datetime(raw_data.expires_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.AuthPersistentTokens)
    query = query.filter(and_(models.AuthPersistentTokens.id == id))
    auth_persistent_tokens_edited_record = query.first()

    if auth_persistent_tokens_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "token_hash": token_hash,
            "created_at_dt": created_at_dt,
            "expires_at_dt": expires_at_dt,
            "token_selector": token_selector,
        }.items():
            setattr(auth_persistent_tokens_edited_record, key, value)

        db.commit()

        db.refresh(auth_persistent_tokens_edited_record)

        auth_persistent_tokens_edited_record = (
            auth_persistent_tokens_edited_record.to_dict()
            if hasattr(auth_persistent_tokens_edited_record, "to_dict")
            else vars(auth_persistent_tokens_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "auth_persistent_tokens_edited_record": auth_persistent_tokens_edited_record
        },
    }
    return res


async def delete_auth_persistent_tokens_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AuthPersistentTokens)
    query = query.filter(and_(models.AuthPersistentTokens.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        auth_persistent_tokens_deleted = record_to_delete.to_dict()
    else:
        auth_persistent_tokens_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"auth_persistent_tokens_deleted": auth_persistent_tokens_deleted},
    }
    return res


async def delete_password_resets_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.PasswordResets)
    query = query.filter(and_(models.PasswordResets.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        password_resets_deleted = record_to_delete.to_dict()
    else:
        password_resets_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"password_resets_deleted": password_resets_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """_Bf4UMAoaOVtaJKszOuSyGqfYdm2NF104DBLR9ybSwg=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
