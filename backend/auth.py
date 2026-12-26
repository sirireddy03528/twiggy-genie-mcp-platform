
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from database import get_db
from models import User

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials

    user = db.query(User).filter(
        User.access_token == token
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token"
        )

    return user
