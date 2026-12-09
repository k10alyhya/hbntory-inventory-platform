"""Admin routes for managing regular users (see docs/API_CONTRACT.md)."""
import bcrypt
from flask import Blueprint, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.models import ROLE_COMMON, Branch, User
from app.db_session import get_db
from app.errors import APIError
from app.permissions import admin_required

# قسم الأدمن: كل روابطه تبدأ بـ /api/users (حسب العقد)
admin_users_bp = Blueprint("admin_users", __name__, url_prefix="/api/users")


def admin_user_to_dict(user):
    """Return the fields the admin screen needs (never the password hash)."""
    branch = None  # الأدمن بدون فرع
    if user.branch is not None:
        branch = {"id": user.branch.id, "name": user.branch.name}
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "branch": branch,
        # محفوظ UTC بدون منطقة، فنضيف Z حسب العقد
        "created_at": user.created_at.isoformat() + "Z",
    }


@admin_users_bp.get("")  # اللافتة: لازم تبقى فوق
@admin_required  # الحارس: الأدمن فقط
def list_users():
    """Return active regular users (not soft-deleted)."""
    session = get_db()  # session هذا الطلب
    # يبني الاستعلام فقط: مستخدمون عاديون، و deleted_at فاضي = شغال
    query = select(User).where(
        User.role == ROLE_COMMON, User.deleted_at.is_(None)
    )
    users = session.scalars(query).all()  # ينفذه ويرجّع قائمة
    result = [admin_user_to_dict(u) for u in users]
    return jsonify(users=result)


@admin_users_bp.post("")
@admin_required
def create_user():
    """Create a regular user. The role is always common."""
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    password = data.get("password")
    branch_id = data.get("branch_id")

    # username: نص من 3 إلى 30 حرف بعد إزالة المسافات (400)
    if not isinstance(username, str) or not 3 <= len(username.strip()) <= 30:
        raise APIError(
            "invalid_input", "Username must be 3 to 30 characters.", 400
        )
    username = username.strip()

    # password: لا يقل عن 8 حروف، ولا يزيد عن 72 بايت (حد bcrypt) (400)
    if (
        not isinstance(password, str)
        or len(password) < 8
        or len(password.encode()) > 72
    ):
        raise APIError(
            "invalid_input", "Password must be 8 to 72 bytes long.", 400
        )

    # branch_id: عدد صحيح (وما يكون true/false) (400)
    if not isinstance(branch_id, int) or isinstance(branch_id, bool):
        raise APIError("invalid_input", "branch_id must be an integer.", 400)

    session = get_db()

    # الفرع لازم يكون موجود (404 حسب العقد)
    if session.get(Branch, branch_id) is None:
        raise APIError("branch_not_found", "Branch not found.", 404)

    # الاسم ما يكون مستخدم، حتى لو صاحبه محذوف (409 حسب العقد)
    taken = session.scalar(select(User).where(User.username == username))
    if taken is not None:
        raise APIError("username_taken", "Username is already taken.", 409)

    # نشفّر بنفس طريقة bcrypt اللي يتحقق منها الـ login
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    user = User(
        username=username,
        password_hash=hashed,
        role=ROLE_COMMON,  # الدور من السيرفر، وأي role في الطلب نتجاهله
        branch_id=branch_id,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        # احتياط: طلبين بنفس الاسم في نفس اللحظة
        session.rollback()
        raise APIError("username_taken", "Username is already taken.", 409)
    return jsonify(user=admin_user_to_dict(user)), 201
