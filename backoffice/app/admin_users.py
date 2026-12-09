"""Admin routes for managing regular users."""
import bcrypt
from flask import Blueprint, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.models import ROLE_COMMON, Branch, User
from app.db_session import get_db
from app.errors import APIError
from app.permissions import admin_required

# قسم الأدمن: كل روابطه تبدأ بـ /api/admin/users
admin_users_bp = Blueprint(
    "admin_users", __name__, url_prefix="/api/admin/users"
)


def admin_user_to_dict(user):
    """Return the fields the admin screen needs (never the password hash)."""
    branch = None  # الأدمن بدون فرع
    if user.branch is not None:
        branch = {"id": user.branch.id, "name": user.branch.name}
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "is_active": user.is_active,
        "branch": branch,
    }


@admin_users_bp.get("")  # اللافتة: لازم تبقى فوق
@admin_required  # الحارس: الأدمن فقط
def list_users():
    """Return all regular users, including disabled ones."""
    session = get_db()  # session هذا الطلب
    # يبني الاستعلام فقط، ما ينفذه
    query = select(User).where(User.role == ROLE_COMMON)
    # ينفذه ويرجّع قائمة
    users = session.scalars(query).all()
    # نحوّل كل مستخدم بدالة تختار الحقول بالاسم (ما يتسرب password_hash)
    result = [admin_user_to_dict(u) for u in users]
    return jsonify(users=result)


@admin_users_bp.get("/<int:user_id>")
@admin_required
def get_user(user_id):
    """Return one regular user."""
    session = get_db()
    user = session.get(User, user_id)
    # غير موجود أو مو common: نفس الرد 404 في الحالتين
    if user is None or user.role != ROLE_COMMON:
        raise APIError("not_found", "User not found.", 404)
    return jsonify(user=admin_user_to_dict(user))


@admin_users_bp.post("")
@admin_required
def create_user():
    """Create a regular user."""
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    password = data.get("password")
    branch_id = data.get("branch_id")

    # username: نص من 1 إلى 50 حرف بعد إزالة المسافات
    if not isinstance(username, str) or not 1 <= len(username.strip()) <= 50:
        raise APIError(
            "invalid_input", "Username must be 1 to 50 characters.", 400
        )
    username = username.strip()

    # password: لا يقل عن 8 حروف، ولا يزيد عن 72 بايت (حد bcrypt)
    if (
        not isinstance(password, str)
        or len(password) < 8
        or len(password.encode()) > 72
    ):
        raise APIError(
            "invalid_input", "Password must be 8 to 72 bytes long.", 400
        )

    # branch_id: عدد صحيح (وما يكون true/false)
    if not isinstance(branch_id, int) or isinstance(branch_id, bool):
        raise APIError("invalid_input", "branch_id must be an integer.", 400)

    session = get_db()

    # الفرع لازم يكون موجود (400 لأن الغلط في جسم الطلب)
    if session.get(Branch, branch_id) is None:
        raise APIError("invalid_input", "Branch does not exist.", 400)

    # الاسم ما يكون مستخدم (حتى لو صاحبه معطّل، لأن الصف لسه موجود)
    taken = session.scalar(select(User).where(User.username == username))
    if taken is not None:
        raise APIError("conflict", "Username is already taken.", 409)

    # نشفّر بنفس طريقة bcrypt اللي يتحقق منها الـ login
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    user = User(
        username=username,
        password_hash=hashed,
        role=ROLE_COMMON,  # الدور من السيرفر، مو من العميل
        branch_id=branch_id,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        # احتياط: طلبين بنفس الاسم في نفس اللحظة
        session.rollback()
        raise APIError("conflict", "Username is already taken.", 409)
    return jsonify(user=admin_user_to_dict(user)), 201
