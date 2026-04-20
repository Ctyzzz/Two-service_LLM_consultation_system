from sqlalchemy.exc import IntegrityError

from app.core.exceptions import InvalidCredentialsError, UserAlreadyExistsError, UserNotFoundError
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories.users import UsersRepository
from app.schemas.auth import RegisterRequest


class AuthUseCase:
    def __init__(self, users_repo: UsersRepository) -> None:
        self.users_repo = users_repo

    async def register(self, data: RegisterRequest):
        existing = await self.users_repo.get_by_email(data.email)
        if existing:
            raise UserAlreadyExistsError()

        password_hash = hash_password(data.password)
        try:
            return await self.users_repo.create(email=data.email, password_hash=password_hash)
        except IntegrityError as exc:
            await self.users_repo.db.rollback()
            raise UserAlreadyExistsError() from exc

    async def login(self, *, email: str, password: str) -> str:
        user = await self.users_repo.get_by_email(email)
        if not user:
            raise InvalidCredentialsError()

        if not verify_password(password, user.password_hash):
            raise InvalidCredentialsError()

        return create_access_token(subject=str(user.id), role=user.role)

    async def me(self, *, user_id: int):
        user = await self.users_repo.get_by_id(user_id)
        if not user:
            raise UserNotFoundError()
        return user