"""
WeChat OAuth authentication routes

To use WeChat OAuth, you need to:
1. Register at https://open.weixin.qq.com (WeChat Open Platform)
2. Create a "Web Application"
3. Get AppID and AppSecret
4. Set environment variables:
   - WECHAT_APP_ID=your_app_id
   - WECHAT_APP_SECRET=your_app_secret
   - WECHAT_REDIRECT_URI=http://localhost:3000/auth/wechat/callback (for dev)
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import uuid
import os
import httpx

from app.db.base import get_db
from app.models.user import User
from app.auth.jwt import create_access_token, create_refresh_token

router = APIRouter(prefix="/api/auth/wechat", tags=["wechat-oauth"])

# WeChat OAuth configuration
WECHAT_APP_ID = os.getenv("WECHAT_APP_ID", "")
WECHAT_APP_SECRET = os.getenv("WECHAT_APP_SECRET", "")
WECHAT_REDIRECT_URI = os.getenv("WECHAT_REDIRECT_URI", "http://localhost:3000/auth/wechat/callback")


class WeChatCallbackRequest(BaseModel):
    code: str  # Authorization code from WeChat


@router.get("/login-url")
async def get_wechat_login_url():
    """
    Get WeChat OAuth login URL

    Returns:
        WeChat OAuth authorization URL
    """
    if not WECHAT_APP_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="WeChat OAuth is not configured. Please set WECHAT_APP_ID environment variable."
        )

    # WeChat OAuth URL
    # Docs: https://developers.weixin.qq.com/doc/oplatform/Website_App/WeChat_Login/Wechat_Login.html
    auth_url = (
        f"https://open.weixin.qq.com/connect/qrconnect?"
        f"appid={WECHAT_APP_ID}&"
        f"redirect_uri={WECHAT_REDIRECT_URI}&"
        f"response_type=code&"
        f"scope=snsapi_login&"
        f"state=STATE#wechat_redirect"
    )

    return {
        "url": auth_url,
        "app_id": WECHAT_APP_ID
    }


@router.post("/callback")
async def wechat_callback(callback_data: WeChatCallbackRequest, db: Session = Depends(get_db)):
    """
    Handle WeChat OAuth callback

    Args:
        callback_data: Authorization code from WeChat
        db: Database session

    Returns:
        Access token, refresh token, and user info

    Raises:
        HTTPException: If OAuth fails or configuration is missing
    """
    if not WECHAT_APP_ID or not WECHAT_APP_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="WeChat OAuth is not configured"
        )

    # Step 1: Exchange code for access token
    token_url = "https://api.weixin.qq.com/sns/oauth2/access_token"
    token_params = {
        "appid": WECHAT_APP_ID,
        "secret": WECHAT_APP_SECRET,
        "code": callback_data.code,
        "grant_type": "authorization_code"
    }

    async with httpx.AsyncClient() as client:
        token_response = await client.get(token_url, params=token_params)
        token_data = token_response.json()

        if "errcode" in token_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"WeChat OAuth error: {token_data.get('errmsg', 'Unknown error')}"
            )

        wechat_access_token = token_data.get("access_token")
        openid = token_data.get("openid")

        if not wechat_access_token or not openid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to get WeChat access token"
            )

        # Step 2: Get user info from WeChat
        userinfo_url = "https://api.weixin.qq.com/sns/userinfo"
        userinfo_params = {
            "access_token": wechat_access_token,
            "openid": openid
        }

        userinfo_response = await client.get(userinfo_url, params=userinfo_params)
        userinfo_data = userinfo_response.json()

        if "errcode" in userinfo_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to get WeChat user info: {userinfo_data.get('errmsg', 'Unknown error')}"
            )

        # Step 3: Find or create user
        user = db.query(User).filter(User.wechat_openid == openid).first()

        if not user:
            # Create new user
            user_id = str(uuid.uuid4())
            nickname = userinfo_data.get("nickname", f"wechat_user_{openid[:8]}")

            # Generate unique username
            base_username = f"wechat_{nickname}"
            username = base_username
            counter = 1
            while db.query(User).filter(User.username == username).first():
                username = f"{base_username}_{counter}"
                counter += 1

            user = User(
                id=user_id,
                wechat_openid=openid,
                username=username,
                created_at=datetime.utcnow(),
                last_login=datetime.utcnow()
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        else:
            # Update last login
            user.last_login = datetime.utcnow()
            db.commit()

        # Create JWT tokens
        access_token = create_access_token(data={"sub": user.id})
        refresh_token = create_refresh_token(data={"sub": user.id})

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "username": user.username,
                "wechat_openid": user.wechat_openid,
                "subscription_tier": user.subscription_tier.value
            }
        }
