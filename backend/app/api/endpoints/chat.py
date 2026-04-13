"""
Chat API Endpoints - REST API for chatbot functionality
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
import logging

from app.db.base import get_db
from app.db.models import ChatSession
from app.models.user import User
from app.models.requests import ChatMessageRequest, ChatSessionCreateRequest
from app.models.responses import (
    ChatMessageResponse,
    ChatHistoryResponse,
    ChatSessionResponse,
    ErrorResponse
)
from app.services.chat_service import ChatService
from app.auth.dependencies import get_current_user_optional

logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize chat service (singleton)
chat_service = ChatService()

# Cost per chat message (in pages)
CHAT_MESSAGE_COST = 1


@router.post("/message", response_model=ChatMessageResponse)
async def send_message(
    request: ChatMessageRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
) -> ChatMessageResponse:
    """
    Send a message to the chatbot

    Args:
        request: Chat message request
        db: Database session
        current_user: Authenticated user (optional)

    Returns:
        Chatbot response with metadata

    Raises:
        HTTPException: If processing fails or unauthorized
    """
    try:
        logger.info(f"Received message for chat {request.chat_id}")

        # Verify ownership if user is authenticated
        if current_user:
            chat_session = db.query(ChatSession).filter(
                ChatSession.chat_id == request.chat_id
            ).first()
            if chat_session and chat_session.user_id and chat_session.user_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You don't have permission to access this chat session"
                )

            # Check if user has enough pages
            if not current_user.has_enough_pages(CHAT_MESSAGE_COST):
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail="Insufficient page balance. Please top up to continue."
                )

        # Process message
        response = await chat_service.process_message(
            chat_id=request.chat_id,
            upload_id=request.upload_id,
            doc_id=request.doc_id,
            message=request.message,
            highlighted_text=request.highlighted_text,
            page_number=request.page_number,
            context=request.context,
            db=db
        )

        # Deduct pages after successful response (only for authenticated users)
        if current_user:
            current_user.deduct_pages(CHAT_MESSAGE_COST)
            db.commit()
            logger.info(f"Deducted {CHAT_MESSAGE_COST} page(s) from user {current_user.id}. New balance: {current_user.page_balance}")
            # Add balance info to response
            response["page_balance"] = current_user.page_balance

        # Convert to response model
        return ChatMessageResponse(**response)

    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error processing message: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process message"
        )


@router.get("/{chat_id}/history", response_model=ChatHistoryResponse)
async def get_history(
    chat_id: str,
    max_turns: int = 50,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
) -> ChatHistoryResponse:
    """
    Get conversation history for a chat session

    Args:
        chat_id: Chat session ID
        max_turns: Maximum number of turns to return
        db: Database session
        current_user: Authenticated user (optional)

    Returns:
        Conversation history

    Raises:
        HTTPException: If chat not found, unauthorized, or retrieval fails
    """
    try:
        logger.info(f"Retrieving history for chat {chat_id}")

        # Verify ownership if user is authenticated
        if current_user:
            chat_session = db.query(ChatSession).filter(
                ChatSession.chat_id == chat_id
            ).first()
            if chat_session and chat_session.user_id and chat_session.user_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You don't have permission to access this chat session"
                )

        # Get history
        history = chat_service.get_chat_history(
            chat_id=chat_id,
            db=db,
            max_turns=max_turns
        )

        return ChatHistoryResponse(**history)

    except ValueError as e:
        logger.error(f"Chat not found: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session {chat_id} not found"
        )
    except Exception as e:
        logger.error(f"Error retrieving history: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversation history"
        )


@router.post("/{chat_id}/reset")
async def reset_chat(
    chat_id: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
) -> Dict[str, Any]:
    """
    Reset chat session (clear history)

    Args:
        chat_id: Chat session ID
        db: Database session
        current_user: Authenticated user (optional)

    Returns:
        Reset confirmation

    Raises:
        HTTPException: If chat not found, unauthorized, or reset fails
    """
    try:
        logger.info(f"Resetting chat {chat_id}")

        # Verify ownership if user is authenticated
        if current_user:
            chat_session = db.query(ChatSession).filter(
                ChatSession.chat_id == chat_id
            ).first()
            if chat_session and chat_session.user_id and chat_session.user_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You don't have permission to access this chat session"
                )

        # Reset chat
        result = chat_service.reset_chat_session(
            chat_id=chat_id,
            db=db
        )

        return result

    except ValueError as e:
        logger.error(f"Chat not found: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session {chat_id} not found"
        )
    except Exception as e:
        logger.error(f"Error resetting chat: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reset chat session"
        )


@router.post("/session", response_model=ChatSessionResponse)
async def create_session(
    request: ChatSessionCreateRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
) -> ChatSessionResponse:
    """
    Create a new chat session

    Args:
        request: Chat session creation request
        db: Database session
        current_user: Authenticated user (optional)

    Returns:
        Created chat session information

    Raises:
        HTTPException: If creation fails
    """
    try:
        logger.info(f"Creating chat session for upload {request.upload_id}")

        # Create session with user_id if authenticated
        session = chat_service.create_chat_session(
            upload_id=request.upload_id,
            doc_id=request.doc_id,
            student_id=request.student_id,
            user_id=current_user.id if current_user else None,
            db=db
        )

        return ChatSessionResponse(**session)

    except Exception as e:
        logger.error(f"Error creating session: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create chat session"
        )
