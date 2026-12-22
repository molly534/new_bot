from fastapi import APIRouter,Depends
from auth_app.security import oauth2_scheme
from auth_app.deps import get_current_actice_user
from auth_app.models